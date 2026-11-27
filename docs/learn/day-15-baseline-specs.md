# Day 15 — Baseline specs for what already exists

## Today in one minute

- `openspec/specs/` was empty. Now it holds four **baseline specs** that describe what Days 5–11 built:
  `auth`, `api-errors`, `health` and `rate-limiting`. They contain 11 requirements and 49 WHEN/THEN scenarios.
- **Every scenario has a test.** The suite went from **11 to 55 tests**. No production code changed.
- The bugs we already knew about are **not** written as requirements. They are listed as "Known gaps" (14 of
  them) in the archived change's `design.md`, and each one will get its own small change.
- The change went through every gate: ① spec gate (12 findings, 11 fixed), ② quality gate, ③ expert gate
  (`spec-reviewer` in baseline mode plus `django-drf-expert`, 20 findings), then verify and archive.

---

## The big picture

A normal change goes **spec first, code second**. A baseline change goes the other way: the code exists, so the
spec has to describe *what it really does*. The tests are the proof.

```
  code from Days 5–11 ──read──▶ spec (WHEN/THEN) ──each scenario──▶ a test that proves it
         ▲                                                              │
         └────────── if a test fails: fix the SPEC, not the app ────────┘
                     (bugs go to "Known gaps", not into the spec)
```

> **Think of it like a house survey.** Before you renovate, a surveyor draws the house *as it is*, including
> the crooked wall. You don't draw the wall straight because that's how it should be. You write
> "crooked wall: fix later" in the notes. Later work ("move this wall") can only be described against a
> correct drawing.

From now on every change says **ADDED** or **MODIFIED** against these specs. For example, the fix for the
`X-Forwarded-For` throttle bypass (gap 1) will *modify* "Login attempts are limited".

---

## Part 1 — How a requirement is written

```markdown
### Requirement: Current user
The system SHALL return the signed-in user from `GET /api/v1/auth/me/` when ... The response MUST contain
exactly `id`, `email`, `first_name`, `last_name` and `role`, and nothing else.

#### Scenario: Expired access token
- **WHEN** a client calls `/me/` with an access token whose lifetime has ended
- **THEN** the response is 401 with error code `token_not_valid`
```

- **SHALL / MUST** are contract words: they are promises that the frontend and later changes can rely on.
- A **scenario** is one concrete example: one situation (WHEN) and one checkable result (THEN). If you can't
  write a test for a THEN, it's too vague.
- **Failure scenarios matter most.** `auth` has 6 success scenarios and 20 failure ones. The happy path is
  usually the part that already works.

### The one thing reviewers kept catching: saying more than the code does

| The spec first said | The code really does | What we did |
|---|---|---|
| "Every API error is JSON" | With `DEBUG` on, a browser sending `Accept: text/html` gets the browsable API's HTML page | The spec now promises JSON to clients that *accept* JSON. Gap 13 |
| "No valid token → 401" | With `DEBUG` on, being logged in to `/admin/` (a session cookie) is also accepted | Kept the simple sentence. The session part is gap 14, because no test can prove it either way (see Expert lens) |

---

## Part 2 — Test techniques you met today

| Technique | Where | What it does |
|---|---|---|
| `@pytest.mark.parametrize` | login failures, unknown URLs, `fields` check | One test function, many inputs. Each input is reported as its own test (`[unknown_email]`) |
| Parametrize over **callables** | `test_failed_login_never_says_why` | The parameters are small functions (`_unknown_email`, `_inactive_user`), so the test body has no `if/elif` |
| `client.credentials(HTTP_AUTHORIZATION=...)` | `bearer()` helper | Every later request from that client sends the header |
| `client.post(..., REMOTE_ADDR="10.0.0.1")` | throttle by address | Extra keyword arguments become WSGI request fields: here, the client's IP |
| `client.cookies[COOKIE] = value` | logout and refresh tests | Writes straight into the test client's cookie jar |
| `token.set_exp(lifetime=-timedelta(seconds=1))` | `expired_access_token()` | A real, signed token that expired a second ago, so no waiting 10 minutes |
| Call the handler directly | `api_exception_handler(exc, {})` | Tests errors that no endpoint raises yet (Django `ValidationError` from services) |
| `settings` fixture | `DEBUG = False` / `True` | Changes a setting for one test and restores it |
| `monkeypatch.setattr` | health "Redis/DB down" | Swaps an attribute for one test and undoes it afterwards |
| `caplog` | generic 500 | Captures log output, so we can check that the bug *was* logged |

