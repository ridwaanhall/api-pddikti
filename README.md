# Sivitas API

Structured access to Indonesian higher-education data — universities, study programs,
lecturers, and students — behind a clean, documented, production-grade FastAPI service.

The name comes from *sivitas akademika*, the Indonesian term for a university's academic
community.

> [!IMPORTANT]
> **Sivitas API is an independent, community-maintained project.** It is not affiliated
> with, endorsed by, sponsored by, or operated by PDDikti, the Kementerian Pendidikan
> Tinggi, Sains dan Teknologi, or any government body. It reads publicly available
> higher-education data and re-serves it in a structured form; the underlying data belongs
> to its original publisher and all rights remain with them.
>
> Data is provided **as-is**, with no warranty of accuracy, completeness, or availability.
> Verify anything consequential against the official source before relying on it. If you
> represent the data source and would like something changed or taken down, contact the
> maintainer and it will be actioned.

## Status

**December 2026: 21 of the 44 data endpoints return data.** The source has withdrawn the API
this project used to read. The endpoints below now read what its publisher still serves openly.

| Works | Source data |
| --- | --- |
| `/api/search/pt/`, `/api/search/prodi/` | The site's ten best matches (abbreviations work), then up to 100 from the yearly lists |
| `/api/search/all/` | Universities and study programs only; `not_searched` names the rest |
| `/api/pt/detail/`, `/api/pt/prodi/`, `/api/prodi/detail/` | The same yearly lists |
| `/api/stats/` (5) | Yearly national totals |
| `/api/prodi-bidang-ilmu/` (10) | Program names in a field, with graduates |

The others answer `404`: everything about lecturers and students, and the remaining university
and study program endpoints (ratios, tuition, facilities, history and so on). The source shows
that data only after a human check, which this project does not try to get around.

In search results, `id` is `null` for a study program that is not in the latest yearly list,
usually a closed one. `partial: true` means one of the two search sources did not answer.

**Ids have changed.** A university's `id` is now its national code, such as `051018`, and a study
program's is `<university code>-<program code>`, such as `051018-22201`. The source's old ids no
longer work, because it now issues new ones on every page view.

## Quick start

Requires [uv](https://docs.astral.sh/uv/). It installs the right Python version by itself.

```bash
cp .env.example .env      # then fill in the upstream values below
uv sync
uv run fastapi dev        # http://127.0.0.1:8000
```

Run the tests with `uv run pytest`. They are offline and do not read `.env`.

## Endpoints

| Path | What it serves |
| --- | --- |
| `/` | Landing page |
| `/web` | Interactive playground |
| `/api/` | Service metadata, availability and upstream status |
| `/api/docs`, `/api/redoc` | Swagger UI and ReDoc |
| `/api/openapi.json` | OpenAPI schema |

The data endpoints are grouped by domain, 44 in total. `/api/docs` lists them all.

| Prefix | Data |
| --- | --- |
| `/api/search/` | Keyword search, across everything or one kind of record |
| `/api/pt/` | Universities: profile, study programs, ratios, tuition, facilities, logo |
| `/api/prodi/` | Study programs: profile, headcount, tuition, lecturers by semester |
| `/api/dosen/` | Lecturers: profile, education, teaching, research and other portfolios |
| `/api/mhs/` | Students: profile and academic status |
| `/api/stats/` | National totals |
| `/api/prodi-bidang-ilmu/` | Study programs by field |

```bash
curl "http://127.0.0.1:8000/api/pt/detail/051018/"
```

```json
{
    "status": "success",
    "data": {
        "id": "051018",
        "nama": "Universitas Teknologi Yogyakarta",
        "bentuk_pendidikan": "Universitas",
        "provinsi": "Prov. D.I. Yogyakarta",
        "tahun_data": "2025"
    },
    "credit": "..."
}
```

### Errors

Errors carry `code`, `error`, `message` and `credit`. `code` matches the HTTP status.

| Status | Meaning |
| --- | --- |
| `404` | No record has this id, or the source no longer offers this data |
| Other `4xx` | The source answered with this status |
| `408` | The source did not answer in time |
| `410` | The record was removed at the person's request |
| `502` | The source's answer could not be read or decrypted; see `decrypt_failure` |
| `503` | The source is unreachable (see `upstreams_tried`), not configured, or the API is switched off |

The source's own error text is never passed on, because it can name internal endpoints.

## Configuration

Every setting is an environment variable, documented in `.env.example`. A blank variable
means "use the default". The endpoints that work today need the first three:

| Variable | Purpose |
| --- | --- |
| `OPEN_DATA_BASE_URL` | Statistics portal: institutions, study programs, totals |
| `UPSTREAM_ORIGIN` | Main site: study-field pages, and the origin sent with upstream requests |
| `UPSTREAM_ROUTES_KEY` | Key that decrypts the endpoint paths |
| `UPSTREAM_BASE_URL` | Withdrawn API: base URL of the remaining endpoints |
| `UPSTREAM_DECRYPT_URL` | Withdrawn API: endpoint that exchanges an encrypted payload for JSON |

`GET /api/` reports which upstreams a running deployment has configured.

### The source's endpoints are not in this repository

Hosts are read from the environment. Endpoint paths are in `app/services/upstream_routes.enc`,
encrypted with `UPSTREAM_ROUTES_KEY`, and the code refers to them by name only. Without the
key, the app still runs and the data endpoints answer `503`.

To change a path, with the key set in `.env`:

```bash
uv run python -m scripts.upstream_routes decrypt   # writes upstream_routes.json (git-ignored)
uv run python -m scripts.upstream_routes encrypt   # encrypts it and deletes the JSON
```

To start with your own routes, run `uv run python -m scripts.upstream_routes new-key`, put the
key in `.env`, write `upstream_routes.json`, and run `encrypt`.

## Privacy in the web playground

The playground sends what you type in the body of a request to `/web/execute`, so it never
reaches the address bar or a server access log. The copy-paste snippets do show the public
URL, because that is what a caller needs.

## Stack

FastAPI, pydantic-settings, curl_cffi for upstream requests, httpx2 for the playground's
in-process calls, cryptography for the encrypted routes, and uv for dependencies.

## Source Code License

- This project uses GNU Affero General Public License v3.0 (`LICENSE`) with unmodified
  upstream license text.
- If you use, copy, modify, or redistribute this source code, follow the requirements
  stated in `LICENSE`.
- Any project-specific hosted-service rules are documented separately in
  `HOSTED_API_TERMS.md`.

## Hosted API Usage

- Calling the official hosted API does not by itself mean you are using, copying, or
  redistributing this source code.
- Rules for use of the hosted API are described separately as service terms in
  `HOSTED_API_TERMS.md`, not as source-code license obligations.
- The hosted API is free and not for profit: personal, student, research and campus projects
  are fine with the required credit line; selling, ads, paid services and trading need written
  permission from RoneAI (<hello@rone.dev>) until paid plans open in 2027. The data names real
  people, so it must never be used to profile or contact individuals, collected in bulk, or sold.
  The full rules are in `HOSTED_API_TERMS.md` (Indonesian: `HOSTED_API_TERMS.id.md`, which
  governs if the two differ). Every `/api` answer links to them in a `Link` header.
