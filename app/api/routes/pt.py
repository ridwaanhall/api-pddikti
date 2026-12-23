from typing import Annotated

from fastapi import APIRouter, Path

from app.api.common import respond


router = APIRouter(tags=["pt"])

PTIdParam = Annotated[
    str,
    Path(
        title="University ID",
        description="National code of the university (Perguruan Tinggi), the `id` in search results.",
        min_length=1,
    ),
]
SemesterParam = Annotated[
    str,
    Path(
        title="Semester ID",
        description="Semester code, such as `20251`. Programs are published per year, so its first four digits decide the answer.",
        min_length=1,
    ),
]


@router.get(
    "/pt/detail/{id_pt}/",
    summary="Get university detail",
    description="Return detailed profile information for a university by ID.",
)
def pt_detail(id_pt: PTIdParam):
    return respond("pt.detail", id_pt)


@router.get(
    "/pt/prodi/{id_pt}/{id_thsmt}",
    summary="Get university study programs by semester",
    description="List study programs in a university for the specified semester.",
)
def pt_prodi(id_pt: PTIdParam, id_thsmt: SemesterParam):
    return respond("pt.programs", id_pt, id_thsmt)


@router.get(
    "/pt/rasio/{id_pt}/",
    summary="Get lecturer-student ratio by university",
    description="Return lecturer-to-student ratio statistics for a university.",
)
def pt_rasio_dosen_mahasiswa(id_pt: PTIdParam):
    return respond("pt.ratio", id_pt)


@router.get(
    "/pt/mahasiswa/{id_pt}/",
    summary="Get university student metrics",
    description="Return student-related metrics for the selected university.",
)
def pt_mean_lulus_maba(id_pt: PTIdParam):
    return respond("pt.students", id_pt)


@router.get(
    "/pt/waktu-studi/{id_pt}/",
    summary="Get average study duration by university",
    description="Return average study duration metrics for the selected university.",
)
def pt_mean_masa_studi(id_pt: PTIdParam):
    return respond("pt.study-duration", id_pt)


@router.get(
    "/pt/riwayat/{id_pt}/",
    summary="Get university name history",
    description="Return historical naming records for the selected university.",
)
def pt_riwayat(id_pt: PTIdParam):
    return respond("pt.names", id_pt)


@router.get(
    "/pt/biaya-kuliah/{id_pt}/",
    summary="Get tuition range by university",
    description="Return tuition fee range information for the selected university.",
)
def pt_biaya_kuliah(id_pt: PTIdParam):
    return respond("pt.tuition", id_pt)


@router.get(
    "/pt/fasilitas/{id_pt}/",
    summary="Get university facilities metadata",
    description="Return facilities and infrastructure metadata for the selected university.",
)
def pt_fasilitas(id_pt: PTIdParam):
    return respond("pt.facilities", id_pt)


@router.get(
    "/pt/logo/{id_pt}/",
    summary="Get university logo",
    description="Return the logo image of the selected university.",
)
def pt_logo(id_pt: PTIdParam):
    return respond("pt.logo", id_pt)
