from datetime import UTC, datetime

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings
from app.core.request_context import client_ip


TERMS_URL = "https://github.com/ridwaanhall/api-pddikti/blob/main/HOSTED_API_TERMS.md"
RETRY_AFTER_SECONDS = 3600


def _extract_client_ip(request: Request) -> str | None:
    if forwarded_for := request.headers.get("x-forwarded-for"):
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else None


class ClientIPMiddleware(BaseHTTPMiddleware):
    """Make the caller's IP available to the upstream client."""

    async def dispatch(self, request: Request, call_next):
        token = client_ip.set(_extract_client_ip(request))
        try:
            return await call_next(request)
        finally:
            client_ip.reset(token)


class APIStatusMiddleware(BaseHTTPMiddleware):
    """Answer 503 on the data endpoints while `API_AVAILABILITY` is off."""

    always_open = ("/api/docs", "/api/openapi.json", "/api/redoc")

    async def dispatch(self, request: Request, call_next):
        settings = get_settings()
        path = request.url.path
        if (
            settings.api_availability
            or not path.startswith("/api")
            or path in {"/api", "/api/"}
            or path.startswith(self.always_open)
        ):
            return await call_next(request)

        base_url = str(request.base_url).rstrip("/")
        return JSONResponse(
            {
                "success": False,
                "status": {
                    "http_code": 503,
                    "code": "API_TEMPORARILY_UNAVAILABLE",
                    "message": (
                        "This endpoint is temporarily unavailable due to high "
                        "traffic and protection limits."
                    ),
                },
                "credit": settings.required_credit_line,
                "request": {
                    "method": request.method,
                    "path": path,
                    "timestamp": datetime.now(UTC).isoformat(),
                },
                "documentation": {
                    "overview": f"{base_url}/api/",
                    "swagger": f"{base_url}/api/docs",
                    "redoc": f"{base_url}/api/redoc",
                    "openapi": f"{base_url}/api/openapi.json",
                },
                "alternative_endpoints": settings.alternative_endpoints,
                "support": {
                    "message": (
                        "If this issue persists, please check service status on "
                        "the overview endpoint and contact support."
                    ),
                    **settings.support_links,
                },
                "retry_after_seconds": RETRY_AFTER_SECONDS,
            },
            status_code=503,
            headers={"Retry-After": str(RETRY_AFTER_SECONDS)},
        )


class ResponseHeadersMiddleware(BaseHTTPMiddleware):
    """Add the SEO and security headers, plus the credit and terms on `/api` answers."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        headers = {
            "X-Robots-Tag": "index, follow",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "X-Frame-Options": "SAMEORIGIN",
        }
        if request.url.path.startswith("/api"):
            credit = get_settings().required_credit_line
            headers["X-Project-Credit"] = credit.replace("©", "(C)")
            headers["Link"] = f'<{TERMS_URL}>; rel="terms-of-service"'
        for name, value in headers.items():
            response.headers.setdefault(name, value)
        return response
