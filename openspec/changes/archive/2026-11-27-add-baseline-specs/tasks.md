# Tasks

> Run tests with `docker compose run --rm --no-deps -T web pytest ...` while another project holds port 8000
> (`docker compose exec web` needs the `web` container, which cannot start then). `--no-deps` starts neither
> `db` nor `redis`, so run `docker compose up -d db redis` first. Baseline before starting:
> **11 passed**. Test code only; if a new test reveals that a spec scenario is wrong, fix the **spec**, not the app.

## 1. Prepare the test package

- [x] 1.1 Delete the empty stub `backend/core/tests.py` and create `backend/core/tests/__init__.py` (empty), so `core/tests/` can hold test files. Verify: `pytest -q` still reports 11 passed and `pytest --collect-only core` shows no import error.

## 2. `auth` scenarios (file: `backend/accounts/tests/test_auth.py`)

- [x] 2.1 Login failures: `test_login_with_unknown_email_fails` and `test_login_with_inactive_user_fails`, each asserting the **same** status, code and message as a wrong password (a `parametrize` over three cases is fine); `test_login_with_missing_fields_fails` posting `{}` and asserting 400, `validation_error`, and `fields` containing `email` and `password`. Also extend the existing `test_login_returns_access_token_and_sets_refresh_cookie` with two assertions: the cookie's `max-age` is `604800`, and the decoded `access` token has `exp - iat == 600`. Verify: the 3 new cases pass and the extended test still passes.
- [x] 2.2 `/me` shape and failures: `test_me_returns_only_the_public_fields` (exact key set `{id, email, first_name, last_name, role}`), `test_me_with_a_junk_token_fails` (`token_not_valid`), `test_me_with_an_expired_token_fails` (build an `AccessToken.for_user(user)` and set its expiry in the past with `set_exp(lifetime=-timedelta(seconds=1))`), `test_me_with_a_refresh_token_fails`, `test_me_for_an_inactive_user_fails` (`authentication_failed`), `test_me_for_a_deleted_user_fails` (issue the token, `user.delete()`, then call `/me/` → 401 `authentication_failed`). Verify: 6 new tests pass.
- [x] 2.3 Refresh cases: `test_refresh_with_a_garbage_cookie_fails` (401 `token_not_valid`), `test_refresh_for_an_inactive_user_fails` (log in, set `is_active=False`, refresh → 401 `no_active_account`) and `test_refresh_ignores_the_request_body` (valid cookie, body `{"refresh": "junk"}` → 200). Verify: 3 new tests pass.
- [x] 2.4 Logout edge cases: `test_logout_with_a_garbage_cookie_succeeds`, `test_logout_with_an_already_blacklisted_token_succeeds` (the test client empties the cookie after the first logout, so **put the old token back by hand**, `api_client.cookies[COOKIE] = refresh`, before the second call, as the existing logout test does; then assert 204. Without that line the second call takes the "no cookie" branch and tests nothing new), `test_logout_works_with_an_expired_access_token` (valid cookie, expired `Authorization` header → 204; then prove the revocation: save `refresh = api_client.cookies[COOKIE].value` **before** logout, put it back with `api_client.cookies[COOKIE] = refresh` after it, and assert `post(REFRESH_URL)` is 401 `token_not_valid`. Without the put-back the jar holds an empty cookie and refresh answers 400, Known gap 11). Also extend `test_logout_blacklists_the_token_and_clears_the_cookie` with `response.cookies[COOKIE]["max-age"] == 0` and `["path"] == "/api/v1/auth/"`. Verify: 3 new tests pass and the extended test still passes.

## 3. `rate-limiting` scenarios (same file, section "throttling")

- [x] 3.1 `test_correct_logins_count_towards_the_limit` (5 successful logins, each without a `Retry-After` header; 6th → 429), `test_other_addresses_have_their_own_allowance` (exhaust `REMOTE_ADDR="10.0.0.1"`, then a request from `10.0.0.2` is not 429), `test_throttled_response_says_when_to_retry` (`Retry-After` is an int from 1 to 60 and the message contains it). Verify: 3 new tests pass. The existing throttle test already covers "fifth attempt still allowed" and the 6th-refused scenario; note that in a comment, and extend it so the 429 body has only the key `error` and the response sets no `refresh_token` cookie ("no tokens are issued").

## 4. `api-errors` scenarios (file: `backend/core/tests/test_exceptions.py`)

