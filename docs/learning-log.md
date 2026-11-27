# Learning Log

2–3 lines a day: what I built and what I learned.

## Day 1 — Docker database containers
- Postgres and Redis run in Compose with healthchecks and named volumes.
- A container is throwaway; a volume keeps the data after `down` (only `down -v` deletes it).

## Day 2 — Django in a container
- Dockerfile with a non-root user; `requirements.txt` copied first so the pip layer stays cached.
- Settings read secrets from `.env` through `os.environ`, so nothing secret goes into git.

## Day 3 — Domain map
- `docs/domain.md`: 11 entities, their fields, the relationships and an ER diagram.
- Money is `DecimalField`, never float. `null` is a database rule and `blank` is a form rule; optional text uses `blank=True` only.
- `on_delete`: PROTECT for owners and stages, SET_NULL when the child still makes sense alone, CASCADE for history and notes.

## Day 4 — Design decisions (ADRs)
- Five ADRs in `docs/decisions/`: custom fields in JSON, tags as M2M, soft delete, explicit FKs for activities, API conventions.
- An ADR records the options, the decision and *why*, so later I don't have to re-argue the same choice.

## Day 5 — Custom User with email login
- `accounts.User` extends `AbstractUser`: email login, required first name, a `role` (static for now, dynamic in Phase 7.5).
- `AUTH_USER_MODEL` had to be set before the first `migrate`, because `django_admin_log` and others get FKs to the user table.
- `set_password()` stores a hash; emails are stored lowercase so login ignores capitals.

## Day 6 — Shared base models & code conventions
- `core` app: abstract `TimeStampedModel`, `AuditModel` and `SoftDeleteModel` (`objects` hides archived rows, `all_objects` sees all). Abstract = no table, so no migration.
- `save(update_fields=...)` must list `updated_at`, or `auto_now` doesn't run.
- `docs/architecture.md`: every write goes through a service. Signals are hidden, skipped by `bulk_create()`/`update()`, and don't know the user.

## Day 7 — DRF setup, health check & error shape
- New packages live in the image, so `requirements.txt` changes need `docker compose build` + `up -d`, not `restart`.
- DRF defaults: login required unless `AllowAny`, 25 per page, browsable API only in `DEBUG`. `/api/health/` answers 200 or 503.
- A custom exception handler gives every error `{"error": {code, message, fields}}`; the frontend checks `code`, since session auth answers 403 where JWT answers 401.

## Day 8 — JWT login
- `/api/v1/auth/login/` gives an access token (10 min) and a refresh token (7 days, rotated and blacklisted); `/api/v1/auth/me/` needs the access token, and without one it's 401.
- A JWT's payload is readable by anyone; only the signature (made with `SECRET_KEY`) stops it being changed. Never put secrets in it.
- Testing junk, changed and expired tokens found a crash in the Day 7 error handler (dict-shaped errors). Test the bad cases too.

