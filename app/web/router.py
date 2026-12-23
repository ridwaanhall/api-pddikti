from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx2
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse, Response
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from app.api.router import ROUTE_GROUPS
from app.core.config import get_settings


router = APIRouter(tags=["web"])
settings = get_settings()
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


def _brand_context(request: Request) -> dict[str, Any]:
    """Branding and chrome shared by every rendered page."""
    return {
        "brand_name": settings.brand_name,
        "brand_owner": settings.brand_owner,
        "brand_tagline": settings.brand_tagline,
        "maintainer": settings.maintainer,
        "data_source_name": settings.data_source_name,
        "disclaimer": settings.disclaimer_text,
        "credit_line": settings.required_credit_line,
        "canonical_base_url": settings.public_base_url or str(request.base_url).rstrip("/"),
        "alternative_endpoints": settings.alternative_endpoints,
        "favicon_url": settings.favicon_url,
        "analytics_id": settings.analytics_id,
        "api_version": settings.api_version,
    }


def _playground_groups(request: Request) -> list[dict[str, Any]]:
    """The data endpoints of the OpenAPI schema, grouped for the playground."""
    operations: dict[str, list[dict[str, Any]]] = {}
    for api_path, methods in request.app.openapi()["paths"].items():
        if not api_path.startswith("/api/"):
            continue
        operation = methods["get"]  # the API is read-only
        operations.setdefault(operation["tags"][0], []).append(
            {
                "id": operation["operationId"].lower(),
                "summary": operation["summary"],
                "description": operation["description"],
                "api_path": api_path,
                "web_path": api_path.replace("/api/", "/web/", 1),
                "parameters": [
                    {
                        "name": parameter["name"],
                        "title": parameter["schema"]["title"],
                        "description": parameter["description"],
                    }
                    for parameter in operation.get("parameters", [])
                ],
            }
        )
    return [
        {**group._asdict(), "operations": operations[group.tag]} for group in ROUTE_GROUPS
    ]


def _render_playground(
    request: Request, group_key: str, operation_id: str | None = None
) -> Response:
    """The playground page for one group, or for one of its operations."""
    groups = _playground_groups(request)
    group = next((group for group in groups if group["key"] == group_key), None)
    if group is None:
        raise HTTPException(status_code=404, detail="Route group not found")

    shown = group["operations"]
    if operation_id:
        shown = [operation for operation in shown if operation["id"] == operation_id]
        if not shown:
            raise HTTPException(status_code=404, detail="Route detail not found")

    context = _brand_context(request) | {
        "active_page": "web",
        "groups": groups,
        "selected_group": group,
        "rendered_operations": shown,
        "public_api_base_url": f"{str(request.base_url).rstrip('/')}/api",
        "total_endpoints": sum(len(group["operations"]) for group in groups),
    }
    return templates.TemplateResponse(request, "web_index.html", context)


@router.get("/")
def landing_page(request: Request):
    context = {
        **_brand_context(request),
        "active_page": "landing",
        "api_available": settings.api_availability,
        "last_updated": settings.last_update,
    }
    return templates.TemplateResponse(request, "landing.html", context)


@router.get("/web")
@router.get("/web/")
def web_api_home(request: Request):
    return _render_playground(request, "search")


@router.get("/web/routes/{group_key}")
def web_group_routes(request: Request, group_key: str):
    return _render_playground(request, group_key)


@router.get("/web/routes/{group_key}/{operation_id}")
def web_route_detail(request: Request, group_key: str, operation_id: str):
    return _render_playground(request, group_key, operation_id)


class ExecuteRequest(BaseModel):
    """Playground execution request.

    Parameter values travel in the body rather than the URL so that whatever the user types
    never lands in the address bar, the browser's network log, or a server access log.
    """

    operation_id: str = Field(min_length=1)
    group: str
    params: dict[str, str] = Field(default_factory=dict)


async def _call_api(request: Request, api_path: str) -> Response:
    """Call this same app's API over ASGI, without a network round trip.

    `api_path` is an already percent-encoded path below `/api/`. The host and prefix are
    fixed here, and dot segments are refused because the client collapses them, which would
    let a caller climb out of `/api/` into any other route the app mounts.
    """
    if any(segment in {".", ".."} for segment in api_path.split("/")):
        raise HTTPException(status_code=400, detail="Invalid path")

    transport = httpx2.ASGITransport(app=request.app)
    async with httpx2.AsyncClient(transport=transport, timeout=None) as client:
        answer = await client.get(f"http://local/api/{api_path}")

    headers = {
        key: value for key, value in answer.headers.items() if key != "content-length"
    }
    return Response(answer.content, status_code=answer.status_code, headers=headers)


@router.post("/web/execute", include_in_schema=False)
async def web_execute(request: Request, payload: ExecuteRequest):
    # Only published operations may be called, so this is not a proxy to any other route.
    operation = next(
        (
            operation
            for group in _playground_groups(request)
            if group["key"] == payload.group
            for operation in group["operations"]
            if operation["id"] == payload.operation_id
        ),
        None,
    )
    if operation is None:
        raise HTTPException(status_code=404, detail="Unknown operation")

    api_path = operation["api_path"].removeprefix("/api/")
    for parameter in operation["parameters"]:
        name = parameter["name"]
        value = payload.params.get(name, "").strip()
        if not value:
            raise HTTPException(
                status_code=422, detail=f"Missing required path parameter: {name}"
            )
        api_path = api_path.replace(f"{{{name}}}", quote(value, safe="="))
    return await _call_api(request, api_path)


@router.get("/web/api-overview", include_in_schema=False)
@router.get("/web/api-overview/", include_in_schema=False)
async def web_api_overview(request: Request):
    return await _call_api(request, "")


@router.get("/web/{forward_path:path}", include_in_schema=False)
async def web_api_proxy(request: Request, forward_path: str):
    # Starlette hands over the decoded path, so it is encoded again: otherwise a '?' or '#'
    # typed as part of a keyword would be read as URL syntax.
    return await _call_api(request, quote(forward_path, safe="/="))


@router.get("/robots.txt")
def robots_txt():
    base_url = settings.public_base_url
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow:",
        "",
        f"Sitemap: {base_url}/sitemap.xml",
    ]
    return PlainTextResponse("\n".join(lines), media_type="text/plain; charset=utf-8")


@router.get("/sitemap.xml")
def sitemap_xml(request: Request):
    pages = [
        ("/", "1.0", "daily"),
        ("/web", "0.9", "daily"),
        ("/api/", "0.9", "daily"),
        ("/api/docs", "0.7", "weekly"),
        ("/api/redoc", "0.7", "weekly"),
    ]
    for group in _playground_groups(request):
        group_path = f"/web/routes/{group['key']}"
        pages.append((group_path, "0.8", "weekly"))
        for operation in group["operations"]:
            pages.append((f"{group_path}/{operation['id']}", "0.7", "weekly"))
            if not operation["parameters"]:
                pages.append((operation["web_path"], "0.7", "weekly"))

    lastmod = settings.last_update.split("T")[0]
    urls = "\n".join(
        f"  <url>\n"
        f"    <loc>{settings.public_base_url}{path}</loc>\n"
        f"    <lastmod>{lastmod}</lastmod>\n"
        f"    <changefreq>{changefreq}</changefreq>\n"
        f"    <priority>{priority}</priority>\n"
        f"  </url>"
        for path, priority, changefreq in pages
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n</urlset>"
    )
    return Response(xml, media_type="application/xml; charset=utf-8")
