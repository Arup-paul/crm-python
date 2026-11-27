# Proposal

**Serves:** PRD-00 (engineering foundation: every change is checked before it lands).
**Backlog row:** Our Day 16, `add-quality-gates`. TASK-PLAN reference: Day 123 (ruff), pulled forward, plus mypy.
The CI workflow and the agent's format hook were split out into **Day 17, `add-ci-workflow`** at the spec gate
(this change was 22 tasks, too big for one day).

## Why

The ② quality gate in `CLAUDE.md` lists `ruff` and `mypy`, but neither exists yet, so the gate is only `pytest`
and `makemigrations --check`. The code has no type hints (Known gap 10 from Day 15), and the test tools are
installed from the same `requirements.txt` that production will use. Slice 1 will add a lot of Python; it is
cheaper to set the rules now, on about 1,300 lines, than later on 10,000.

## What Changes

- **ruff** as linter and formatter, configured in a new `backend/pyproject.toml`. The existing code is fixed
  and formatted once.
- **mypy** with the **django-stubs** and **djangorestframework-stubs** plugins. All application code
  (`core`, `accounts`, `config`, `manage.py`) must be annotated; tests are type-checked but need no
  annotations. The existing code gets its type hints, which closes Known gap 10.
- **`backend/requirements-dev.txt`**: `pytest`, `pytest-django`, ruff, mypy and the stubs move out of
  `requirements.txt`. The dev image installs the dev file.
- **ADR 006**: the quality tooling and the requirements split (CLAUDE.md: no new dependency without an ADR).
- **`CLAUDE.md`**: one command per check, including pytest with `DJANGO_DEBUG=False`, so the gate is the
  same list every day (and the same list CI will run on Day 17).
- `.gitignore` and `backend/.dockerignore`: the ruff and mypy caches.

## Capabilities

### New Capabilities
- `quality-checks`: the backend checks a developer runs before a change lands (lint, format, types, Django system
  check, migrations, tests in both settings modes), what makes each one fail, and what they ignore.
  Day 17's `continuous-integration` will run exactly these checks on every push.

### Modified Capabilities
<!-- None. auth, api-errors, health and rate-limiting behave exactly the same: type hints, lint fixes and
     formatting must not change any API behaviour. The 55 existing tests prove it. -->

## Out of scope

- **GitHub Actions CI and the Claude Code format hook**: Day 17 (`add-ci-workflow`). Its findings from this
  spec gate are noted in design.md, under "Carried to Day 17".
- `mypy --strict`, coverage reports, `pre-commit` hooks.
- A production image or production settings (Phase 5). `requirements.txt` is only split out here.
- Fixing Known gaps other than 10. The cookie `Secure` flag still cannot be asserted (gap 9).

## Impact

- New: `backend/pyproject.toml`, `backend/requirements-dev.txt`, `docs/decisions/006-quality-tooling.md`.
- Changed: `docker-compose.yml` (the `web` build opts in to the dev requirements), `backend/requirements.txt` (test tools removed), `backend/Dockerfile` (a `REQUIREMENTS`
  build arg, runtime-only by default), `.gitignore` and `backend/.dockerignore` (tool caches, `.env.*`), `CLAUDE.md` (commands).
- Production code: type hints and lint and format fixes in `core/`, `accounts/`, `config/` and `manage.py`.
  **No behaviour change** except one unreachable path (`get_by_natural_key(None)`, see design.md Decision 4): the 55
  tests must still pass. `config/settings.py` gets the biggest format diff,
  because it still has `startproject`'s single quotes.
- The image must be rebuilt (`docker compose build web`). No migrations.
