"""Predictable, offline configuration for every test.

`.env` is not read, and the upstream routes are placeholders: the real ones are encrypted
and must not appear here either (see `app/services/upstream_routes.py`).
"""

import os

import pytest


os.environ.update(
    {
        "PUBLIC_BASE_URL": "https://api.example.test",
        "API_AVAILABILITY": "true",
        "UPSTREAM_ORIGIN": "https://upstream.example.test",
        "UPSTREAM_BASE_URL": "https://upstream.example.test/base",
        "OPEN_DATA_BASE_URL": "https://open.example.test",
        "UPSTREAM_DECRYPT_URL": "https://upstream.example.test/exchange",
        "IP_LOOKUP_URL": "https://ip.example.test/",
        "ALTERNATIVE_BASE_URL": "https://alt.example.test",
        "SUPPORT_EMAIL": "support@example.test",
    }
)

from app.core.config import Settings  # noqa: E402


Settings.model_config["env_file"] = None

from app.api.common import api_client  # noqa: E402


ROUTES = {
    # Every route name the app uses, by the number of values it takes.
    **{
        f"stats.{name}": f"stats/{name}"
        for name in ("active-students", "active-lecturers", "universities", "programs", "fields")
    },
    **{
        name: name.replace(".", "/") + "/{0}"
        for name in (
            "search.pt search.pt-ranked search.prodi search.prodi-ranked search.dosen search.mhs "
            "pt.detail pt.ratio pt.students pt.study-duration pt.names pt.tuition "
            "pt.facilities pt.logo "
            "prodi.description prodi.headcount prodi.names prodi.tuition "
            "dosen.profile dosen.education dosen.teaching dosen.research dosen.service "
            "dosen.works dosen.patents mhs.detail"
        ).split()
    },
    "pt.programs": "pt/programs/{0}?year={1}",
    "field.programs": "field/{0}?page={1}",
    "prodi.homebase-lecturers": "prodi/homebase-lecturers/{0}?semester={1}",
    "prodi.ratio-lecturers": "prodi/ratio-lecturers/{0}?semester={1}",
}


@pytest.fixture(autouse=True)
def placeholder_routes(monkeypatch):
    monkeypatch.setattr(api_client, "routes", ROUTES)


@pytest.fixture
def fetch(monkeypatch):
    """Replace the upstream call. Records `(route, *values)` and answers `fetch.answer`."""

    def fake_fetch(*args):
        fake_fetch.calls.append(args)
        return fake_fetch.answer

    fake_fetch.calls = []
    fake_fetch.answer = {"status": "success", "data": [{"id": "abc==", "nama": "UGM"}]}
    monkeypatch.setattr(api_client, "fetch", fake_fetch)
    return fake_fetch


class OpenSource:
    """Stands in for the open sources, with invented records."""

    institutions = [
        {
            "tahun": "2025", "npsn": "000001  ", "nama_pt": "Universitas Contoh",
            "bentuk_pendidikan": "Universitas", "kelompok": "PTS", "lembaga": "LLDIKTI X",
            "kabupaten_pt": "Kota Contoh", "provinsi_pt": "Prov. Contoh", "kecamatan_pt": "",
            "jln": "Jalan Contoh 1 ", "website": "contoh.test", "email": None, "no_tel": "",
            "tgl_berdiri_pt": "36526",
        },
        # A code that merely contains the one asked for.
        {"tahun": "2025", "npsn": "1000001", "nama_pt": "Institut Lain", "tgl_berdiri_pt": "0001-01-01"},
    ]  # fmt: skip
    programs = [
        {
            "tahun": "2025", "npsn": "000001  ", "nama_pt": "Universitas Contoh",
            "kode_prodi": "11111", "nm_prodi": "Ilmu Contoh", "nm_jenj_didik": "S1",
            "nm_kel_bidang": "Teknik", "a_stem": "STEM", "kabupaten_pt": "Kota Contoh",
            "provinsi_pt": "Prov. Contoh",
        },
        {"tahun": "2025", "npsn": "1000001", "kode_prodi": "11111", "nm_prodi": "Prodi Lain"},
    ]  # fmt: skip
    dashboard = """
        <select id="filterTahun"><option value="2024">2024</option>
        <option value="2025" selected>2025</option></select>
        <script>const genderStats = {"Mahasiswa Baru":{"L":1},"Mahasiswa Terdaftar":{"L":20,"P":30}};
        const totalDosen = 7;
        const ptKelompokRaw = [{"kelompok":"PTS","total":3},{"kelompok":"PTN","total":1}];
        const prodiBidangRaw = [{"label":"Seni","total":2},{"label":"Teknik","total":9}];</script>
    """
    # What the site's own search shows, by route.
    ranked = {
        "pt-ranked": [
            ["000001", "UC", "UNIVERSITAS CONTOH"],
            ["000009", "", "AKADEMI &amp; TUTUP"],
        ],
        "prodi-ranked": [
            ["ILMU  CONTOH", "S1", "UNIVERSITAS CONTOH"],
            ["ILMU TUTUP", "D3", "UNIVERSITAS CONTOH"],
        ],
    }
    # name, graduates, percentage as the source prints them
    field = [("Teknik &amp; Seni", "1.009.969", "47,50"), (" Kimia", "93", " 7,53"), ("Baru", "-", "-")]
    page_size = 2

    def __init__(self) -> None:
        self.calls = []
        self.outcome = None  # set to a response or an exception to answer every call with it
        self.outcomes = {}  # the same for the URLs that contain a text

    def get(self, url, **options):
        self.calls.append((url, options))
        if isinstance(self.outcome, Exception):
            raise self.outcome
        for text, outcome in self.outcomes.items():
            if text in url:
                if isinstance(outcome, Exception):
                    raise outcome
                return outcome
        return self.outcome or self._answer(url)

    def _answer(self, url):
        path = url.split("/", 3)[3]
        if path.startswith("field/"):
            page = int(path.rpartition("=")[2])
            shown = self.field[(page - 1) * self.page_size : page * self.page_size]
            cards = "".join(
                f'<p title="{name}" class="a">{name}</p><p>Total Lulusan Mahasiswa: <!-- -->{total}</p>'
                f"<p>Persentase Lulusan: <!-- -->{percentage}<!-- -->%</p>"
                for name, total, percentage in shown
            )
            paging = f'\\"pageSize\\":{self.page_size},\\"total\\":{len(self.field)}'
            return OpenAnswer(text=cards + paging)
        if path.startswith("search/") and (rows := self.ranked.get(path.split("/")[1])):
            body = "".join(
                "<tr>" + "".join(f"<td><span>{cell}</span></td>" for cell in [*row, "Detail"]) + "</tr>"
                for row in rows
            )
            return OpenAnswer(text=f"<table><thead><tr><th>A</th></tr></thead><tbody>{body}</tbody></table>")
        if path.startswith("stats/"):
            return OpenAnswer(text=self.dashboard)
        rows = self.institutions if path.startswith(("search/pt", "pt/detail")) else self.programs
        return OpenAnswer(payload={"data": rows, "recordsFiltered": len(rows)})


class OpenAnswer:
    def __init__(self, text="", payload=None, status_code=200) -> None:
        self.text = text
        self.payload = payload
        self.status_code = status_code

    def json(self):
        if self.payload is None:
            raise ValueError("no json")
        return self.payload


@pytest.fixture
def open_source(monkeypatch):
    source = OpenSource()
    monkeypatch.setattr(api_client, "open_session", source)
    api_client.open_data._fields.clear()
    yield source
    api_client.open_data._fields.clear()
