"""Unit tests for the upstream client: encrypted routes, the two-step decrypt flow, IP
forwarding, segment encoding, and the public/authenticated fallback chain.

The HTTP session is a fake, so no test touches the network.
"""

import json
from typing import Any

import pytest
from conftest import ROUTES
from cryptography.fernet import Fernet
from curl_cffi.requests.exceptions import ConnectionError, Timeout
from pydantic import SecretStr

from app.core.config import Settings, get_settings
from app.core.request_context import client_ip
from app.services.api_client import APIClient, _is_public_ip, _quote_segment
from app.services.upstream_routes import encrypt_routes, load_routes


class FakeResponse:
    def __init__(
        self,
        payload: Any = None,
        status_code: int = 200,
        content_type: str = "application/json",
        content: bytes | None = None,
    ) -> None:
        self._payload = payload
        self.status_code = status_code
        self.headers = {"Content-Type": content_type}
        self.content = content if content is not None else b""
        self.text = "" if payload is None else json.dumps(payload)

    def json(self) -> Any:
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


class FakeSession:
    """Records calls and replays queued outcomes; an Exception in the queue is raised."""

    def __init__(self) -> None:
        self.get_calls: list[dict[str, Any]] = []
        self.post_calls: list[dict[str, Any]] = []
        self.get_results: list[Any] = []
        self.post_results: list[Any] = []

    def get(self, url, headers=None, timeout=None):
        self.get_calls.append({"url": url, "headers": headers or {}})
        result = self.get_results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    def post(self, url, data=None, headers=None, timeout=None):
        self.post_calls.append({"url": url, "data": data, "headers": headers or {}})
        result = self.post_results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


@pytest.fixture
def client(monkeypatch):
    # A fresh Settings per test, so a test may change it freely.
    monkeypatch.setattr("app.services.api_client.get_settings", Settings)
    instance = APIClient()
    instance.session = FakeSession()
    instance.routes = ROUTES
    # A public caller IP by default, so the public-IP lookup is not consulted.
    token = client_ip.set("158.140.170.57")
    yield instance
    client_ip.reset(token)


# ----------------------------------------------------------- routes and encoding


def test_routes_survive_encryption_and_are_not_readable(tmp_path) -> None:
    key = Fernet.generate_key().decode()
    path = tmp_path / "routes.enc"
    path.write_bytes(encrypt_routes(ROUTES, key))

    assert load_routes(key, path) == ROUTES
    assert b"detail" not in path.read_bytes()


def test_without_a_key_there_are_no_routes() -> None:
    assert load_routes("") == {}


@pytest.mark.parametrize("key", ["not-a-key", Fernet.generate_key().decode()])
def test_a_wrong_key_is_reported_by_name(key) -> None:
    with pytest.raises(RuntimeError, match="UPSTREAM_ROUTES_KEY"):
        load_routes(key)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # Entity IDs are URL-safe base64: the padding must survive, or the upstream
        # answers 400 invalid id.
        ("muM28NSb_I4rz-obNKpgpKA==", "muM28NSb_I4rz-obNKpgpKA=="),
        ("ridwan halim uty", "ridwan%20halim%20uty"),
        ("gadjah mada", "gadjah%20mada"),
    ],
)
def test_quote_segment_preserves_padding_and_encodes_spaces(raw, expected) -> None:
    assert _quote_segment(raw) == expected


def test_fetch_fills_the_route_template(client) -> None:
    client.session.get_results.append(FakeResponse({"status": "success", "data": []}))
    client.fetch("prodi.homebase-lecturers", "abc==", "20241&x=1")

    url = client.session.get_calls[0]["url"]
    assert url == (
        "https://upstream.example.test/base"
        "/prodi/homebase-lecturers/abc==?semester=20241%26x=1"
    )


# ---------------------------------------------------------------- decrypt flow


def test_encrypted_envelope_is_decrypted_and_rewrapped(client) -> None:
    ciphertext = "9lqDIEAB" + "x" * 90
    client.session.get_results.append(
        FakeResponse({"status": "success", "data": ciphertext})
    )
    client.session.post_results.append(
        FakeResponse({"mahasiswa": [{"nama": "RIDWAN HALIM"}]})
    )

    result = client.fetch("search.all", "ridwan halim")

    # The ciphertext was posted verbatim as text/plain to the decrypt endpoint.
    post = client.session.post_calls[0]
    assert post["url"] == client.settings.upstream_decrypt_url
    assert post["data"] == ciphertext.encode("utf-8")
    assert post["headers"]["content-type"] == "text/plain"
    assert post["headers"]["accept"] == "*/*"
    assert post["headers"]["origin"] == client.settings.upstream_origin
    # The site does not send x-user-ip on the decrypt call, so neither do we.
    assert "x-user-ip" not in post["headers"]

    # Shape matches the plain endpoints so callers see one envelope.
    assert result == {
        "status": "success",
        "data": {"mahasiswa": [{"nama": "RIDWAN HALIM"}]},
    }