### The cookie-jar trap (task 2.4)
After logout the server sends `Set-Cookie: refresh_token=""; Max-Age=0`, and the test client obeys it like a
browser. If the next request just reused the jar, it would send an **empty** cookie, and `/refresh/` would answer
400, not 401 (gap 11). The test would then prove nothing about revocation. So the tests **put the old token
back by hand** first:

```python
refresh = api_client.cookies[COOKIE].value   # save it before logout
api_client.post(LOGOUT_URL)
api_client.cookies[COOKIE] = refresh         # put it back
assert api_client.post(REFRESH_URL).status_code == 401
```

---

## Scenario → test table (task 6.4)

`A` = `accounts/tests/test_auth.py`, `E` = `core/tests/test_exceptions.py`, `H` = `core/tests/test_health.py`.

### auth
| Scenario | Test |
|---|---|
| Successful login | A `test_login_returns_access_token_and_sets_refresh_cookie` |
| Email in different letter case | A `test_login_email_is_case_insensitive` |
| Wrong password | A `test_login_with_wrong_password_fails` |
| Unknown email | A `test_failed_login_never_says_why[unknown_email]` |
| Inactive user (login) | A `test_failed_login_never_says_why[inactive_user]` |
| Missing fields | A `test_login_with_missing_fields_fails` |
| Valid access token | A `test_me_returns_the_logged_in_user`, `test_me_returns_only_the_public_fields` |
| No token | A `test_me_needs_an_access_token` |
| Token that is not a valid token | A `test_me_with_a_junk_token_fails` |
| Expired access token | A `test_me_with_an_expired_token_fails` |
| Refresh token used as an access token | A `test_me_with_a_refresh_token_fails` |
| User became inactive (`/me`) | A `test_me_for_an_inactive_user_fails` |
| User was deleted | A `test_me_for_a_deleted_user_fails` |
| Successful refresh | A `test_refresh_uses_the_cookie_and_rotates_it` |
| Expired access token in the header | A `test_refresh_works_with_an_expired_access_token` |
| Request body is ignored | A `test_refresh_ignores_the_request_body` |
| No cookie | A `test_refresh_without_a_cookie_fails` |
| Already-rotated token | A `test_old_refresh_token_is_rejected_after_rotation` |
| Garbage in the cookie | A `test_refresh_with_a_garbage_cookie_fails` |
| User became inactive (refresh) | A `test_refresh_for_an_inactive_user_fails` |
| Logout after login | A `test_logout_blacklists_the_token_and_clears_the_cookie` |
| Logout without a cookie | A `test_logout_without_a_cookie_still_succeeds` |
| Logout with a token that is garbage or already revoked | A `test_logout_with_a_garbage_cookie_succeeds`, `test_logout_with_an_already_blacklisted_token_succeeds` |
| Logout with an expired access token | A `test_logout_works_with_an_expired_access_token` |

### api-errors
| Scenario | Test |
|---|---|
| Not signed in | E `test_only_validation_errors_have_fields[401-no-token]`, A `test_me_needs_an_access_token` |
| Wrong HTTP method | E `test_wrong_method_returns_405` |
| Only validation errors have `fields` | E `test_only_validation_errors_have_fields` (4 cases) |
| Invalid token carries the same shape | E `test_only_validation_errors_have_fields[401-junk-token]`, A `test_me_with_a_junk_token_fails` |
| Body that is not valid JSON | E `test_malformed_json_returns_parse_error` |
| Not found raised by Django code | E `test_http404_becomes_not_found` |
| Permission denied raised by Django code | E `test_permission_denied_becomes_403` |
| Required fields missing | E `test_validation_error_lists_the_fields` |
| Error that belongs to no field | E `test_validation_error_without_a_field_goes_to_non_field_errors[django]` and `[drf]` |
| Error that belongs to a field | E `test_django_validation_error_with_a_field_keeps_the_field_name` |
| Unknown URL, GET | E `test_unknown_api_url_returns_json_404[get-/api/nope/]` |
| Unknown URL under the versioned prefix, POST | E `test_unknown_api_url_returns_json_404[post-…]` (plus PUT, PATCH, DELETE) |
| Unexpected exception in production mode | E `test_unexpected_error_is_a_generic_500` |
| Unexpected exception in debug mode | E `test_unexpected_error_in_debug_mode_reaches_django` |

### health
| Scenario | Test |
|---|---|
| Everything works | H `test_health_is_ok_when_everything_works` |
| Redis is down | H `test_health_is_503_when_redis_is_down` |
| Database is down | H `test_health_is_503_when_the_database_is_down` |
| Bad token does not matter | H `test_health_ignores_a_bad_token` |
| Wrong method | H `test_health_rejects_other_methods[post]`, `[head]` |

