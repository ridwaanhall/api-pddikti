from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.router import router as api_router
from app.core.config import get_settings
from app.core.middleware import (
    TERMS_URL,
    APIStatusMiddleware,
    ClientIPMiddleware,
    ResponseHeadersMiddleware,
)
from app.web.router import router as web_router


settings = get_settings()

app = FastAPI(
    debug=settings.debug,
    title=settings.brand_name,
    description=(
        f"{settings.brand_tagline} Covers universities, study programs, lecturers, "
        "and students.\n\n"
        f"{settings.disclaimer_text}"
    ),
    version=settings.api_version,
    terms_of_service=TERMS_URL,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url="/api/redoc",
)

# The last one added runs first, so every answer passes through ResponseHeadersMiddleware.
app.add_middleware(APIStatusMiddleware)
app.add_middleware(ClientIPMiddleware)
app.add_middleware(ResponseHeadersMiddleware)

app.mount(
    "/static",
    StaticFiles(directory=Path(__file__).parent / "web" / "static"),
    name="static",
)

app.include_router(api_router)
app.include_router(web_router)