- [x] 4.1 Through HTTP: `test_unknown_api_url_returns_json_404` (GET `/api/nope/`), `test_unknown_versioned_url_returns_json_404` (POST `/api/v1/nope/`), `test_wrong_method_returns_405` (GET `/api/v1/auth/login/`), `test_malformed_json_returns_parse_error` (body `{not json`, `Content-Type: application/json` → 400 `parse_error`), and `test_only_validation_errors_have_fields` parametrized over two 401s (no token and a junk token on `/me/`), a 404 and a 405: `set(body["error"]) == {"code", "message"}`. Verify: 8 new test cases pass.
- [x] 4.2 Validation shape: `test_validation_error_lists_the_fields` (login `{}` through HTTP), and two direct calls to `api_exception_handler(exc, {})`: Django `ValidationError("Deal is closed.")` → `fields == {"non_field_errors": ["Deal is closed."]}`, and `ValidationError({"email": ["Not valid."]})` → `fields == {"email": ["Not valid."]}`. Verify: 3 new tests pass.
- [x] 4.3 `test_http404_becomes_not_found` (Django `Http404` → 404, `not_found`), `test_permission_denied_becomes_403` (Django `PermissionDenied` → 403, `permission_denied`) and `test_unexpected_error_is_a_generic_500` (`ValueError("secret detail")` with the `settings` fixture setting `DEBUG = False`: body equals `{"error": {"code": "server_error", "message": "Something went wrong."}}` and `"secret detail"` is not in the response) and `test_unexpected_error_in_debug_mode_reaches_django` (`settings.DEBUG = True`: `api_exception_handler(ValueError(), {}) is None`). Verify: 4 new tests pass.

## 5. `health` scenarios (file: `backend/core/tests/test_health.py`)

- [x] 5.1 `test_health_is_ok_when_everything_works` (anonymous GET → 200 `{"db": "ok", "redis": "ok"}`), `test_health_is_503_when_redis_is_down` and `test_health_is_503_when_the_database_is_down` (use `monkeypatch` to make `core.views._check_redis` / `_check_db` return `"error"`; assert the exact body), `test_health_ignores_a_bad_token` (`Authorization: Bearer hello123` → 200), `test_health_rejects_other_methods` (POST → 405 `method_not_allowed`, HEAD → 405; parametrized). Verify: 6 new test cases pass. Needs the `db` fixture and a running Redis (the compose `redis` service).

## 6. Quality gate (②)

- [x] 6.1 Run the whole suite. Verify: `docker compose run --rm --no-deps -T web pytest -q` reports 0 failed and a passed count of 50 (11 existing + 39 new cases; if it differs, explain why in the day note). Result: 51 at first; **55** after the expert gate (one self-comparing case removed; refresh with an expired bearer, PUT/PATCH/DELETE on unknown URLs and the DRF `ValidationError` case added); run it twice to prove nothing depends on order or on leftover cache.
- [x] 6.2 Run `docker compose run --rm --no-deps -T web python manage.py makemigrations --check --dry-run` and `... manage.py check`. Verify: "No changes detected" and "no issues".
- [x] 6.3 Confirm no production code changed. Verify: `git diff --stat` and `git status --short` list only `backend/**/tests/**`, the deleted `backend/core/tests.py` and files under `openspec/`, `docs/` and `.claude/`. (ruff and mypy are skipped until Day 16.)
- [x] 6.4 Map every scenario to a test. Verify: a table in the day note lists each scenario name from the four specs next to the test that proves it, with no empty row.

## 7. Expert gate (③)

- [x] 7.1 Run `spec-reviewer` in **baseline mode** on the four specs and `django-drf-expert` on the test diff, in parallel. Give them the change id and the git range, not our conclusions. Verify: each returns a report; real findings are fixed (spec text or tests), the rest are noted. `security-auditor` is skipped: no production code changed.

## 8. Verify, archive, learn

- [x] 8.1 Run `openspec validate add-baseline-specs --strict`, then `/openspec-verify-change` if the harness enables it (otherwise the 6.4 table is the check). Verify: both pass, and the scenario ↔ test table from 6.4 has no gap.
- [x] 8.2 Run `/openspec-archive-change`, then create `CHANGELOG.md` (it does not exist yet) with a short entry. Verify: `openspec list --specs` shows `auth`, `api-errors`, `health` and `rate-limiting`, and `openspec/changes/archive/` holds the change.
- [x] 8.3 Write `docs/learn/day-15-baseline-specs.md` (with "Expert lens" and "Python inside Django"); update `docs/learn/skills-map.md`, `docs/learn/README.md` and `docs/learning-log.md`; in `docs/backlog.md` mark Day 15 ✅ (and Day 14 once the MCP servers are approved). Verify: links in the README row and skills map resolve.

## Workflow follow-up

- Commit `day 15: baseline specs` only when the developer says so.
