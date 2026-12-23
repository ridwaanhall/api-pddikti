"""Tests for the playground's opaque execution endpoint.

The point of POST /web/execute is that whatever a user types stays in the request body
and never reaches a URL. These tests pin that behaviour plus the catalog guard that keeps
the endpoint from becoming an open proxy.
"""

import re
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.common import api_client
from app.main import app


client = TestClient(app)


def _operation_ids(group: str) -> list[str]:
    page = client.get(f"/web/routes/{group}").text
    return re.findall(r'data-operation-id="([^"]+)"', page)


def test_playground_page_serves_cards_and_script() -> None:
    response = client.get("/web/routes/search")
    assert response.status_code == 200
    assert "data-endpoint-card" in response.text
    assert "/static/playground.js" in response.text
    assert "playground-config" in response.text


def test_static_playground_script_is_served() -> None:
    response = client.get("/static/playground.js")
    assert response.status_code == 200
    assert "web/execute" in response.text


def test_execute_sends_value_in_body_not_url(fetch) -> None:
    operation_id = next(oid for oid in _operation_ids("search") if "search_pt" in oid)

    response = client.post(
        "/web/execute",
        json={
            "operation_id": operation_id,
            "group": "search",
            "params": {"keyword": "gadjah mada"},
        },
    )

    assert response.status_code == 200
    assert response.json()["data"][0]["nama"] == "UGM"
    # The request line carries no user input at all.
    assert response.request.url.path == "/web/execute"
    assert "gadjah" not in str(response.request.url)
    # ...but it did reach the upstream client.
    assert fetch.calls == [("search.pt", "gadjah mada")]


def test_execute_preserves_base64_padding_in_ids(fetch) -> None:
    operation_id = next(oid for oid in _operation_ids("pt") if "pt_detail" in oid)
    entity_id = "muM28NSb_I4rz-obNKpgpKA=="

    response = client.post(
        "/web/execute",
        json={"operation_id": operation_id, "group": "pt", "params": {"id_pt": entity_id}},
    )

    assert response.status_code == 200
    # '=' must survive the whole round trip or upstream answers 400 invalid id.
    assert fetch.calls == [("pt.detail", entity_id)]


def test_execute_rejects_unknown_operation() -> None:
    response = client.post(
        "/web/execute", json={"operation_id": "not-a-real-operation", "group": "pt"}
    )
    assert response.status_code == 404


def test_execute_rejects_operation_from_another_group() -> None:
    operation_id = next(oid for oid in _operation_ids("search") if "search_pt" in oid)
    response = client.post(
        "/web/execute",
        json={"operation_id": operation_id, "group": "pt", "params": {"keyword": "x"}},
    )
    assert response.status_code == 404


def test_execute_requires_path_parameters() -> None:
    operation_id = next(oid for oid in _operation_ids("search") if "search_pt" in oid)
    response = client.post(
        "/web/execute", json={"operation_id": operation_id, "group": "search", "params": {}}
    )
    assert response.status_code == 422


def test_execute_passes_through_binary_responses(fetch) -> None:
    operation_id = next(oid for oid in _operation_ids("pt") if "pt_logo" in oid)

    fetch.answer = b"\x89PNG\r\n\x1a\n"
    response = client.post(
        "/web/execute",
        json={"operation_id": operation_id, "group": "pt", "params": {"id_pt": "abc=="}},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")


def test_retired_stats_endpoints_are_gone() -> None:
    for path in [
        "/api/stats/mhs-count-gender/",
        "/api/stats/dosen-count-bidang/",
        "/api/stats/pt-count-province/",
        "/api/stats/prodi-count-akreditasi/",
        "/api/stats/mhs-count/",
        "/api/stats/dosen-count/",
    ]:
        assert client.get(path).status_code == 404, path


def test_every_published_endpoint_answers(monkeypatch, open_source) -> None:
    """Each endpoint uses a route name that exists and fills all of its values."""
    urls = []

    class Answer:
        status_code = 200
        headers = {"Content-Type": "application/json"}

        def json(self):
            return {"status": "success", "data": []}

    def fake_get(url, **_kwargs):
        urls.append(url)
        return Answer()

    monkeypatch.setattr(api_client.session, "get", fake_get)
    values = {"id_pt": "000001", "id_prodi": "000001-11111"}
    paths = client.get("/api/openapi.json").json()["paths"]
    api_paths = [path for path in paths if path.startswith("/api/") and path != "/api/"]
    for path in api_paths:
        url = re.sub(r"{(\w+)}", lambda match: values.get(match[1], "x"), path)
        assert client.get(url).status_code == 200, path

    upstream_urls = {url for url in urls if url.startswith("https://upstream.example.test/")}
    from_open_sources = 21
    assert len(api_paths) == 44
    assert len(upstream_urls) == 44 - from_open_sources


def test_overview_reports_upstream_configuration() -> None:
    payload: dict[str, Any] = client.get("/api/").json()
    assert payload["upstream"]["primary"]["configured"] is True
    assert payload["upstream"]["primary"]["requires_credentials"] is False


@pytest.mark.parametrize(
    "path",
    [
        "/web/%2e%2e/robots.txt",
        "/web/%2e%2e/web/%2e%2e/robots.txt",
        "/web/search/%2e%2e/%2e%2e/robots.txt",
        "/web/search/pt/%2e/",
    ],
)
def test_proxy_cannot_leave_the_api_prefix(path) -> None:
    """Dot segments would be collapsed into a request for any route the app mounts."""
    assert client.get(path).status_code == 400


def test_proxy_keeps_reserved_characters_in_the_path(fetch) -> None:
    """An encoded '?' belongs to the keyword; it must not start a query string."""
    assert client.get("/web/search/pt/a%3Fb=c/").status_code == 200
    assert fetch.calls == [("search.pt", "a?b=c")]


def test_execute_rejects_dot_segments(fetch) -> None:
    operation_id = next(oid for oid in _operation_ids("pt") if "pt_prodi" in oid)
    response = client.post(
        "/web/execute",
        json={
            "operation_id": operation_id,
            "group": "pt",
            "params": {"id_pt": "..", "id_thsmt": ".."},
        },
    )
    assert response.status_code == 400
    assert fetch.calls == []


def test_execute_treats_a_url_as_plain_text(fetch) -> None:
    operation_id = next(oid for oid in _operation_ids("search") if "search_pt" in oid)
    client.post(
        "/web/execute",
        json={
            "operation_id": operation_id,
            "group": "search",
            "params": {"keyword": "http:evil.test"},
        },
    )
    assert fetch.calls == [("search.pt", "http:evil.test")]
