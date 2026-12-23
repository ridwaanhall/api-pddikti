import ipaddress
import threading
import time
from typing import Any
from urllib.parse import quote, unquote

from curl_cffi.requests import Response, Session
from curl_cffi.requests.exceptions import RequestException, Timeout

from app.core.config import get_settings
from app.core.request_context import client_ip
from app.services.open_data import (
    OpenData,
    RecordNotFound,
    SourceStatus,
    UnreadableSource,
    new_session,
)
from app.services.upstream_routes import load_routes


# One coherent browser identity: the User-Agent, the client hints and the TLS profile all
# describe the same browser build.
BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36 Edg/151.0.0.0"
)
BROWSER_HEADERS = {
    "accept": "application/json, text/plain, */*",
    "accept-encoding": "gzip, deflate, br, zstd",
    "accept-language": "en-US,en;q=0.9,id;q=0.8",
    "dnt": "1",
    "priority": "u=1, i",
    "sec-ch-ua": '"Not=A?Brand";v="99", "Microsoft Edge";v="151", "Chromium";v="151"',
    "sec-ch-ua-arch": '"x86"',
    "sec-ch-ua-bitness": '"64"',
    "sec-ch-ua-full-version": '"151.0.4129.107"',
    "sec-ch-ua-full-version-list": (
        '"Not=A?Brand";v="99.0.0.0", "Microsoft Edge";v="151.0.4129.107", '
        '"Chromium";v="151.0.7922.174"'
    ),
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-model": '""',
    "sec-ch-ua-platform": '"Windows"',
    "sec-ch-ua-platform-version": '"19.0.0"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "user-agent": BROWSER_USER_AGENT,
}
IMPERSONATE_OFF = {"none", "off", "false", "disabled", "0"}


def _is_public_ip(value: str | None) -> bool:
    """True when the address is routable on the public internet."""
    try:
        address = ipaddress.ip_address((value or "").strip().strip("[]"))
    except ValueError:
        return False
    return not (
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
    )


def _failure_reason(exc: RequestException) -> str:
    return "timeout" if isinstance(exc, Timeout) else "connection error"


def _error(code: int, error: str, message: str, **details: Any) -> dict[str, Any]:
    """An error answer. Only fixed text goes in, never anything the upstream sent."""
    return {"code": code, "error": error, "message": message, **details}


def _not_configured() -> dict[str, Any]:
    return _error(
        503, "No upstream configured", "This deployment has no data source configured."
    )


def _http_error(status_code: int) -> dict[str, Any]:
    return _error(
        status_code,
        "HTTP error occurred",
        f"The data source answered with HTTP {status_code}.",
    )


def _not_offered() -> dict[str, Any]:
    return _error(
        404,
        "Not offered by the data source",
        "The data source shows this data only on its own website, after a human "
        "verification, so this API cannot return it.",
    )


def _unreachable(failures: list[dict[str, str]]) -> dict[str, Any]:
    return _error(
        503,
        "Connection error",
        "Unable to connect to the data source. Please try again later.",
        upstreams_tried=failures,
    )


class _NotConfigured(Exception):
    """The deployment lacks the host or the path of an open source."""


def _is_encrypted_envelope(payload: Any) -> bool:
    return (
        isinstance(payload, dict)
        and payload.get("status") == "success"
        and isinstance(payload.get("data"), str)
        and len(payload["data"]) > 32
    )


def _quote_segment(value: str) -> str:
    # '=' must survive: entity IDs are URL-safe base64, and the upstream rejects %3D.
    return quote(unquote(value), safe="=")


class _PublicIPCache:
    """Caches this server's own public IP so the lookup is not repeated per request."""

    def __init__(self) -> None:
        self._value: str | None = None
        self._expires_at = 0.0
        self._lock = threading.Lock()

    def get(self, session: Session, url: str, timeout: int, ttl: int) -> str | None:
        with self._lock:
            # Guard on the deadline, not on _value: a failed lookup must back off too.
            if time.monotonic() < self._expires_at:
                return self._value
            try:
                response = session.get(
                    url, timeout=timeout, headers={"accept": "application/json"}
                )
                resolved = response.json().get("ip")
            except (RequestException, ValueError, AttributeError):
                resolved = None

            if _is_public_ip(resolved):
                self._value = resolved
                self._expires_at = time.monotonic() + ttl
            else:
                self._expires_at = time.monotonic() + 60
            return self._value