### rate-limiting
| Scenario | Test |
|---|---|
| Sixth attempt in a minute | A `test_login_is_throttled_after_5_tries_a_minute` |
| Correct logins count too | A `test_correct_logins_count_towards_the_limit` |
| Fifth attempt is still allowed | A `test_login_is_throttled_after_5_tries_a_minute` (401 on try 5), `test_correct_logins_count_towards_the_limit` (200 on try 5) |
| Another address is not affected | A `test_other_addresses_have_their_own_allowance` |
| Throttled response | A `test_throttled_response_says_when_to_retry` |
| Allowed request has no Retry-After | A `test_correct_logins_count_towards_the_limit` |

**Count:** the plan said 50 (11 + 39). After the gates it is **55**. The expert gate removed one test case that
compared a response with itself, and added five: refresh with an expired bearer token, PUT, PATCH and DELETE on
unknown URLs, and the DRF `ValidationError` case.

---

## What the gates found

### ① Spec gate (before any test was written): 12 findings, 11 fixed
- Two places where the spec promised more than the code does (the `DEBUG` table above).
- One planned test that would have tested the wrong thing (the cookie-jar trap).
- Missing parts: no test planned for max-age 0, "no tokens issued" or a deleted user on `/me`, and two
  requirements without a failure scenario.
- **Rejected:** "maybe SimpleJWT already fixed gap 2". We read the installed 5.5.1 source: `objects.get()` has no
  `DoesNotExist` guard, so refreshing for a deleted user still answers 500.

### ③ Expert gate (after the tests): 20 findings across two reviewers, the real ones fixed
| Finding | Why it was real |
|---|---|
| The health tests patched `_check_redis` / `_check_db` themselves (**both reviewers**) | The view's own `except` blocks never ran. Narrowing an `except` would turn 503 into 500 while the tests stayed green |
| No test reached the handler's `list → non_field_errors` branch | A Django `ValidationError` never arrives as a list; only DRF's `ValidationError("…")` does. You could delete the branch and stay green |
| Inactive or deleted user on `/me` checked only the generic code | Every auth failure gets `authentication_failed`, so the test didn't prove *which* path refused it. It now checks the message too |
| `/refresh/` with an expired access token in the header wasn't in the spec | This is exactly what React's silent refresh will send (Day 21) |
| Tests run with whatever `DJANGO_DEBUG` your `.env` has | Added to gap 9 |
| Small ones: exact `/me` dict, the rotated cookie's attributes, a regex for `Retry-After` (`"6"` must not match `"60"`), logging checked on 500, a guard in the expired-token helper | — |

The rule behind the first three: **a test is only worth something if it fails when the code it guards breaks.**

### Still open (your call, no rush)
1. `HEAD /api/health/` answers 405, and the spec now locks that in. Some load balancers and uptime monitors check
   with HEAD. Should a later small change allow it?
2. An inactive user on `/me` gets the generic `authentication_failed`. SimpleJWT has the finer code
   `user_inactive`, but our handler drops it. Should React be able to show "your account is disabled"?

---

## Expert lens

- **Mock at the boundary, not the unit.** If you patch the function under test, you're testing your patch.
  Break the I/O call (`redis.Redis.ping`) and let your own code handle the failure.
- **Import-time settings can't be tested with the `settings` fixture.** `REST_FRAMEWORK` and `REFRESH_COOKIE`
  are built from `DEBUG` when `settings.py` is imported. pytest-django later sets `settings.DEBUG = False`, but
  the dicts built from it don't change. That's why gaps 9 and 14 stay out of the spec: a spec line no test can
  prove is a wish, not a contract.
- **Fixture teardown order bites.** Our first "DB is down" test patched the real connection's `cursor`.
  pytest-django's rollback at teardown ran *before* `monkeypatch` was undone, hit the broken cursor and
  errored. The fix was to swap only the view module's `connection` name.
- **Same answer for every login failure.** A wrong password, an unknown email and an inactive user all get
  `no_active_account` with the same message. This stops *user enumeration*: an attacker can't use the login
  form to learn which emails have accounts.
- **Library codes are part of your contract now.** `token_not_valid` and `no_active_account` come from
  SimpleJWT. If an upgrade renames one, a test fails. That's intended: the test notices before the frontend
  does.

---

## Python inside Django

