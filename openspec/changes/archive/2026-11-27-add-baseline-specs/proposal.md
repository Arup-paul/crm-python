# Proposal

**Serves:** PRD-00 (OpenSpec specs for all behaviour) and PRD-01 (sign in and session).
**Backlog row:** Our Day 15, "Baseline specs for what already exists".

## Why

Days 5–11 built login, refresh, logout, `/me`, the error shape, the health check and login throttling with no
written spec. `openspec/specs/` is empty, so the rule "specs are the source of truth" has nothing to stand on,
and later changes (Slice 1 and on) cannot say what they modify. The Day 14 trial run also showed that parts of
this code are untested or wrong, and nothing recorded which was which.

## What Changes

- Add four **baseline specs** describing what the code does **today**, each requirement backed by code and a test:
  `auth`, `api-errors`, `health`, `rate-limiting`.
- Add the **missing tests** for behaviour that is true today but was never tested (39 new test cases; see `tasks.md`),
  so every scenario in the four specs has at least one test.
- Remove the empty `core/tests.py` stub, because pytest never collects it and it would clash with the new
  `core/tests/` package.
- Record the bugs found by the trial run in `design.md` under **Known gaps**. They are **not** written into the
  specs as requirements, and **not** fixed here.
- **No production code changes.** Only files under `backend/**/tests/` and the stub deletion.

## Capabilities

### New Capabilities
- `auth`: login with email and password, the access token, `/me`, refresh through the HttpOnly cookie with
  rotation, logout.
- `api-errors`: the one JSON shape every API error uses, and which status code and `code` each kind of error gets.
- `health`: the public health endpoint for monitoring.
- `rate-limiting`: the limit on login attempts and the shape of a refused request.

### Modified Capabilities
<!-- None: openspec/specs/ is empty. -->

## Out of scope

- Fixing any bug listed under "Known gaps" (throttle bypass through `X-Forwarded-For`, refresh of a deleted
  user answering 500, the dev-only crash of `GET /api/v1/auth/refresh/` in the browsable API, and the rest).
  Each gets its own small change, which will **add or modify** a requirement here.
- Specs for things that do not exist yet: password reset, user management, roles and permissions,
  pagination (no list endpoint exists), CORS.
- Production-only settings (the cookie `Secure` flag, HTTPS settings): tests run with the development
  configuration, so they cannot prove them yet.
- ruff, mypy and CI (Day 16).

## Impact

- New: `openspec/specs/{auth,api-errors,health,rate-limiting}/spec.md` (written when this change is archived).
- Tests: `backend/accounts/tests/test_auth.py` (extended), new `backend/core/tests/` package,
  `backend/core/tests.py` deleted.
- No migrations, no new dependencies, no API behaviour change. The suite goes from 11 tests to 50 (parametrized cases count separately).
