# Design

## Context

Days 5–11 built the auth API, the error handler, the health check and login throttling. 11 tests cover part of
it. `openspec/specs/` is empty. See `proposal.md` for the motivation.

A baseline spec is different from a normal one: it describes what **is**, not what **should be**. The risk is
writing down what we *wish* were true. So every scenario here was checked against the code, and every scenario
that no existing test covered was run once in a rolled-back transaction before it went into the spec
(see "How the scenarios were checked").

**Data model:** none, no migrations. **Permissions:** login, refresh, logout and health are public; `/me` needs a
valid access token. **Errors:** every error scenario states its status and `code`.

## Goals / Non-Goals

**Goals:**
- After archive, every observable behaviour of login, refresh, logout, `/me`, errors, health and throttling is in
  a spec, and every scenario has a test.
- A later change can say "MODIFIED requirement X" instead of re-describing the system.
- Honest about what is wrong today: bugs are listed, not hidden and not turned into "requirements".

**Non-Goals:**
- Fixing bugs. A fix changes production code and spec text, so it is its own change.
- Specifying internals (class names, library choices). Specs describe the HTTP contract only.

## Decisions

### Four capabilities, split by what a client sees

| Capability | Why a separate spec |
|---|---|
| `auth` | One contract: how a session starts, continues and ends |
| `api-errors` | Applies to **every** endpoint, now and later. Slices 1–6 will lean on it. It must not live inside `auth` |
| `health` | Used by monitoring, not by users; changes for its own reasons (new checks, Celery in Slice 4) |
| `rate-limiting` | Grows later (per-account limits, other endpoints) without touching `auth` |

Alternative: one big `api` spec. Rejected: a change that touches "login" would then modify a requirement that
also holds the error shape, and the archive merge would be hard to read.

### The error shape is spec'd by outcome, not by handler

`api-errors` says "an unexpected exception gives 500 `server_error`", not "`api_exception_handler` returns...".
The handler is an implementation detail and may be rewritten. The tests still call it directly for the cases that
no real endpoint can trigger yet (Django's `ValidationError` and `PermissionDenied` raised from a service, a
crashing endpoint). When Slice 1 adds real endpoints, those tests can move to the API level.

### Throttling is specified "for requests that carry no forwarding header"

This is the honest wording of a known bug (gap 1 below). The spec is true today, and the fix change will
**modify** the requirement to remove the qualification and add a scenario for a forged header.

### Tests go next to what they test

`accounts/tests/test_auth.py` is extended (auth, rate-limiting). `core/tests/` is new (`test_exceptions.py`,
`test_health.py`). The empty `core/tests.py` created by `startapp` is deleted, because a module `core/tests.py`
and a package `core/tests/` cannot exist side by side.

### How the scenarios were checked

Before writing, the scenarios without a test were run once through Django's test client inside
`transaction.atomic()`, rolled back, with an in-memory cache, so no data in the dev database or Redis changed.
All matched, except the first attempt: it failed with `DisallowedHost` because the shell had no
`testserver` host (pytest-django adds it). That was the probe's problem, not the app's. The expired-access-token
scenario was *not* probed; it is standard SimpleJWT behaviour and its new test will confirm it.

## Concepts

| Concept | Where it shows up | Idiomatic way, and the shortcut it replaces |
|---|---|---|
| **Baseline spec / characterization test** | The whole change | Write down current behaviour, with a test per scenario, *before* changing it. Shortcut: refactor and hope; you then can't tell a bug you introduced from one that was already there |
| **pytest fixtures** (`make_user`, `api_client`, `auth_client`) | New tests reuse `backend/conftest.py` | A fixture builds what a test needs and cleans up. Shortcut: build users by hand in each test |
| **`@pytest.mark.parametrize`** | Wrong-credential cases that must give the same answer | One test body, many inputs. Shortcut: copy the test three times |
| **`monkeypatch`** | Making `_check_redis` / `_check_db` fail in health tests | Replace one attribute for one test, undone automatically. Shortcut: stop the real Redis container in a test (slow, flaky) |
| **`settings` fixture** (pytest-django) | Turning `DEBUG` off for the 500 test | Changes a setting for one test and restores it |
| **Calling a function directly vs through HTTP** | `api_exception_handler(exc, {})` | Cheap unit test for a case no URL can trigger yet. Trade-off: it skips URL routing and middleware, so one test also goes through HTTP where it can |
| **Rollback-per-test** | Why a probe in `manage.py shell` could use `transaction.atomic()` and raise to undo | The same trick pytest-django uses for every test |
| **Python: exceptions as control flow** (`raise Rollback`) | The probe script | Raising a private exception is the standard way to leave `atomic()` and undo it |

## Known gaps (found by the Day 14 trial run; none is fixed here)

These are **not** in the specs as passing requirements. Each needs its own change. The first four are the ones
that touch these four capabilities.