**`monkeypatch.setattr("core.views.connection", broken)` works because of how Python looks up names.**
`core/views.py` does `from django.db import connection`. That creates a name `connection` *inside the module
`core.views`*. When `_check_db()` runs, Python looks up `connection` in that module's globals **at call time**.
So replacing `core.views.connection` changes what the view sees, while `django.db.connection`, which the test
database uses, is left alone.

```python
from types import SimpleNamespace

broken = SimpleNamespace(cursor=_raise(OperationalError("down")))
# SimpleNamespace(a=1) is a throwaway object with attribute .a, handy for a stand-in.
# Only .cursor is needed, because that is all _check_db() touches ("duck typing").
```

**Closures in `_raise(error)`:** the inner `_fail` remembers `error` from the outer call, so
`_raise(redis.ConnectionError("down"))` gives back a function that raises that exact error whenever it's
called, with any arguments (`*args, **kwargs`).

**Why `assert token["exp"] < token["iat"]` works on a token:** `AccessToken` defines `__getitem__`, so
`token["exp"]` reads a claim the way a dict would. Python calls `__getitem__` for every `x[key]`.

---

## Problems we hit

| Problem | Cause | Fix |
|---|---|---|
| `docker compose exec web` unusable | Another project holds port 8000, so `web` can't start | `docker compose up -d db redis`, then `docker compose run --rm --no-deps -T web pytest` |
| "DB is down" test: `ERROR at teardown … OperationalError: down` | Patching `BaseDatabaseWrapper.cursor` also broke pytest-django's rollback, which runs before `monkeypatch` is undone | Patch only `core.views.connection` |
| 51 tests instead of the planned 50 | The parametrized login test re-ran the wrong-password case and compared the response with itself | Parametrize only the two cases that compare against the reference |

---

## New words

| Word | Meaning |
|---|---|
| **Baseline spec** | A spec written for code that already exists, describing what it does today |
| **Known gap** | A real bug or limit recorded in the design, kept out of the spec's requirements |
| **User enumeration** | Learning which accounts exist from different error answers |
| **Parametrize** | Running one test with several inputs, each reported separately |
| **Monkeypatch** | Replacing an attribute for one test, undone automatically |
| **Boundary** (in testing) | The point where your code calls something outside it (Redis, the DB, the network) |
| **Import time** | When Python first runs a module's top-level code; settings built then don't follow later changes |
| **Duck typing** | "If it has `.cursor()`, it's a connection enough": Python checks behaviour, not type |

---

## Files changed today

| File | What |
|---|---|
| `openspec/specs/{auth,api-errors,health,rate-limiting}/spec.md` | New: the four baseline specs (written by the archive) |
| `openspec/changes/archive/…-add-baseline-specs/` | The change: proposal, design with Known gaps, tasks, delta specs |
| `backend/accounts/tests/test_auth.py` | +19 tests (11 → 30) and stronger old ones (auth and rate-limiting) |
| `backend/core/tests/` | New package: `test_exceptions.py` (19 cases), `test_health.py` (6) |
| `backend/core/tests.py` | Deleted (the empty `startapp` stub) |
| `CHANGELOG.md` | New |
| `docs/learn/…`, `docs/learning-log.md`, `docs/backlog.md` | Today's notes, skills map, Day 15 ✅ |

---

## Check yourself

<details>
<summary>1. A test you write for a baseline spec fails. What do you change, and why?</summary>

The **spec** (or, if the behaviour is a bug, you record a Known gap). A baseline describes what the code does
today. Changing the app would be a feature or a fix, and that needs its own change.
</details>

<details>
<summary>2. Why did patching <code>_check_redis</code> make a weak test?</summary>

The function under test was replaced, so its `try/except redis.RedisError` never ran. If someone narrowed that
`except`, the real endpoint would answer 500, but the test would still see "error" and pass. Breaking
`redis.Redis.ping` instead makes the real `except` do the work.
</details>

<details>
<summary>3. Why do the logout tests put the old refresh token back into the cookie jar?</summary>

Logout tells the client to set the cookie to `""`. Without the put-back, the next `/refresh/` sends an empty
cookie and gets 400 (gap 11). That tests the empty-cookie branch, not "the revoked token is refused".
</details>

<details>
<summary>4. Why isn't "the admin session only works in debug mode" in the auth spec?</summary>

`SessionAuthentication` is added when `settings.py` is imported, based on `DEBUG`. The `settings` fixture can't
change that afterwards, so no test can prove the promise. It stays as Known gap 14 until the production-settings
work makes it testable.
</details>

<details>
<summary>5. Why does an unknown email give exactly the same error as a wrong password?</summary>

So the login form can't be used to discover which emails have accounts (user enumeration).
</details>
