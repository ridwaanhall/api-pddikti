from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.router import router as api_router
from app.core.config import get_settings
from app.core.middleware import (
    APIStatusMiddleware,
    RequestIdentityMiddleware,
    SEOHeadersMiddleware,
)
from app.web.router import router as web_router


settings = get_settings()


# The hosted terms, linked from the OpenAPI document and from every /api answer, so a caller is told of them.
TERMS_URL = "https://github.com/ridwaanhall/api-pddikti/blob/main/HOSTED_API_TERMS.md"

app = FastAPI(
    debug=settings.debug,
    title=settings.brand_name,
    description=(
        f"{settings.brand_tagline} Covers universities, study programs, lecturers, "
        "and students.\n\n"
        f"{settings.disclaimer}"
    ),
    version=settings.api_version,
    terms_of_service=TERMS_URL,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url="/api/redoc",
)

app.add_middleware(SEOHeadersMiddleware)
app.add_middleware(APIStatusMiddleware)
app.add_middleware(RequestIdentityMiddleware)

app.mount(
    "/static",
    StaticFiles(directory=str(Path(__file__).parent / "web" / "static")),
    name="static",
)

app.include_router(api_router)
app.include_router(web_router)