| # | What is wrong today | Which spec changes when it is fixed | Proposed fix |
|---|---|---|---|
| 1 | **Login throttle bypass.** `NUM_PROXIES` is unset, so DRF uses the whole `X-Forwarded-For` header as the client's identity. A different fake header per try gives a fresh allowance | `rate-limiting`: drop the "no forwarding header" qualification, add a forged-header scenario | `NUM_PROXIES: 0` and a test with 5 different headers. Later the real proxy count in production |
| 2 | **Refresh for a hard-deleted user answers 500**, not 401 (`User.DoesNotExist` is not mapped to an API error) | `auth`: add a "deleted user" scenario to the refresh requirement (401) | Catch it in `RefreshView`; block hard deletes in the admin |
| 3 | `GET /api/v1/auth/refresh/` crashes in dev (the browsable API calls `get_serializer()`, which indexes the missing cookie) | none (dev only) | Move the cookie read from `get_serializer` into `post` |
| 4 | Changing a password does not revoke refresh tokens, and rotation extends a session forever | `auth`: new "password change ends sessions" requirement | `CHECK_REVOKE_TOKEN` and a `revoke_all_tokens(user)` service |
| 5 | The login endpoints accept form-encoded bodies and are CSRF-exempt: a cross-site form can log a victim into the attacker's account (PLAUSIBLE, not tested in a browser) | `auth`: "only JSON bodies" scenario (415) | `parser_classes = [JSONParser]` on the three auth views |
| 6 | `/admin/login/` has no rate limit | `rate-limiting`: new requirement | With the production work |
| 7 | Reusing a rotated refresh token is refused but does not revoke the whole token family | `auth` | With gap 4 |
| 8 | `/api/health/` has no throttle; it opens a Redis connection on every call | `health` / `rate-limiting` | A generous anonymous scope |
| 9 | The cookie `Secure` flag and other production settings are set at import time from `DEBUG`, so tests run with the development values and cannot prove them. pytest-django forces only `settings.DEBUG = False` at runtime; `REST_FRAMEWORK` (SessionAuthentication, BrowsableAPIRenderer) and `REFRESH_COOKIE` keep whatever `DJANGO_DEBUG` the environment had, so the suite's auth and renderer chain depends on who runs it (found by django-drf-expert) | `auth`: "cookie is Secure outside development" | Read the flag from its own setting; test it |
| 10 | Type hints are missing across `core/` and `accounts/` | none | Day 16 (mypy) |
| 11 | `POST /api/v1/auth/refresh/` with an **empty** `refresh_token` cookie answers 400 `validation_error` (field `refresh`), not 401. A browser has exactly that cookie after logout, so the React app will meet it | `auth`: add an "empty cookie" scenario to the refresh requirement (401) | Treat an empty cookie like a missing one in `RefreshView.post` |
| 12 | `OPTIONS` on an unknown `/api/` URL answers 200 with framework metadata, and `HEAD` answers 405. The spec therefore says "GET, POST, PUT, PATCH or DELETE" for unknown URLs. CORS preflights will use `OPTIONS` | `api-errors` | Decide with the CORS work (Phase 5) |
| 13 | With `DEBUG` on, a client sending `Accept: text/html` gets the browsable API's HTML page for errors (and for health), and an unexpected exception shows Django's HTML debug page. The specs therefore promise JSON only to clients that accept JSON | `api-errors` | Decide with the production-settings work |
| 14 | With `DEBUG` on, `SessionAuthentication` is enabled, so a browser logged in to `/admin/` is authenticated on every API endpoint without an access token. The `auth` spec does not mention it: it is decided at import time, so no test can prove it either way | `auth`: add "admin session is not accepted" once fixed | Decide with the production-settings work (keep it dev-only, or remove it) |

The full list with severities and who found each one is in `docs/learn/day-14-agents-mcp.md`.

## Risks / Trade-offs

- **[A spec that bakes in a bug]** → Gaps 1 and 9 are the two places where wording matters. Gap 1 is handled
  with an explicit qualification; gap 9 has no `Secure` requirement at all.
- **[Handler tests skip the URL layer]** → Accepted until a real endpoint can raise these errors (Slice 1);
  the 404, 405 and 401 cases already go through HTTP.
- **[Simulating a dead database or Redis]** → The tests break the I/O call (`redis.Redis.ping`, and the view
  module's `connection`), not our own helpers, so the view's real `except` blocks run (found at the expert gate:
  patching `_check_db` itself would not test them). The real DB connection is not patched, because
  pytest-django's teardown rollback runs before `monkeypatch` is undone.
- **[Lifetimes as MUST-level text]** → The spec states "10 minutes" and "7 days" because the frontend's silent
  refresh depends on the access lifetime and the cookie must not outlive the token. If they change, a change
  modifies the requirement and the test: that is the point of a contract.
- **[Specs describe today's IDs]** → The error `code` values (`no_active_account`, `token_not_valid`) come from
  SimpleJWT, a library we do not control. Upgrading it could rename a code and fail a test. That is intended:
  the test is what notices.
- **[One day, 39 new test cases]** → The tests are small and follow a pattern. If it takes more than a day, split by
  capability and archive in two steps.
