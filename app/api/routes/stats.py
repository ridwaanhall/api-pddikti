from fastapi import APIRouter

from app.api.common import respond


router = APIRouter(tags=["statistics"])


@router.get(
    "/stats/mhs-count-active/",
    summary="Get active student count",
    description="Return aggregate count of active students.",
)
def mhs_count_active():
    return respond("stats.active-students")


@router.get(
    "/stats/dosen-count-active/",
    summary="Get active lecturer count",
    description="Return aggregate count of active lecturers.",
)
def dosen_count_active():
    return respond("stats.active-lecturers")


@router.get(
    "/stats/pt-count/",
    summary="Get total university count",
    description="Return aggregate count of universities.",
)
def pt_count():
    return respond("stats.universities")


@router.get(
    "/stats/prodi-count/",
    summary="Get total study program count",
    description="Return aggregate count of study programs.",
)
def prodi_count():
    return respond("stats.programs")


@router.get(
    "/stats/prodi-count-bidang-ilmu-terbanyak/",
    summary="Get most common study program field",
    description="Return dominant scientific fields among study programs.",
)
def prodi_bidang_ilmu_terbanyak_count():
    return respond("stats.fields")