def test_plain_payload_is_passed_through_untouched(client) -> None:
    payload = {"status": "success", "data": [{"id": "abc", "nama": "UGM"}]}
    client.session.get_results.append(FakeResponse(payload))

    assert client.fetch("search.pt", "mada") == payload
    assert client.session.post_calls == []  # no decrypt leg


def test_short_string_data_is_not_treated_as_ciphertext(client) -> None:
    payload = {"status": "success", "data": "OK"}
    client.session.get_results.append(FakeResponse(payload))

    assert client.fetch("stats.fields") == payload
    assert client.session.post_calls == []


def test_decrypt_failure_reports_502(client) -> None:
    client.session.get_results.append(
        FakeResponse({"status": "success", "data": "9lqDIEAB" + "x" * 90})
    )
    client.session.post_results.extend(
        [ConnectionError("https://secret.example.test"), ConnectionError("https://secret.example.test")]
    )

    result = client.fetch("search.all", "x")
    assert result["code"] == 502
    assert result["error"] == "Decryption failed"
    # The underlying reason must survive, or a block is indistinguishable from a timeout.
    assert result["decrypt_failure"] == "connection error; connection error"
    assert "secret.example" not in str(result)


def test_decrypt_http_block_reports_the_status(client) -> None:
    client.session.get_results.append(
        FakeResponse({"status": "success", "data": "9lqDIEAB" + "x" * 90})
    )
    client.session.post_results.extend(
        [FakeResponse(status_code=403), FakeResponse(status_code=403)]
    )

    result = client.fetch("search.all", "x")
    assert result["decrypt_failure"] == "http 403; http 403"


def test_image_response_returns_raw_bytes(client) -> None:
    client.session.get_results.append(
        FakeResponse(content_type="image/png", content=b"\x89PNG")
    )
    assert client.fetch("pt.logo", "abc==") == b"\x89PNG"


# ------------------------------------------------------------------ client IP


def test_caller_ip_is_forwarded_upstream(client) -> None:
    client.session.get_results.append(FakeResponse({"status": "success", "data": []}))
    client.fetch("stats.universities")

    headers = client.session.get_calls[0]["headers"]
    assert headers["x-user-ip"] == "158.140.170.57"
    assert "Chrome" in headers["user-agent"]


def test_proxy_forwarding_headers_are_never_sent(client) -> None:
    """No browser sends these, and a protective edge reads them as proxy spoofing."""
    client.session.get_results.append(FakeResponse({"status": "success", "data": []}))
    client.fetch("stats.universities")

    headers = client.session.get_calls[0]["headers"]
    assert "X-Forwarded-For" not in headers
    assert "X-Real-IP" not in headers


def test_full_client_hint_set_is_sent(client) -> None:
    """The UA and the sec-ch-ua hints must describe the same browser build."""
    client.session.get_results.append(FakeResponse({"status": "success", "data": []}))
    client.fetch("stats.universities")

    headers = client.session.get_calls[0]["headers"]
    for header in (
        "sec-ch-ua",
        "sec-ch-ua-arch",
        "sec-ch-ua-bitness",
        "sec-ch-ua-full-version",
        "sec-ch-ua-full-version-list",
        "sec-ch-ua-mobile",
        "sec-ch-ua-model",
        "sec-ch-ua-platform",
        "sec-ch-ua-platform-version",
        "sec-fetch-dest",
        "sec-fetch-mode",
        "sec-fetch-site",
        "accept-encoding",
        "accept-language",
        "priority",
        "dnt",
    ):
        assert header in headers, header
    assert "151" in headers["sec-ch-ua-full-version"]


def test_search_referer_mirrors_the_browser(client) -> None:
    client.session.get_results.append(FakeResponse({"status": "success", "data": []}))
    client.fetch("search.pt", "gadjah mada")

    referer = client.session.get_calls[0]["headers"]["referer"]
    assert referer.endswith("/search/gadjah%20mada")


def test_configured_cookie_is_replayed(client) -> None:
    client.settings.upstream_cookie = SecretStr("session=abc123")
    client.session.get_results.append(FakeResponse({"status": "success", "data": []}))
    client.fetch("stats.universities")

    assert client.session.get_calls[0]["headers"]["cookie"] == "session=abc123"


