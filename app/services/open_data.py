"""Readers for the data that its publisher serves to any client.

Two open sources cover part of the API: the statistics portal (institutions, study programs
and national totals) and the public study-field pages of the main site. Neither asks for
credentials or a human check, and neither holds data about individual people. This client
therefore names itself plainly and sends no cookies and no caller IP.

Records are identified by their official codes: an institution by its national code, and a
study program by `<institution code>-<program code>`.
"""

import json
import math
import re
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from html import unescape
from typing import Any

from curl_cffi import CurlOpt
from curl_cffi.requests import Session
from curl_cffi.requests.exceptions import RequestException


FIELD_CACHE_SECONDS = 3600
FIELD_PAGE_WORKERS = 6
SEARCH_WORKERS = 5
# The portal silently drops a connection after about a minute without traffic. Reusing one
# would hang until the timeout, so none is reused after this many seconds.
MAX_IDLE_SECONDS = 30
HEADERS = {
    "accept": "application/json, text/html",
    "user-agent": "open-data-reader/1.0",
    # The portal answers JSON instead of a page when this is present.
    "x-requested-with": "XMLHttpRequest",
}

_SELECTED_YEAR = re.compile(r'id="filterTahun".*?<option value="(\d{4})"\s+selected', re.DOTALL)
_FIELD_PAGES = re.compile(r'pageSize\\":(\d+),\\"total\\":(\d+)')
_FIELD_CARD = re.compile(
    # The lookahead keeps a match inside one card, so a name never gets another's figures.
    r'<p title="([^"]*)"(?:(?!<p title=).)*?'
    r"Total Lulusan Mahasiswa: (?:<!-- -->)?\s*([\d.]+|-)<(?:(?!<p title=).)*?"
    r"Persentase Lulusan: (?:<!-- -->)?\s*([\d.,]+|-)<",
    re.DOTALL,
)

_TABLE_BODY = re.compile(r"<tbody[^>]*>(.*?)</tbody>", re.DOTALL)
_ROW = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL)
_CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL)
_TAG = re.compile(r"<[^>]+>")
_NO_RESULTS = "Tidak ada hasil pencarian"


class UnreadableSource(Exception):
    """The source answered with something other than the expected data."""


class SourceStatus(Exception):
    """The source answered with an HTTP error."""

    def __init__(self, status_code: int) -> None:
        super().__init__(status_code)
        self.status_code = status_code


class RecordNotFound(Exception):
    """No record has the requested code."""


SOURCE_FAILURES = (RequestException, SourceStatus, UnreadableSource)


def _embedded(page: str, name: str) -> Any:
    """The JSON value of `const <name> = ...` in a page's script."""
    start = re.search(rf"\bconst {name}\s*=\s*", page)
    if not start:
        raise UnreadableSource(name)
    try:
        return json.JSONDecoder().raw_decode(page, start.end())[0]
    except ValueError:
        raise UnreadableSource(name) from None


def _number(text: str) -> float | None:
    """`1.009.969` and `47,50` as numbers; `-` as no value."""
    if text == "-":
        return None
    return float(text.replace(".", "").replace(",", "."))


def _founding_date(value: str | None) -> str | None:
    """An ISO date from a spreadsheet day number or an ISO date. Year 1 means unknown."""
    value = (value or "").strip()
    try:
        if value.isdigit():
            return (date(1899, 12, 30) + timedelta(days=int(value))).isoformat()
        parsed = date.fromisoformat(value[:10])
    except (ValueError, OverflowError):
        return None
    return parsed.isoformat() if parsed.year > 1 else None


def _text(row: dict[str, Any], key: str) -> str | None:
    return str(row.get(key) or "").strip() or None


