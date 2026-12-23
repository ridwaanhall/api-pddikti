from datetime import UTC, datetime

from fastapi import APIRouter

from app.api.common import settings


router = APIRouter(tags=["overview"])


@router.get(
    "/",
    summary="API overview",
    description="Return API metadata, service status, and support information.",
)
def api_overview():
    public_base_url = settings.public_base_url
    api_base_url = f"{public_base_url}/api"
    now_iso = datetime.now(UTC).isoformat()

    documentation = {
        "overview": f"{api_base_url}/",
        "swagger": f"{api_base_url}/docs",
        "redoc": f"{api_base_url}/redoc",
        "openapi": f"{api_base_url}/openapi.json",
        "web_explorer": f"{public_base_url}/web",
    }

    support = settings.support_links
    alternatives = settings.alternative_endpoints

    service = {
        "name": settings.brand_name,
        "version": settings.api_version,
        "base_url": f"{api_base_url}/",
        "description": settings.brand_tagline,
        "last_update": settings.last_update,
        "generated_at": now_iso,
    }

    if settings.api_availability:
        availability = {
            "state": "operational",
            "code": "SERVICE_AVAILABLE",
            "http_code": 200,
            "message": (
                "API service is operational. Endpoints without an open data source "
                "return no data; see limited_endpoints."
            ),
            "limited_endpoints": [
                {
                    "scope": (
                        "Lecturers, students, and the university and study program "
                        "endpoints other than detail, search and program lists"
                    ),
                    "response_code": 404,
                }
            ],
        }
    else:
        availability = {
            "state": "limited",
            "code": "SERVICE_LIMITED_HIGH_TRAFFIC",
            "http_code": 200,
            "message": (
                "Service is running in limited mode due to high traffic. "
                "Use this endpoint and documentation links for status and guidance."
            ),
            "limited_endpoints": [
                {
                    "scope": "Most /api endpoints except overview and documentation routes",
                    "response_code": 503,
                    "retry_after_seconds": 3600,
                }
            ],
        }

    # Surfaced so a misconfigured deployment is diagnosable without reading logs: a
    # connection error against a configured host means something very different from one
    # against a host that was never set.
    upstream = {
        "primary": {
            "name": "Primary upstream",
            "configured": bool(settings.upstream_base_url),
            "requires_credentials": False,
        },
        "open_data": {
            "name": "Open statistics portal",
            "configured": bool(settings.open_data_base_url),
            "requires_credentials": False,
        },
        "fallback": {
            "name": "Authenticated fallback upstream",
            "configured": bool(settings.ridwaanhall_main_api),
            "requires_credentials": True,
        },
    }

    return {
        "success": True,
        "status": {
            "http_code": 200,
            "code": "API_OVERVIEW_OK",
            "message": "API overview retrieved successfully.",
        },
        "credit": settings.required_credit_line,
        "disclaimer": settings.disclaimer_text,
        "service": service,
        "availability": availability,
        "upstream": upstream,
        "documentation": documentation,
        "support": support,
        "alternative_endpoints": alternatives,
    }
