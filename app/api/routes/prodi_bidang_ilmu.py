from collections.abc import Callable
from typing import Any

from fastapi import APIRouter

from app.api.common import respond


router = APIRouter(tags=["prodi-bidang-ilmu"])

# (field name used by the data source, English name, disciplines it covers)
FIELDS = [
    ("Agama", "religion", "religion-related"),
    ("Ekonomi", "economics", "economics-related"),
    ("Humaniora", "humanities", "humanities-related"),
    ("Kesehatan", "health", "health-related"),
    ("MIPA", "science", "science and mathematics"),
    ("Pendidikan", "education", "education-related"),
    ("Pertanian", "agriculture", "agriculture-related"),
    ("Seni", "arts", "arts-related"),
    ("Sosial", "social", "social sciences"),
    ("Teknik", "engineering", "engineering-related"),
]


def _field_endpoint(field: str) -> Callable[[], Any]:
    def endpoint():
        return respond("field.programs", field)

    return endpoint


for field, english_name, disciplines in FIELDS:
    router.add_api_route(
        f"/prodi-bidang-ilmu/{field.lower()}/",
        _field_endpoint(field),
        name=f"prodi_bidang_ilmu_{field.lower()}",
        summary=f"Get study programs in {english_name} field",
        description=f"Return study programs classified under {disciplines} disciplines.",
    )
