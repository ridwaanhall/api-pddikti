from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


client = TestClient(app)
settings = get_settings()

REQUIRED_CREDIT = settings.required_credit_line


def test_landing_page_works() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Open Web Playground" in response.text
    assert "Swagger Docs" in response.text
    assert settings.brand_name in response.text
    assert settings.maintainer in response.text
    # Non-affiliation notice must be present on the public landing page.
    assert "Not affiliated with" in response.text


def test_api_overview_works() -> None:
    response = client.get("/api/")
    assert response.status_code == 200
    assert response.headers.get("X-Project-Credit")
    assert settings.brand_name in response.headers.get("X-Project-Credit", "")
    payload = response.json()
    assert payload.get("success") is True
    assert payload.get("credit") == REQUIRED_CREDIT
    assert "service" in payload
    assert "availability" in payload
    assert "documentation" in payload
    assert "support" in payload
    assert "alternative_endpoints" in payload
    assert payload.get("disclaimer")
    assert "not affiliated" in payload["disclaimer"].lower()


def test_blocked_api_response_includes_credit_header() -> None:
    response = client.get("/api/search/all/informatika/")
    if response.status_code == 503:
        assert response.headers.get("X-Project-Credit")
        assert settings.brand_name in response.headers.get("X-Project-Credit", "")
        payload = response.json()
        # A 503 can also come from PDDikti itself when the test machine cannot reach it;
        # only the protection block's own answer has the shape checked below.
        if not isinstance(payload.get("status"), dict):
            return
        assert payload.get("success") is False
        assert payload.get("status", {}).get("code") == "API_TEMPORARILY_UNAVAILABLE"
        assert "documentation" in payload
        assert "support" in payload
        assert "alternative_endpoints" in payload


def test_api_docs_works() -> None:
    response = client.get("/api/docs")
    assert response.status_code == 200
    assert "swagger" in response.text.lower()


def test_api_redoc_works() -> None:
    response = client.get("/api/redoc")
    assert response.status_code == 200
    assert "redoc" in response.text.lower()


def test_web_api_page_works() -> None:
    response = client.get("/web")
    assert response.status_code == 200
    assert "Routes" in response.text
    assert "Execute" in response.text
    assert "Snippet" in response.text


def test_web_group_page_works() -> None:
    response = client.get("/web/routes/dosen")
    assert response.status_code == 200
    assert "Lecturers (Dosen)" in response.text
    assert "Get lecturer profile" in response.text


def test_web_proxy_overview_works() -> None:
    response = client.get("/web/api-overview/")
    assert response.status_code == 200
    payload = response.json()
    assert "service" in payload


def test_every_api_answer_and_the_schema_point_to_the_hosted_terms() -> None:
    """Callers are told of the terms: a Link header on /api answers and termsOfService in OpenAPI."""
    from pathlib import Path

    from app.main import TERMS_URL

    link = client.get("/api/").headers.get("Link", "")
    assert TERMS_URL in link and 'rel="terms-of-service"' in link
    assert client.get("/api/openapi.json").json()["info"]["termsOfService"] == TERMS_URL
    root = Path(__file__).resolve().parent.parent
    assert (root / "HOSTED_API_TERMS.id.md").is_file()
    assert "the Indonesian version governs" in (root / "HOSTED_API_TERMS.md").read_text()


def test_a_removed_record_is_gone_from_its_page_and_every_list(monkeypatch) -> None:
    """Removal at a person's request (HOSTED_API_TERMS.md, "If the data is about you")."""
    from app.core import removals

    removed = frozenset({"gone-1"})
    data = {"mahasiswa": [{"id": "gone-1", "nama": "A"}, {"id": "kept-2", "nama": "B"}], "dosen": [{"id_sdm": "gone-1"}]}
    assert removals.drop_removed(data, removed) == {"mahasiswa": [{"id": "kept-2", "nama": "B"}], "dosen": []}
    assert removals.drop_removed(data, frozenset()) is data  # empty list: answers untouched

    monkeypatch.setattr(removals, "REMOVED_IDS", removed)
    for path in ("/api/mhs/detail/gone-1/", "/api/dosen/profile/gone-1/"):
        response = client.get(path)
        assert response.status_code == 410, path
        assert response.json()["credit"] == REQUIRED_CREDIT


def test_uv_lock_stays_in_the_format_fastapi_cloud_reads() -> None:
    """FastAPI Cloud failed every deploy from 9 Nov 2026 after Dependabot wrote uv.lock as
    `revision = 5`. Keep `revision = 3`: after a dependency bump, set the line back and run `uv lock`."""
    from pathlib import Path

    head = (Path(__file__).resolve().parent.parent / "uv.lock").read_text().splitlines()[:3]
    assert "revision = 3" in head
