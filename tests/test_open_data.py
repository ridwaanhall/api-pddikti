"""The routes read from the open sources, against a stand-in with invented records."""

import pytest
from conftest import OpenAnswer
from curl_cffi import CurlOpt
from curl_cffi.requests.exceptions import ConnectionError, Timeout

from app.api.common import api_client
from app.services.open_data import HEADERS, _founding_date, new_session


fetch = api_client.fetch


def test_institution_search_lists_the_sites_best_matches_first(open_source) -> None:
    answer = fetch("search.pt", "uc & lain")
    assert answer["status"] == "success"
    assert answer["data"][0] == {
        "id": "000001",
        "kode": "000001",
        "nama_singkat": "UC",
        "nama": "Universitas Contoh",
        "bentuk_pendidikan": "Universitas",
        "kelompok": "PTS",
        "pembina": "LLDIKTI X",
        "kab_kota": "Kota Contoh",
        "provinsi": "Prov. Contoh",
    }
    # Closed, so the portal does not know it: shown as the site shows it.
    closed = answer["data"][1]
    assert (closed["id"], closed["nama"], closed["nama_singkat"]) == ("000009", "AKADEMI & TUTUP", None)
    assert closed["provinsi"] is None
    # Then the portal's other matches, without repeating any.
    assert [item["id"] for item in answer["data"]] == ["000001", "000009", "1000001"]
    assert "partial" not in answer
    # The keyword cannot add parameters of its own.
    assert "https://open.example.test/search/pt/uc%20%26%20lain" in [url for url, _ in open_source.calls]


def test_program_search_finds_the_id_of_the_sites_matches(open_source) -> None:
    data = fetch("search.prodi", "contoh")["data"]
    assert [(item["id"], item["nama"]) for item in data] == [
        ("000001-11111", "Ilmu Contoh"),
        (None, "ILMU TUTUP"),
        ("1000001-11111", "Prodi Lain"),
    ]


@pytest.mark.parametrize(
    ("failing", "ids"), [("/search/pt/", ["000001", "000009"]), ("/search/pt-ranked/", ["000001", "1000001"])]
)
@pytest.mark.parametrize("failure", [Timeout("x"), OpenAnswer(status_code=500), OpenAnswer(text="Verifikasi keamanan")])
def test_one_working_source_is_enough_and_the_answer_says_so(open_source, failing, ids, failure) -> None:
    open_source.outcomes = {failing: failure}
    answer = fetch("search.pt", "x")
    assert [item["id"] for item in answer["data"]] == ids
    assert answer["partial"] is True
    assert fetch("search.all", "x")["partial"] is True


def test_a_search_without_matches_is_an_empty_success(open_source) -> None:
    open_source.outcomes = {
        "/search/pt/": OpenAnswer(payload={"data": [], "recordsFiltered": 0}),
        "/search/pt-ranked/": OpenAnswer(text="<p>Tidak ada hasil pencarian</p>"),
    }
    answer = fetch("search.pt", "x")
    assert (answer["data"], answer["total"]) == ([], 0)
    assert "partial" not in answer


def test_search_all_says_that_people_were_not_searched(open_source) -> None:
    answer = fetch("search.all", "contoh")
    assert [len(answer["data"][kind]) for kind in ("pt", "prodi", "dosen", "mahasiswa")] == [3, 3, 0, 0]
    assert answer["not_searched"] == ["dosen", "mahasiswa"]


def test_idle_connections_are_not_reused() -> None:
    """The portal drops them silently, and a request on one hangs until the timeout."""
    assert new_session().curl_options[CurlOpt.MAXAGE_CONN] <= 30


def test_ids_from_search_open_the_detail_pages(open_source) -> None:
    institution = fetch("pt.detail", fetch("search.pt", "x")["data"][0]["id"])["data"]
    assert institution["nama"] == "Universitas Contoh"
    assert institution["alamat"] == "Jalan Contoh 1"
    assert institution["tgl_berdiri"] == "2000-01-01"
    assert institution["email"] is institution["no_tel"] is None

    program = fetch("prodi.detail", fetch("search.prodi", "x")["data"][0]["id"])["data"]
    assert (program["id"], program["nama"], program["tahun_data"]) == ("000001-11111", "Ilmu Contoh", "2025")