class APIClient:
    """Fetches data from the configured upstreams.

    Routes with an open source are read from it (`app/services/open_data.py`). For the
    others, the primary upstream needs no credentials but encrypts some payloads, which are
    exchanged for plaintext at its decrypt endpoint. An authenticated upstream can be
    configured as a fallback for when the primary is unreachable.
    """

    def __init__(self) -> None:
        self.settings = settings = get_settings()
        self.routes = load_routes(settings.upstream_routes_key.get_secret_value())
        self.decrypt_timeout = settings.decrypt_timeout or max(settings.api_timeout, 20)
        impersonate = settings.upstream_impersonate
        self.session = Session(
            impersonate=None if impersonate.lower() in IMPERSONATE_OFF else impersonate
        )
        self._public_ip = _PublicIPCache()
        self.open_session = new_session()
        self.open_data = OpenData(
            self._get_open, settings.open_data_base_url, settings.upstream_origin
        )

    def fetch(self, route: str, *values: str) -> Any:
        """Call a named upstream route, filling its template with `values`.

        Returns the JSON payload, the raw bytes of an image, or an error answer.
        """
        if route in self.open_data.readers:
            return self._fetch_open(route, values)

        attempts = self._attempts(route, values)
        if not attempts or route not in self.routes:
            return _not_configured()

        path = self.routes[route].format(*map(_quote_segment, values))
        failures: list[dict[str, str]] = []
        for name, base_url, headers in attempts:
            try:
                response = self.session.get(
                    f"{base_url}/{path}", headers=headers, timeout=self.settings.api_timeout
                )
            except RequestException as exc:
                failures.append({"upstream": name, "reason": _failure_reason(exc)})
                continue

            # A block or an upstream fault is worth trying on the other upstream. Any
            # other status is a real answer.
            if response.status_code == 403 or response.status_code >= 500:
                failures.append({"upstream": name, "reason": f"http {response.status_code}"})
                continue
            if response.status_code >= 400:
                if response.status_code == 404:
                    return _not_offered()
                return _http_error(response.status_code)
            return self._read(response, headers)

        if any(failure["reason"] == "timeout" for failure in failures):
            return self._timed_out(failures)
        return _unreachable(failures)

    def _timed_out(self, failures: list[dict[str, str]]) -> dict[str, Any]:
        return _error(
            408,
            "Request timed out",
            f"The data source did not answer within {self.settings.api_timeout} "
            "seconds. Please try again later.",
            timeout_seconds=self.settings.api_timeout,
            upstreams_tried=failures,
        )

    def _fetch_open(self, route: str, values: tuple[str, ...]) -> dict[str, Any]:
        """Read a route from its open source."""
        try:
            return {"status": "success"} | self.open_data.readers[route](*values)
        except _NotConfigured:
            return _not_configured()
        except RecordNotFound:
            return _error(
                404,
                "Record not found",
                "No record has this id. Use an id from the search endpoints.",
            )
        except SourceStatus as exc:
            return _http_error(exc.status_code)
        except UnreadableSource:
            return _error(
                502,
                "Unreadable answer",
                "The data source answered in a form this API cannot read.",
            )
        except RequestException as exc:
            failures = [{"upstream": "open", "reason": _failure_reason(exc)}]
            if isinstance(exc, Timeout):
                return self._timed_out(failures)
            return _unreachable(failures)

    def _get_open(self, base_url: str, route: str, *values: str) -> Response:
        if not base_url or route not in self.routes:
            raise _NotConfigured
        path = self.routes[route].format(*map(_quote_segment, values))
        response = self.open_session.get(
            f"{base_url}/{path}", timeout=self.settings.api_timeout
        )
        if response.status_code >= 400:
            raise SourceStatus(response.status_code)
        return response

    def _attempts(
        self, route: str, values: tuple[str, ...]
    ) -> list[tuple[str, str, dict[str, str]]]:
        """The configured upstreams to try, in order, as (name, base URL, headers)."""
        settings = self.settings
        attempts = []

        if settings.upstream_base_url:
            headers = self._browser_headers(route, values)
            if caller_ip := self._client_ip():
                headers["x-user-ip"] = caller_ip
            attempts.append(("public", settings.upstream_base_url, headers))

        if settings.ridwaanhall_main_api:
            credentials = {
                settings.ridwaanhall_api_x: settings.ridwaanhall_api_key,
                settings.ridwaanhall_x: settings.ridwaanhall_key,
                settings.ridwaanhall_hash_x: settings.ridwaanhall_hash_key,
            }
            headers = {
                name: BROWSER_HEADERS[name]
                for name in ("accept", "accept-language", "user-agent")
            } | {name: value.get_secret_value() for name, value in credentials.items() if name}
            attempts.append(("authenticated", settings.ridwaanhall_main_api, headers))

        return attempts

    def _client_ip(self) -> str | None:
        """The caller's IP, or this server's own when the caller's is not routable."""
        caller_ip = client_ip.get()
        if _is_public_ip(caller_ip):
            return caller_ip
        if not self.settings.ip_lookup_url:
            return None
        return self._public_ip.get(
            self.session,
            self.settings.ip_lookup_url,
            self.settings.api_timeout,
            self.settings.ip_cache_ttl,
        )

    def _browser_headers(self, route: str, values: tuple[str, ...]) -> dict[str, str]:
        """The header set a browser sends to the upstream site.

        X-Forwarded-For and X-Real-IP are left out on purpose, since no browser sends them.
        """
        referer = f"{self.settings.upstream_origin}/"
        if route.startswith("search."):
            referer += f"search/{_quote_segment(values[0])}"
        headers = BROWSER_HEADERS | {"referer": referer}
        if cookie := self.settings.upstream_cookie.get_secret_value():
            headers["cookie"] = cookie
        return headers

    def _read(self, response: Response, headers: dict[str, str]) -> Any:
        if "image" in response.headers.get("Content-Type", ""):
            return response.content
        try:
            payload = response.json()
        except ValueError:
            return _error(
                502, "Invalid JSON response", "The data source returned malformed JSON."
            )
        if not _is_encrypted_envelope(payload):
            return payload

        decrypted, failure = self._decrypt(payload["data"], headers)
        if failure:
            return _error(
                502,
                "Decryption failed",
                "The data source returned an encrypted payload that could not be "
                "decrypted. Please try again later.",
                decrypt_failure=failure,
            )
        # Wrap it again so encrypted and plain endpoints share one response shape.
        return {"status": "success", "data": decrypted}

    def _decrypt(self, ciphertext: str, headers: dict[str, str]) -> tuple[Any, str | None]:
        """Exchange ciphertext for JSON. Returns `(data, None)` or `(None, reason)`.

        Callers see the reason, so it is only ever built from fixed strings.
        """
        if not self.settings.upstream_decrypt_url:
            return None, "no decrypt endpoint configured"

        headers = headers | {
            "accept": "*/*",
            "content-type": "text/plain",
            "origin": self.settings.upstream_origin,
        }
        headers.pop("x-user-ip", None)

        reasons: list[str] = []
        for _ in range(2):
            try:
                response = self.session.post(
                    self.settings.upstream_decrypt_url,
                    data=ciphertext.encode(),
                    headers=headers,
                    timeout=self.decrypt_timeout,
                )
                if response.status_code < 400:
                    return response.json(), None
                reasons.append(f"http {response.status_code}")
            except RequestException as exc:
                reasons.append(_failure_reason(exc))
            except ValueError:
                reasons.append("invalid json")
        return None, "; ".join(reasons)
