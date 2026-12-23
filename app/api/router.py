from typing import NamedTuple

from fastapi import APIRouter

from app.api.routes import (
    dosen,
    mahasiswa,
    overview,
    prodi,
    prodi_bidang_ilmu,
    pt,
    search,
    stats,
)


class RouteGroup(NamedTuple):
    """How the web playground presents the endpoints that carry one OpenAPI tag."""

    tag: str
    key: str  # used in /web/routes/{key}
    label: str
    description: str


ROUTE_GROUPS = [
    RouteGroup("search", "search", "Search", "Keyword search across all entity domains."),
    RouteGroup(
        "pt",
        "pt",
        "Universities (PT)",
        "Endpoints for university detail, metrics, and assets.",
    ),
    RouteGroup(
        "prodi",
        "prodi",
        "Study Programs (Prodi)",
        "Endpoints for study program detail and academic metrics.",
    ),
    RouteGroup(
        "dosen",
        "dosen",
        "Lecturers (Dosen)",
        "Endpoints for lecturer profile, history, and portfolios.",
    ),
    RouteGroup(
        "mahasiswa",
        "mhs",
        "Students (Mahasiswa)",
        "Endpoints for student profile and status detail.",
    ),
    RouteGroup(
        "statistics",
        "stats",
        "Statistics",
        "Aggregate counts across universities, programs, lecturers, and students.",
    ),
    RouteGroup(
        "prodi-bidang-ilmu",
        "prodi-bidang-ilmu",
        "Study Programs by Field",
        "Grouped study program endpoints by major discipline.",
    ),
]

router = APIRouter(prefix="/api")

for module in (overview, search, pt, prodi, dosen, mahasiswa, stats, prodi_bidang_ilmu):
    router.include_router(module.router)
