# Changelog

Changes that went through the OpenSpec pipeline, newest first. One entry per change (one day).
Days 1–14 came before this file; see [docs/learning-log.md](docs/learning-log.md).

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
