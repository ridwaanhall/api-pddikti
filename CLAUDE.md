# CLAUDE.md

Sivitas API: a read-only FastAPI service over Indonesian higher-education data, with a
server-rendered playground at `/web`. It stores nothing; every data endpoint calls an upstream.

## Commands

```bash
uv sync                                    # install, dev tools included
uv run fastapi dev                         # run with reload on :8000
uv run pytest                              # all tests, offline, a few seconds
uv run pytest tests/test_app.py -k terms   # some tests
uv lock --upgrade && uv sync               # upgrade dependencies
```

## Layout

- `app/main.py`: the app, middleware order, mounts.
- `app/core/config.py`: `Settings` (pydantic-settings). Every setting lives here.
- `app/core/middleware.py`: caller IP, availability gate, response headers.
- `app/core/removals.py`: ids of people who asked to be removed.
- `app/services/api_client.py`: all upstream HTTP. `fetch(route, *values)` is the only entry point.
- `app/services/upstream_routes.py` and `.enc`: encrypted upstream paths.
- `app/api/routes/*.py`: one module per domain. `app/api/common.py`: `respond` and `respond_person`.
- `app/api/router.py`: `ROUTE_GROUPS`, the playground's labels per OpenAPI tag.
- `app/web/`: pages, playground, sitemap.

## Never expose the source

This repository is public. Upstream hosts and endpoint paths must not appear in code, tests,
docs, comments, commit messages or API answers.

- Hosts come from the environment. Paths are encrypted and used by name, such as `"pt.detail"`.
- Edit paths with `scripts/upstream_routes.py`. Never commit `upstream_routes.json` or `.env`.
- Error answers contain fixed text only, never upstream text or `str(exc)`. CodeQL also flags the
  latter as stack trace exposure.
- `tests/conftest.py` has placeholder routes. A new route name needs a placeholder there.

## Adding an endpoint

1. Add its name and path template to the encrypted routes. `{0}`, `{1}` are the values in order.
2. Add the route in `app/api/routes/`, with `summary` and `description`, returning
   `respond("name", value)`. Use `respond_person` when the id identifies a person, so that
   removed records answer 410.
3. Add the placeholder in `tests/conftest.py` and raise the count in
   `test_every_published_endpoint_answers`.

The playground, sitemap and docs are built from the OpenAPI schema and need no change.

## Rules

- Public URLs, operation ids and response shapes are a contract with callers. Do not change them
  as part of a cleanup.
- The playground calls the API in-process through `_call_api`. Keep its fixed host and prefix and
  its dot-segment check: they stop a caller from reaching other routes.
- Keep Python below 3.15 (`.python-version`, `requires-python`); the reason is in
  `test_python_is_pinned_to_a_version_with_ready_made_wheels`.
- The data names real people. Do not log it, store it, or use real records in tests.
- `HOSTED_API_TERMS.id.md` governs over the English version. Change both together.

## Status

Since December 2026 the upstream answers 404 on every path and its site requires human
verification for data. Do not try to get around that check. Live data needs official access or
another source.
