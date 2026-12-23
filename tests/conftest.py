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
            "search.all search.pt search.prodi search.dosen search.mhs "
            "pt.detail pt.ratio pt.students pt.study-duration pt.names pt.tuition "
            "pt.facilities pt.logo "
            "prodi.detail prodi.description prodi.headcount prodi.names prodi.tuition "
            "dosen.profile dosen.education dosen.teaching dosen.research dosen.service "
            "dosen.works dosen.patents mhs.detail field.programs"
        ).split()
    },
    "pt.programs": "pt/programs/{0}/{1}",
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