def _same(shown: dict[str, Any], records: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The portal's record of a site result: the same id, or else the same names."""

    def key(record: dict[str, Any]) -> list[str]:
        fields = ["id"] if "id" in shown else ["nama", "jenjang", "pt"]
        return [" ".join(str(record[field]).casefold().split()) for field in fields]

    return next((record for record in records if key(record) == key(shown)), None)


def _institution(row: dict[str, Any]) -> dict[str, Any]:
    code = _text(row, "npsn")
    return {
        "id": code,
        "kode": code,
        "nama_singkat": None,
        "nama": _text(row, "nama_pt"),
        "bentuk_pendidikan": _text(row, "bentuk_pendidikan"),
        "kelompok": _text(row, "kelompok"),
        "pembina": _text(row, "lembaga"),
        "kab_kota": _text(row, "kabupaten_pt"),
        "provinsi": _text(row, "provinsi_pt"),
    }


def _program(row: dict[str, Any]) -> dict[str, Any]:
    institution, code = _text(row, "npsn"), _text(row, "kode_prodi")
    return {
        "id": f"{institution}-{code}" if institution and code else None,
        "kode": code,
        "nama": _text(row, "nm_prodi"),
        "jenjang": _text(row, "nm_jenj_didik"),
        "bidang_ilmu": _text(row, "nm_kel_bidang"),
        "id_pt": institution,
        "pt": _text(row, "nama_pt"),
    }


class OpenData:
    """Answers the routes in `readers` from the open sources."""

    def __init__(self, get: Callable[..., Any], portal: str, site: str) -> None:
        """`get(base_url, route, *values)` returns the response of a named route."""
        self._get = get
        self._portal = portal
        self._site = site
        self._fields: dict[str, tuple[float, list[dict[str, Any]]]] = {}
        self._fields_lock = threading.Lock()
        self.readers: dict[str, Callable[..., dict[str, Any]]] = {
            "search.all": self.search_all,
            "search.pt": self.search_institutions,
            "search.prodi": self.search_programs,
            "pt.detail": self.institution,
            "pt.programs": self.institution_programs,
            "prodi.detail": self.program,
            "stats.active-students": self.students,
            "stats.active-lecturers": self.lecturers,
            "stats.universities": self.institutions_total,
            "stats.programs": self.programs_total,
            "stats.fields": self.programs_by_field,
            "field.programs": self.field_programs,
        }

    def _page(self, base_url: str, route: str, *values: str) -> str:
        return self._get(base_url, route, *values).text

    def _rows(self, route: str, *values: str) -> tuple[list[dict[str, Any]], int]:
        """The rows of a portal table, and how many match in total."""
        try:
            table = self._get(self._portal, route, *values).json()
            return table["data"], table["recordsFiltered"]
        except (ValueError, KeyError, TypeError):
            raise UnreadableSource(route) from None

    # ------------------------------------------------------------------- records

    def _site_rows(self, route: str, keyword: str) -> list[list[str]]:
        """The cells of the site's own search results: its ten best matches."""
        page = self._page(self._site, route, keyword)
        table = _TABLE_BODY.search(page)
        if table:
            return [
                [unescape(_TAG.sub("", cell)).strip() for cell in _CELL.findall(row)]
                for row in _ROW.findall(table[1])
            ]
        if _NO_RESULTS in page:
            return []
        raise UnreadableSource(route)

    def _search(
        self,
        kind: str,
        keyword: str,
        record: Callable[[dict[str, Any]], dict[str, Any]],
        match: Callable[[list[str]], tuple[dict[str, Any], str, str]],
    ) -> dict[str, Any]:
        """The site's best matches, then the other records of the portal.

        The site ranks results and knows abbreviations, but shows ten without a stable id.
        The portal has the ids and every match on the name. One of them is enough to answer;
        `partial` then says that the other failed. `match` turns the cells of a site result
        into `(what the site says, portal route, portal keyword)`.
        """
        with ThreadPoolExecutor(SEARCH_WORKERS) as pool:
            portal = pool.submit(self._rows, f"search.{kind}", keyword)
            site = pool.submit(self._site_rows, f"search.{kind}-ranked", keyword)
            failures = [task.exception() for task in (portal, site)]
            for failure in failures:
                if failure and not isinstance(failure, SOURCE_FAILURES):
                    raise failure
            if all(failures):
                raise failures[0]

            rows, total = ([], 0) if failures[0] else portal.result()
            listed = [record(row) for row in rows]

            def find(cells: list[str]) -> dict[str, Any]:
                shown, route, query = match(cells)
                found = _same(shown, listed)
                if not found and not failures[0]:
                    try:
                        found = _same(shown, [record(row) for row in self._rows(route, query)[0]])
                    except SOURCE_FAILURES:
                        found = None
                blank = dict.fromkeys(record({}))
                return blank | shown | {
                    key: value for key, value in (found or {}).items() if value is not None
                }

            best = [] if failures[1] else list(pool.map(find, site.result()))

        ids = {item["id"] for item in best}
        data = best + [item for item in listed if item["id"] not in ids]
        answer = {"data": data, "total": max(total, len(data))}
        return answer | {"partial": True} if any(failures) else answer

    def search_institutions(self, keyword: str) -> dict[str, Any]:
        def match(cells: list[str]) -> tuple[dict[str, Any], str, str]:
            code, short_name, name = cells[:3]
            shown = {"id": code, "kode": code, "nama_singkat": short_name or None, "nama": name}
            return shown, "pt.detail", code

        return self._search("pt", keyword, _institution, match)

    def search_programs(self, keyword: str) -> dict[str, Any]:
        def match(cells: list[str]) -> tuple[dict[str, Any], str, str]:
            name, level, institution = cells[:3]
            shown = {"nama": name, "jenjang": level, "pt": institution}
            return shown, "search.prodi", f"{name} {institution}"

        return self._search("prodi", keyword, _program, match)

    def search_all(self, keyword: str) -> dict[str, Any]:
        """People are only searchable behind the source's human check, and the answer says so."""
        with ThreadPoolExecutor(2) as pool:
            institutions = pool.submit(self.search_institutions, keyword)
            programs = pool.submit(self.search_programs, keyword)
        answer = {
            "data": {
                "pt": institutions.result()["data"],
                "prodi": programs.result()["data"],
                "dosen": [],
                "mahasiswa": [],
            },
            "not_searched": ["dosen", "mahasiswa"],
        }
        partial = any("partial" in task.result() for task in (institutions, programs))
        return answer | {"partial": True} if partial else answer

    def institution(self, code: str) -> dict[str, Any]:
        rows, _ = self._rows("pt.detail", code)
        row = next((row for row in rows if _text(row, "npsn") == code), None)
        if row is None:
            raise RecordNotFound
        return {
            "data": _institution(row)
            | {
                "kecamatan": _text(row, "kecamatan_pt"),
                "alamat": _text(row, "jln"),
                "website": _text(row, "website"),
                "email": _text(row, "email"),
                "no_tel": _text(row, "no_tel"),
                "tgl_berdiri": _founding_date(row.get("tgl_berdiri_pt")),
                "tahun_data": _text(row, "tahun"),
            }
        }

    def _programs_of(self, code: str, year: str = "") -> list[dict[str, Any]]:
        rows, _ = self._rows("pt.programs", code, year)
        return [row for row in rows if _text(row, "npsn") == code]

    def institution_programs(self, code: str, semester: str) -> dict[str, Any]:
        """The source publishes programs per year, so a semester `20251` reads year 2025."""
        year = semester[:4]
        return {
            "data": [_program(row) for row in self._programs_of(code, year)],
            "tahun_data": year,
        }

    def program(self, program_id: str) -> dict[str, Any]:
        institution, _, code = program_id.partition("-")
        rows = self._programs_of(institution) if code else []
        row = next((row for row in rows if _text(row, "kode_prodi") == code), None)
        if row is None:
            raise RecordNotFound
        return {
            "data": _program(row)
            | {
                "kelompok_stem": _text(row, "a_stem"),
                "kab_kota": _text(row, "kabupaten_pt"),
                "provinsi": _text(row, "provinsi_pt"),
                "tahun_data": _text(row, "tahun"),
            }
        }

    # -------------------------------------------------------------------- totals

    def _dashboard(self, route: str) -> tuple[str, str]:
        """A dashboard page and the year its figures are for."""
        page = self._page(self._portal, route)
        year = _SELECTED_YEAR.search(page)
        if not year:
            raise UnreadableSource(route)
        return page, year[1]

    @staticmethod
    def _total(amount: int, year: str, description: str) -> dict[str, Any]:
        return {"data": {"jumlah": amount, "tahun": year, "keterangan": description}}

    def students(self) -> dict[str, Any]:
        page, year = self._dashboard("stats.active-students")
        try:
            amount = sum(_embedded(page, "genderStats")["Mahasiswa Terdaftar"].values())
        except (KeyError, TypeError, AttributeError):
            raise UnreadableSource("stats.active-students") from None
        return self._total(amount, year, "Mahasiswa terdaftar")

    def lecturers(self) -> dict[str, Any]:
        page, year = self._dashboard("stats.active-lecturers")
        return self._total(_embedded(page, "totalDosen"), year, "Dosen terdaftar")

    def _groups(self, route: str, name: str) -> tuple[list[dict[str, Any]], str]:
        page, year = self._dashboard(route)
        return _embedded(page, name), year

    def institutions_total(self) -> dict[str, Any]:
        groups, year = self._groups("stats.universities", "ptKelompokRaw")
        return self._total(
            sum(group["total"] for group in groups), year, "Perguruan tinggi aktif"
        )

    def programs_total(self) -> dict[str, Any]:
        groups, year = self._groups("stats.programs", "prodiBidangRaw")
        return self._total(
            sum(group["total"] for group in groups), year, "Program studi terdaftar"
        )

    def programs_by_field(self) -> dict[str, Any]:
        groups, year = self._groups("stats.fields", "prodiBidangRaw")
        return {
            "data": [
                {"bidang_ilmu": group["label"], "jumlah_prodi": group["total"]}
                for group in sorted(groups, key=lambda group: -group["total"])
            ],
            "tahun_data": year,
        }

    # -------------------------------------------------------------- study fields

    def field_programs(self, field: str) -> dict[str, Any]:
        """Every program name in a field, with its graduates.

        The source shows 16 per page, up to 53 pages, so a field is kept in memory for an hour.
        """
        with self._fields_lock:
            expires_at, programs = self._fields.get(field, (0.0, []))
        if time.monotonic() >= expires_at:
            programs = self._read_field(field)
            with self._fields_lock:
                self._fields[field] = (time.monotonic() + FIELD_CACHE_SECONDS, programs)
        return {"data": [dict(program) for program in programs], "total": len(programs)}

    def _read_field(self, field: str) -> list[dict[str, Any]]:
        first = self._page(self._site, "field.programs", field, "1")
        paging = _FIELD_PAGES.search(first)
        if not paging:
            raise UnreadableSource("field.programs")
        page_size, total = map(int, paging.groups())

        def read(number: int) -> str:
            return self._page(self._site, "field.programs", field, str(number))

        with ThreadPoolExecutor(FIELD_PAGE_WORKERS) as pool:
            pages = [first, *pool.map(read, range(2, math.ceil(total / page_size) + 1))]

        programs = [
            {
                "nama": unescape(name).strip(),
                "jumlah_lulusan": None if graduates == "-" else int(_number(graduates)),
                "persentase_lulusan": _number(percentage),
            }
            for page in pages
            for name, graduates, percentage in _FIELD_CARD.findall(page)
        ]
        if len(programs) != total:
            raise UnreadableSource("field.programs")
        return programs


def new_session() -> Session:
    return Session(headers=HEADERS, curl_options={CurlOpt.MAXAGE_CONN: MAX_IDLE_SECONDS})
