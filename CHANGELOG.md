# Changelog

Changes that went through the OpenSpec pipeline, newest first. One entry per change (one day).
Days 1–14 came before this file; see [docs/learning-log.md](docs/learning-log.md).

## Day 17 — `add-ci-workflow` (2026-11-28)

### Added
- GitHub Actions CI (`.github/workflows/ci.yml`): the 7 backend checks on every push and every PR into `main`, against
  fresh PostgreSQL 17 and Redis 7, with throwaway settings, a read-only token and SHA-pinned actions. Specs
  `continuous-integration` and `agent-guardrails`.
- A Claude Code `PostToolUse` hook that runs `ruff format` on each edited backend Python file (never blocks).

### Changed
- `.claude/settings.json`: the allow list holds only exact gate commands (no wildcards), and deny rules block
  `/proc/*/environ`, `--basetemp`, `--junit-xml`, `--output-file` and `--unsafe-fixes`.

### Not yet confirmed
- CI's first real run is the day-end push to `main`; "A pull request is checked" is confirmed on the first real PR.

## Day 16 — `add-quality-gates` (2026-11-28)

### Added
- ruff (lint + format) and mypy with django-stubs 5.2 and djangorestframework-stubs 3.16, configured in
  `backend/pyproject.toml`; spec `quality-checks` (the 7-check backend gate, listed in `CLAUDE.md`).
- Type hints for all application code in `core`, `accounts`, `config` and `manage.py`.
- `backend/requirements-dev.txt` for test and quality tools; ADR 006.

### Changed
- `requirements.txt` holds runtime packages only; the Dockerfile installs them by default and `docker-compose.yml`
  opts the dev image in to the dev file.
- The backend is formatted with ruff; `.env.*` and the tool caches are ignored.
- `UserManager.get_by_natural_key(None)` raises `DoesNotExist` instead of `AttributeError` (no caller passes `None`).

No API behaviour, migrations or endpoints changed (55 tests pass with `DJANGO_DEBUG=True` and `False`).

## Day 15 — `add-baseline-specs` (2026-11-27)

### Added
- Baseline specs in `openspec/specs/`: `auth`, `api-errors`, `health`, `rate-limiting` (11 requirements,
  49 scenarios). They describe the behaviour built on Days 5–11.
- Tests for every scenario: the suite goes from 11 to 55 (`backend/accounts/tests/test_auth.py`, new
  `backend/core/tests/` package with `test_exceptions.py` and `test_health.py`).

### Removed
- The empty `backend/core/tests.py` stub.

### Known gaps (recorded, not fixed)
- 14 gaps in the archived change's `design.md`, among them the login-throttle bypass via `X-Forwarded-For`,
  a 500 on refresh for a deleted user, a 400 on refresh with an empty cookie, and settings derived from `DEBUG`
  at import time.

No production code, API behaviour, migrations or dependencies changed.