def test_private_caller_ip_falls_back_to_public_lookup(client) -> None:
    client_ip.set("127.0.0.1")
    # First GET answers the public-IP lookup, second is the real upstream call.
    client.session.get_results.append(FakeResponse({"ip": "45.64.99.10"}))
    client.session.get_results.append(FakeResponse({"status": "success", "data": []}))

    client.fetch("stats.universities")

    assert client.session.get_calls[0]["url"] == client.settings.ip_lookup_url
    assert client.session.get_calls[1]["headers"]["x-user-ip"] == "45.64.99.10"


def test_public_ip_lookup_is_cached_across_requests(client) -> None:
    client_ip.set(None)
    client.session.get_results.append(FakeResponse({"ip": "45.64.99.10"}))
    client.session.get_results.append(FakeResponse({"status": "success", "data": []}))
    client.session.get_results.append(FakeResponse({"status": "success", "data": []}))

    client.fetch("stats.universities")
    client.fetch("stats.programs")

    lookup_calls = [
        call for call in client.session.get_calls if call["url"] == client.settings.ip_lookup_url
    ]
    assert len(lookup_calls) == 1


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("158.140.170.57", True),
        ("2404:6800:4003::1", True),
        ("127.0.0.1", False),
        ("10.0.0.4", False),
        ("192.168.1.1", False),
        ("169.254.1.1", False),
        ("not-an-ip", False),
        (None, False),
    ],
)
def test_is_public_ip(value, expected) -> None:
    assert _is_public_ip(value) is expected


# ------------------------------------------------------------- fallback chain


def test_connection_error_falls_back_to_authenticated_upstream(client) -> None:
    client.settings.ridwaanhall_main_api = "https://authed.example"
    client.settings.ridwaanhall_x = "Host"
    client.settings.ridwaanhall_key = SecretStr("authed.example")

    client.session.get_results.append(ConnectionError("https://secret.example.test"))
    client.session.get_results.append(
        FakeResponse({"status": "success", "data": {"jumlah": 1}})
    )

    result = client.fetch("stats.universities")

    assert result == {"status": "success", "data": {"jumlah": 1}}
    assert client.session.get_calls[1]["url"].startswith("https://authed.example/")
    assert client.session.get_calls[1]["headers"]["Host"] == "authed.example"


def test_403_falls_back_then_reports_which_upstreams_failed(client) -> None:
    client.settings.ridwaanhall_main_api = "https://authed.example"

    client.session.get_results.append(FakeResponse(status_code=403))
    client.session.get_results.append(ConnectionError("https://secret.example.test"))

    result = client.fetch("stats.universities")

    assert result["code"] == 503
    assert result["error"] == "Connection error"
    assert result["upstreams_tried"] == [
        {"upstream": "public", "reason": "http 403"},
        {"upstream": "authenticated", "reason": "connection error"},
    ]


def test_client_error_is_returned_without_falling_back(client) -> None:
    client.settings.ridwaanhall_main_api = "https://authed.example"
    client.session.get_results.append(
        FakeResponse({"message": "GET /hidden/path: invalid id"}, status_code=400)
    )

    result = client.fetch("pt.detail", "x")

    assert result["code"] == 400
    assert "hidden" not in str(result)  # upstream error text can name its endpoints
    # A 4xx is a real answer from upstream, not a signal to try the other base.
    assert len(client.session.get_calls) == 1


def test_timeout_reports_408(client) -> None:
    client.session.get_results.append(Timeout("https://secret.example.test"))

    result = client.fetch("stats.universities")
    assert result["code"] == 408
    assert result["timeout_seconds"] == client.settings.api_timeout


def test_no_upstream_configured_is_distinguishable(client) -> None:
    client.settings.upstream_base_url = ""

    result = client.fetch("stats.universities")
    assert result["code"] == 503
    assert result["error"] == "No upstream configured"


def test_missing_route_key_is_reported_like_a_missing_upstream(client) -> None:
    client.routes = {}
    assert client.fetch("stats.universities")["error"] == "No upstream configured"
    assert client.session.get_calls == []


@pytest.mark.parametrize(("value", "expected"), [("none", None), ("", "chrome")])
def test_impersonation_can_be_turned_off(monkeypatch, value, expected) -> None:
    """Blank means 'use the default' everywhere, so opting out needs a keyword."""
    monkeypatch.setenv("UPSTREAM_IMPERSONATE", value)
    monkeypatch.setattr("app.services.api_client.get_settings", Settings)
    assert APIClient().session.impersonate == expected


def test_settings_are_created_once() -> None:
    assert get_settings() is get_settings()