## Day 9 — Auth for a browser app
- Login now returns only `access` in the body; the refresh token goes in an `HttpOnly`, `SameSite=Lax` cookie limited to `/api/v1/auth/`, so XSS can't read it.
- `/refresh/` reads the cookie (override `get_serializer` on SimpleJWT's view) and rotates it; `/logout/` blacklists it and deletes the cookie with the same `path`, needs no access token, and always answers 204.
- Tested with curl `-c`/`-b` cookie jars: old and logged-out cookies get 401 "Token is blacklisted".

## Day 10 — Test setup + auth tests
- pytest + pytest-django; `pytest.ini` points at `config.settings`, `--reuse-db` keeps `test_crm` between runs. Each test runs in a rolled-back transaction, never on the real `crm` DB.
- `conftest.py` fixtures: `make_user(role=...)` (a factory, unique emails), `api_client` (anonymous, remembers cookies), `auth_client(user)` (a new client with a real JWT, not `force_authenticate`).
- 10 tests lock in Days 5, 8 and 9 (login, case-insensitive email, `/me`, cookie refresh + rotation, logout blacklist): `docker compose exec web pytest` → 10 passed in ~3 s.

## Day 11 — Redis cache & login throttling
- `CACHES` → Redis DB 1 (`REDIS_CACHE_URL`); DB 0 stays for Celery, so `cache.clear()` (`FLUSHDB`) can't drop queued jobs. `.env` changes need `up -d`, not `restart`.
- `ScopedRateThrottle` set globally; `LoginView.throttle_scope = "login"` at `5/min` per IP. The 6th try → 429 `throttled` + `Retry-After`, keys visible as `:1:throttle_login_<ip>` in `redis-cli -n 1`.
- The throttle polluted the tests (counts survived in Redis, outside the DB rollback). An `autouse` `isolated_cache` fixture gives each test an empty LocMemCache: 11 passed, every run.

## Day 12 — OpenSpec setup & rules for the agent
- The project is now spec-driven: OpenSpec 2.2 (`openspec/specs` = what is true now, `openspec/changes` = proposed work), 7 skills, and `CLAUDE.md` with the rule "no feature code without an approved change".
- `.nvmrc` pins Node 20.20.2 for this project only; the machine's default (v14) is too old for OpenSpec and stays as it is.
- An unquoted `: ` in a YAML list item made OpenSpec silently ignore the task rules. Always run a check (`openspec context`) after editing config.

## Day 13 — PRD, backlog & updating the old plans
- `docs/prd.md` gives the MVP 12 requirement ids (PRD-00 … PRD-11) and non-goals; `docs/backlog.md` is the order of work, one row = one OpenSpec change = one day.
- "Our day" (this repo) and "TASK-PLAN day" (the detailed plan) are different numbers after Day 11; one change covers about 2–3 TASK-PLAN days.
- TypeScript from the start, Phase 6 removed. Removing it left `v0.2.0` references in Phase 7: after deleting something, search for everything that pointed at it.

## Day 14 — Review agents, MCP servers & permissions
- 5 read-only review agents in `.claude/agents/` (spec-reviewer, django-drf-expert, react-ts-expert, security-auditor, tutor): own empty context, `tools:` allowlist without Write/Edit, one shared findings format.
- `.mcp.json`: Context7 (current docs) + Playwright (browser QA), pinned versions, run with Node 20's `npx`. MCP = JSON-RPC over stdin/stdout; agents and MCP load only at session start.
- `.claude/settings.json`: deny `.env`, ask before commit/push and spec edits, allow the gate commands. OpenSpec is now a standalone binary with `verify`, `new`, `continue` enabled.

## Day 15 — Baseline specs
- `openspec/specs/` now holds `auth`, `api-errors`, `health`, `rate-limiting`: 11 requirements and 49 WHEN/THEN scenarios describing what Days 5–11 built. Known bugs are listed as 14 "Known gaps" in the design, not written as requirements.
- Every scenario has a test: 11 → 55 tests, no production code changed. Techniques: `parametrize`, `monkeypatch`, the `settings` and `caplog` fixtures, putting a token back into the test client's cookie jar.
- The expert gate's main lesson: a test is worth something only if it fails when its code breaks. Mock at the boundary (`redis.Redis.ping`), not the function under test.

## Day 16 — Quality gates: ruff, mypy & type hints
- `backend/pyproject.toml` configures ruff (lint + format) and mypy with django-stubs 5.2 / drf-stubs 3.16 (the stubs follow Django's version). 29 mypy errors → 0; every app function is typed. `CLAUDE.md` lists the 7-check backend gate.
- Typing exposed hidden assumptions: an `isinstance` narrowing in the exception handler, Liskov on `get_by_natural_key`, a wrong hint inside SimpleJWT. A ruff rule (DJ012) would have broken the default manager: ignore it with the code and the reason.
- Split at the spec gate (22 tasks): CI and the format hook are Day 17. Test tools moved to `requirements-dev.txt`; the Dockerfile defaults to runtime only.

## Day 17 — CI workflow & the format hook
- `.github/workflows/ci.yml` runs the 7-check gate on every push and PR into `main`: fresh Postgres/Redis services on `localhost`, throwaway env, `contents: read`, actions pinned to SHAs, `persist-credentials: false`. First real run: the day-end push.
- A `PostToolUse` hook runs `ruff format` on every backend `.py` I edit; it always exits 0 and reports failures via `additionalContext` (stderr of an exit-0 hook is shown to nobody). Loads at the next session start.
- Security lesson: `*` in an allow rule allows any argument (`ruff check /proc/self/environ` would print `.env`; `pytest --basetemp=/app` deletes `backend/`). The allow list is now exact commands + 5 deny rules.

## Day 18 — Frontend scaffold: React + TypeScript in Docker
- Vite 8 + React 19 + TypeScript 6 (`strict`, `noUncheckedIndexedAccess`) in a `frontend` service at 127.0.0.1:5173, running as `node`, with `node_modules` in a named volume. `/api/` is proxied to `web:8000` without `changeOrigin` (it would make Django answer 400).
- The start page: `fetchHealth()` returns a discriminated union, with a type guard built from `as const` `SERVICES`, a 5 s timeout and abort-safe effects. Four states, one `role="status"` region, and "Try again" kept mounted so focus survives a retry.
- Frontend gate: typecheck → lint (`--max-warnings 0`) → format:check → test (10) → build. The template had switched to TS 7 + oxlint; we kept TS 6 + ESLint (typescript-eslint supports <6.1).
