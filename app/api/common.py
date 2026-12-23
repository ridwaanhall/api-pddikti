from typing import Any

from fastapi.responses import JSONResponse, Response

from app.core.config import get_settings
from app.core.removals import drop_removed, is_removed
from app.services.api_client import APIClient


settings = get_settings()
api_client = APIClient()


def respond(route: str, *values: str) -> Any:
    """Answer with the data of a named upstream route (`app/services/upstream_routes.py`)."""
    data = api_client.fetch(route, *values)
    if isinstance(data, bytes):
        return Response(data, media_type="image/png")

    data = drop_removed(data)
    if isinstance(data, dict):
        data.setdefault("credit", settings.required_credit_line)
        if isinstance(data.get("code"), int) and data["code"] >= 400:
            return JSONResponse(data, status_code=data["code"])
    return data


def respond_person(route: str, person_id: str) -> Any:
    """Like `respond`, but 410 for a record removed at the person's request."""
    if is_removed(person_id):
        return JSONResponse(
            {
                "code": 410,
                "message": "This record was removed from Sivitas API at the request of the person it describes.",
                "credit": settings.required_credit_line,
            },
            status_code=410,
        )
    return respond(route, person_id)
