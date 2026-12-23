from typing import Annotated

from fastapi import APIRouter, Path

from app.api.common import respond


router = APIRouter(tags=["search"])

KeywordParam = Annotated[
    str,
    Path(
        title="Search keyword",
        description="Keyword text used to search higher-education entities.",
        min_length=1,
    ),
]


@router.get(
    "/search/all/{keyword}/",
    summary="Search all entities",
    description=(
        "Search universities and study programs in one request. Lecturers and students "
        "cannot be searched at the moment; `not_searched` names them."
    ),
)
def search_all(keyword: KeywordParam):
    return respond("search.all", keyword)


@router.get(
    "/search/pt/{keyword}/",
    summary="Search universities",
    description="Search only universities (PT) matching the given keyword.",
)
def search_pt(keyword: KeywordParam):
    return respond("search.pt", keyword)


@router.get(
    "/search/prodi/{keyword}/",
    summary="Search study programs",
    description="Search study program records (Prodi) by keyword.",
)
def search_prodi(keyword: KeywordParam):
    return respond("search.prodi", keyword)


@router.get(
    "/search/dosen/{keyword}/",
    summary="Search lecturers",
    description="Search lecturer records (Dosen) by keyword.",
)
def search_dosen(keyword: KeywordParam):
    return respond("search.dosen", keyword)


@router.get(
    "/search/mhs/{keyword}/",
    summary="Search students",
    description="Search student records (Mahasiswa) by keyword.",
)
def search_mahasiswa(keyword: KeywordParam):
    return respond("search.mhs", keyword)
