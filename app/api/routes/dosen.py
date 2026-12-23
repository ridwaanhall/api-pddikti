from typing import Annotated

from fastapi import APIRouter, Path

from app.api.common import respond_person


router = APIRouter(tags=["dosen"])

DosenIdParam = Annotated[
    str,
    Path(
        title="Lecturer ID",
        description="Unique identifier of the lecturer (Dosen).",
        min_length=1,
    ),
]


@router.get(
    "/dosen/profile/{id_dosen}/",
    summary="Get lecturer profile",
    description="Return profile and identity information for a lecturer.",
)
def dosen_profile(id_dosen: DosenIdParam):
    return respond_person("dosen.profile", id_dosen)


@router.get(
    "/dosen/study-history/{id_dosen}/",
    summary="Get lecturer education history",
    description="Return formal education history records for a lecturer.",
)
def dosen_riwayat_pendidikan(id_dosen: DosenIdParam):
    return respond_person("dosen.education", id_dosen)


@router.get(
    "/dosen/teaching-history/{id_dosen}/",
    summary="Get lecturer teaching history",
    description="Return historical teaching assignments for a lecturer.",
)
def dosen_riwayat_mengajar(id_dosen: DosenIdParam):
    return respond_person("dosen.teaching", id_dosen)


@router.get(
    "/dosen/penelitian/{id_dosen}/",
    summary="Get lecturer research portfolio",
    description="Return research portfolio entries for a lecturer.",
)
def dosen_portofolio_penelitian(id_dosen: DosenIdParam):
    return respond_person("dosen.research", id_dosen)


@router.get(
    "/dosen/pengabdian/{id_dosen}/",
    summary="Get lecturer service portfolio",
    description="Return community service portfolio entries for a lecturer.",
)
def dosen_portofolio_pengabdian(id_dosen: DosenIdParam):
    return respond_person("dosen.service", id_dosen)


@router.get(
    "/dosen/karya/{id_dosen}/",
    summary="Get lecturer works portfolio",
    description="Return published works and output portfolio entries for a lecturer.",
)
def dosen_portofolio_karya(id_dosen: DosenIdParam):
    return respond_person("dosen.works", id_dosen)


@router.get(
    "/dosen/paten/{id_dosen}/",
    summary="Get lecturer patents portfolio",
    description="Return patent portfolio entries for a lecturer.",
)
def dosen_portofolio_paten(id_dosen: DosenIdParam):
    return respond_person("dosen.patents", id_dosen)
