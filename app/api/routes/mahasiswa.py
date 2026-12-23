from typing import Annotated

from fastapi import APIRouter, Path

from app.api.common import respond_person


router = APIRouter(tags=["mahasiswa"])

MahasiswaIdParam = Annotated[
    str,
    Path(
        title="Student ID",
        description="Unique identifier of the student (Mahasiswa).",
        min_length=1,
    ),
]


@router.get(
    "/mhs/detail/{id_mhs}/",
    summary="Get student detail",
    description="Return profile and academic status details for a student.",
)
def mhs_detail(id_mhs: MahasiswaIdParam):
    return respond_person("mhs.detail", id_mhs)