@pytest.mark.parametrize(
    ("route", "record_id"),
    [("pt.detail", "00001"), ("prodi.detail", "000001-2"), ("prodi.detail", "000001"), ("prodi.detail", "x")],
)
def test_an_unknown_id_is_not_found(open_source, route, record_id) -> None:
    assert fetch(route, record_id)["code"] == 404


def test_programs_of_an_institution_are_read_for_the_year_of_the_semester(open_source) -> None:
    answer = fetch("pt.programs", "000001", "20251")
    assert [program["nama"] for program in answer["data"]] == ["Ilmu Contoh"]
    assert answer["tahun_data"] == "2025"
    assert open_source.calls[0][0].endswith("?year=2025")


@pytest.mark.parametrize(
    ("route", "amount"),
    [
        ("stats.active-students", 50),
        ("stats.active-lecturers", 7),
        ("stats.universities", 4),
        ("stats.programs", 11),
    ],
)
def test_totals_carry_the_year_they_are_for(open_source, route, amount) -> None:
    data = fetch(route)["data"]
    assert (data["jumlah"], data["tahun"]) == (amount, "2025")


def test_fields_are_listed_from_the_largest(open_source) -> None:
    assert fetch("stats.fields")["data"] == [
        {"bidang_ilmu": "Teknik", "jumlah_prodi": 9},
        {"bidang_ilmu": "Seni", "jumlah_prodi": 2},
    ]


def test_a_field_is_read_across_its_pages_once(open_source) -> None:
    expected = [
        {"nama": "Teknik & Seni", "jumlah_lulusan": 1009969, "persentase_lulusan": 47.5},
        {"nama": "Kimia", "jumlah_lulusan": 93, "persentase_lulusan": 7.53},
        {"nama": "Baru", "jumlah_lulusan": None, "persentase_lulusan": None},
    ]
    for _ in range(2):
        assert fetch("field.programs", "Teknik")["data"] == expected
    assert [url for url, _ in open_source.calls] == [
        "https://upstream.example.test/field/Teknik?page=1",
        "https://upstream.example.test/field/Teknik?page=2",
    ]


def test_a_field_with_an_unreadable_card_is_an_error_not_a_shorter_list(open_source) -> None:
    open_source.field = [("Rusak", "?", "1,00"), ("Kimia", "93", "7,53")]
    assert fetch("field.programs", "Teknik")["code"] == 502


@pytest.mark.parametrize(
    ("outcome", "code"),
    [
        (Timeout("secret host"), 408),
        (ConnectionError("secret host"), 503),
        (OpenAnswer(status_code=500), 500),
        (OpenAnswer(text="<html>secret host</html>"), 502),
        (OpenAnswer(text="secret host", payload={"message": "secret host"}), 502),
    ],
)
@pytest.mark.parametrize("route", [("search.pt", "x"), ("stats.universities",), ("field.programs", "Seni")])
def test_failures_become_fixed_errors(open_source, route, outcome, code) -> None:
    open_source.outcome = outcome
    answer = fetch(*route)
    assert answer["code"] == code
    assert "secret host" not in str(answer)


def test_without_a_host_the_route_is_not_configured(open_source, monkeypatch) -> None:
    monkeypatch.setattr(api_client.open_data, "_portal", "")
    assert fetch("stats.programs")["error"] == "No upstream configured"
    assert open_source.calls == []


def test_the_open_sources_get_no_cookie_caller_ip_or_browser_disguise(open_source) -> None:
    fetch("search.pt", "x")
    assert open_source.calls[0][1].keys() == {"timeout"}
    assert set(HEADERS) == {"accept", "user-agent", "x-requested-with"}
    assert "Mozilla" not in HEADERS["user-agent"]


@pytest.mark.parametrize(
    ("value", "expected"),
    [("36526", "2000-01-01"), ("1999-02-03", "1999-02-03"), ("0001-01-01", None), ("", None), (None, None), ("99999999999", None), ("abc", None)],
)
def test_founding_dates(value, expected) -> None:
    assert _founding_date(value) == expected
