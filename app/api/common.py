from typing import Any

from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.removals import drop_removed, is_removed
from app.services.api_client import APIClient


settings = get_settings()
api_client = APIClient()


def removed_record() -> JSONResponse:
    """The answer for a record removed at the person's request (`app/core/removals.py`)."""
    return JSONResponse(
        status_code=410,
        content={
            "code": 410,
            "message": "This record was removed from Sivitas API at the request of the person it describes.",
            "credit": settings.required_credit_line,
        },
    )


def as_json(data: Any) -> Any:
    data = drop_removed(data)
    if isinstance(data, dict):
        data.setdefault("credit", settings.required_credit_line)

    if isinstance(data, dict) and isinstance(data.get("code"), int) and data["code"] >= 400:
        return JSONResponse(content=data, status_code=data["code"])
    return data
