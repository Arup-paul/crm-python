# Day 16 — Quality gates: ruff, mypy & type hints

## Today in one minute

- **ruff** now lints and formats the backend. **mypy** with the Django stubs type-checks it. Both are configured in
  one file, `backend/pyproject.toml`.
- The existing code got its **type hints**: 29 mypy errors at the start, "Success: no issues found in 31 source
  files" at the end. That closes Known gap 10 from Day 15.
- Test tools moved to **`requirements-dev.txt`**. A plain `docker build` installs only what the app needs to run.
- `CLAUDE.md` now lists the **backend gate: 7 checks in a fixed order**. Day 17's CI will run the same list.
- **The change was split at the spec gate**: it had 22 tasks, too big for one day. CI and the format hook moved to
  Day 17, and every later backlog row moved one day.
- No API behaviour changed: **55 passed**, with `DJANGO_DEBUG=True` and with `False`.

---

## The big picture

```
 you / the agent write code
          │
          ▼
  ruff check   → likely bugs (unused import, mutable default, …)
  ruff format  → one layout, so diffs show only real changes
  mypy         → do the types fit? (needs the Django plugin to understand the ORM)
  manage.py check / makemigrations --check
  pytest  (DJANGO_DEBUG=True)  +  pytest (DJANGO_DEBUG=False)
          │
          ▼
   all 7 exit 0 → the change may land          (Day 17: CI runs this on every push)
```

> **Think of it like a spell checker, a grammar checker and a proof-reader.** ruff is the spell checker: fast,
> mechanical, catches typos. mypy is the grammar checker: does this sentence fit together? The tests are the
> proof-reader, who checks that the text says the right thing. Each catches what the others miss.

---

## Part 1 — ruff: linter and formatter in one

`backend/pyproject.toml`:
```toml
[tool.ruff]
line-length = 120
target-version = "py312"
extend-exclude = ["**/migrations/**"]
force-exclude = true      # still skip migrations when a file is named on the command line

[tool.ruff.lint]
select = ["E", "W", "F", "I", "UP", "B", "C4", "SIM", "DJ"]
```

- A **linter** finds code that is probably wrong. A **formatter** only changes layout. ruff does both.
- **First run: 5 violations.** 3 were fixed automatically (unused `render` and `admin` imports, import order in
  `settings.py`). Then `ruff format` reformatted 11 files, mostly `settings.py`, which still had `startproject`'s
  single quotes.

### The two violations fixed by hand, and why they're interesting

**SIM105** turned this:
```python
try:
    RefreshToken(token).blacklist()
except TokenError:
    pass
```
into
```python
with contextlib.suppress(TokenError):   # "this error is expected; ignore it"
    RefreshToken(token).blacklist()
```
`suppress` is a **context manager**. Its `__exit__` swallows that one exception type and lets every other error
through. It does the same as before, but says the intent in one line.

**DJ012 was a false positive, and obeying it would have caused a bug.** Ruff wanted `all_objects` above `objects`:
```python
objects = ActiveManager()        # first declared = Django's DEFAULT manager
all_objects = models.Manager()   # noqa: DJ012 - a manager, not a field; it must stay second
```
Django uses the *first* manager as the default, which admin and related lookups use. Swapping the two would have
made archived rows show up everywhere. **A lint rule is advice, not law.** When you ignore one, use the exact code
and write the reason.

---

## Part 2 — mypy and the Django plugin

```toml
[tool.mypy]
plugins = ["mypy_django_plugin.main", "mypy_drf_plugin.main"]
disallow_untyped_defs = true                   # every app function needs hints
enable_error_code = ["ignore-without-code"]    # "# type: ignore" must name the error
[[tool.mypy.overrides]]
module = ["*.tests.*", "conftest"]
disallow_untyped_defs = false                  # tests: checked, but no hints needed
[tool.django-stubs]
django_settings_module = "config.settings"     # the plugin imports your real settings
```

**Why a plugin?** Django builds a lot when a class is *created*: `User.objects` and the field types come from
metaclass magic. Plain mypy reads only the source text, so it sees none of that. The plugin runs that part of
Django's logic statically.

### Picking the stub versions (a spec-gate finding)
`django-stubs` **follows Django's version numbers**. 6.x types your code against Django 6.1, so for Django 5.2 the
right series is 5.2. pip resolved: **django-stubs 5.2.9, djangorestframework-stubs 3.16.9, mypy 1.19.1**.
`mypy` isn't listed on its own: the `[compatible-mypy]` extras pick a version the plugins support.

### What typing the code found (29 → 0)

| mypy said | What it meant | Fix |
|---|---|---|
| `"Exception" has no attribute "detail"` | After `drf_exception_handler` answers, *we* know `exc` is an `APIException`, but nothing in the code said so | `if response is None or not isinstance(exc, APIException):`. The `isinstance` **narrows** the type, and it can never change the result |
| `Item "None" of "Response \| None" has no attribute "status_code"` (tests) | The new return type `Response \| None` is honest: in debug mode the handler returns `None` | A `handle(exc)` test helper that does `assert response is not None` once |
| `"_T" has no attribute "set_password"` | `BaseUserManager` didn't know which model it manages | `class UserManager(BaseUserManager["User"])` |
| `Argument 1 of "get_by_natural_key" is incompatible with supertype` | **Liskov**: a subclass must accept everything the parent accepts (`str \| None`), so it can't narrow to `str` | Accept `str \| None`. `None` now raises `DoesNotExist`, the day's **only runtime change**, on a path no caller uses |
| `Argument 1 to "RefreshToken" has incompatible type "str"` | **SimpleJWT's own hint is wrong**: it says `Token \| None`, but it decodes a string | `# type: ignore[arg-type]`, with the reason |
| `"object" has no attribute "total_seconds"` (settings) | `{"a": 1, "b": "x"}` is inferred as `dict[str, object]` | `SIMPLE_JWT: dict[str, Any]`, `REFRESH_COOKIE: dict[str, Any]` |
| `username = None` / `objects = UserManager()` | Our custom user *deliberately* breaks `AbstractUser`'s contract (no username, an email-based manager) | `# type: ignore[assignment]` with the reason: the honest answer when you really differ from the base |

**The lesson:** most errors were "missing hint". The interesting ones showed **assumptions that were only in our
heads**: "this is surely an APIException", "this is never None". Type hints force you to write them down.

---

## Part 3 — dev vs runtime requirements

```
requirements.txt        Django, psycopg, DRF, SimpleJWT, redis        ← what the app needs to run
requirements-dev.txt    -r requirements.txt + pytest, ruff, stubs    ← what developers need to check it
```
- `Dockerfile`: `ARG REQUIREMENTS=requirements.txt`, so **the default is runtime only**.
  `docker-compose.yml` passes `REQUIREMENTS: requirements-dev.txt` for the dev image.
- The first version did it the other way round. **Both reviewers flagged it**: a production build that forgot the
  flag would have shipped pytest and mypy. Now a plain `docker build` image fails `import pytest`, which was checked.

---

## Scenario → proof table (spec `quality-checks`)

Each failure was shown with a temporary edit and removed right after.

| Scenario | Proof | Result |
|---|---|---|
| Clean code passes every check | the 7 checks (5.2) | all exit 0 |
| Lint violation | `import os` in a temp file | exit 1, `F401` with file:line |
| Unformatted file | `X = 'a'` | exit 1, "1 file would be reformatted" |
| Wrong return type | `def f() -> str: return 1` | exit 1, `[return-value]` at file:2 |
| System check error | `ForeignKey("nope.Missing")` on a temp model | exit 1, `fields.E300` |
| Missing migration | a new `nickname` field on `User` | exit 1, "Migrations for 'accounts'" |
| Test fails only with the production setting | a test asserting the browsable API renderer is on | passes with `True`, exit 1 with `False` |
| Missing annotations | `def g(x): return x` in `core/` | exit 1, `[no-untyped-def]` |
| Missing annotations in a test are allowed | an unannotated `test_tmp()` | exit 0 |
| Migration with a violation | `import os` + `'a'` in `accounts/migrations/` | lint and format exit 0, also when named by file |
| Same violation outside migrations | the same file in `accounts/` | exit 1 |

---

## What the reviewers found

**① Spec gate:**
- The change was too big for one day, so it was split.
- The stub versions were backwards (6.x is for Django 6).
- The hook would have passed the host path into the container (moved to Day 17).
- Three scenarios had no proof planned.
- The tool caches would have shown up in git.
- `force-exclude`.
- `manage.py` needed types.

**③ Expert gate** (both said OK):
- The Dockerfile default (fixed).
- `.env.*` not ignored (fixed).
- `django-stubs-ext` unpinned, resolving to 6.x (fixed).
- Bare `# type: ignore` not forbidden (fixed).
- `get_serializer -> Any` was too loose (now `BaseSerializer[Any]`).
- The one runtime change wasn't documented (fixed).
- **For Day 25:** check that `Contact.objects` types as `ActiveManager[Contact]`.
- **Deferred:** a lock file with hashes (its own ADR).

**Two mistakes of mine, both caught:**
- A regex rewrote the line *inside* the new `handle()` helper, so it called itself (`RecursionError`, 6 tests red).
- A backup refused to copy the second `models.py` over the first, so I removed the temp line by hand and checked
  the file.

Lesson: a careful tool run plus a check afterwards beats a clever one-liner.

---

## Expert lens

- **Narrowing is how the type checker follows your logic.** `isinstance`, `is None` / `is not None`, and
  `assert x is not None` all tell mypy "past this line, the type is smaller". Write narrowing where *you* already
  reasoned it, and both mypy and the next reader get it for free.
- **Liskov substitution in one sentence:** anywhere the parent works, the child must work too. So an override may
  accept *more* than the parent (wider parameters) and return *less* (a narrower return type), never the reverse.
- **`# type: ignore[code]` is fine when you're right and the types are wrong**: a library's bad hint, or a
  deliberate break from a base class. Always name the code and the reason. A bare ignore hides every error on its
  line, which is why `ignore-without-code` is on.
- **Some hints run at import time.** `class UserManager(BaseUserManager["User"])` executes the subscript when the
  module loads. It only works because Django gave `BaseManager` and `QuerySet` a `__class_getitem__`.
  `ModelAdmin[User]` would crash, so we don't subscript it.
- **Pin the tool that changes its output.** A new ruff minor can reformat files or add rules, so it gets the
  narrowest range. Upgrading it should be its own small change.

---

## Python inside Django

**PEP 695 generics (Python 3.12):**
```python
class ActiveManager[M: models.Model](models.Manager[M]):
    def get_queryset(self) -> models.QuerySet[M]:
        return super().get_queryset().filter(is_active=True)
```
`[M: models.Model]` declares a **type parameter** `M`, bounded to models. It's the 3.12 spelling of
`M = TypeVar("M", bound=models.Model)` plus `Generic[M]`. `ActiveManager[Contact]` then means "a manager whose
QuerySets hold `Contact`s".

**`TYPE_CHECKING` breaks import cycles:**
```python
from typing import TYPE_CHECKING
if TYPE_CHECKING:                 # False at runtime, True for mypy
    from accounts.models import User

def archive(self, user: "User | None" = None) -> None: ...
```
`accounts` imports `core`, so `core` can't import `accounts` at runtime. The quoted annotation `"User | None"` is never
evaluated by Python; mypy reads it as text.

**How the plugin sees `User.objects`:** Django managers are **descriptors** (Day 6). `ManagerDescriptor.__get__`
returns the manager when you read it from the class, and raises when you read it from an instance. django-stubs types
`__get__` the same way, and the plugin fills in the model for each class: the static mirror of Django's runtime
`contribute_to_class`.

**`dict[str, Any]` vs `TypedDict`:** `REFRESH_COOKIE: dict[str, Any]` is the quick, honest fix. The stricter
idiom is a `TypedDict` with one typed key each (`samesite: Literal["Lax", "Strict", "None"]`). Then
`set_cookie(**REFRESH_COOKIE)` is checked key by key. That's worth doing once these settings move to their own module.

---

## Problems we hit

| Problem | Cause | Fix |
|---|---|---|
| `.dockerignore` got `media/.ruff_cache/` on one line | The file had no newline at the end, and `>>` appended straight after `media/` | Split the line; check `cat` after appending to a file you didn't write |
| `RecursionError` in 6 tests | My regex also rewrote the line *inside* `handle()` | Restored that one line; the tests found it immediately |
| `accounts/models.py` not restored after a proof | `cp a/models.py b/models.py dest/` refused the second file with the same name | Removed the one temp line by hand and verified with `grep` and `mypy` |
| `exec` commands in `CLAUDE.md` can't run today | Another project holds port 8000 | The `run --rm --no-deps` forms ran instead; they are the same commands |

---

## New words

| Word | Meaning |
|---|---|
| **Linter / formatter** | Finds likely bugs / only rewrites layout |
| **Type hint / annotation** | `x: int`, `-> str`: read by tools, ignored by Python at runtime |
| **Stub** | A `.pyi` file with only the types of a library |
| **mypy plugin** | Code that teaches mypy a library's runtime magic (Django's managers and fields) |
| **Narrowing** | A check (`isinstance`, `is None`) after which the type checker knows a smaller type |
| **Liskov substitution** | A subclass must work wherever its parent works |
| **Generic / type parameter** | `QuerySet[User]`: a type that takes another type |
| **`TYPE_CHECKING`** | A constant that is `True` only for the type checker |
| **Build arg** | A variable passed to `docker build` (`--build-arg`), with a default in the Dockerfile |
| **False positive** | A tool reports a problem that isn't one (DJ012 today) |

---

## Files changed today

| File | What |
|---|---|
| `backend/pyproject.toml` | New: ruff and mypy config |
| `backend/requirements-dev.txt` | New: test and quality tools |
| `backend/requirements.txt` | pytest moved out |
| `backend/Dockerfile`, `docker-compose.yml` | `REQUIREMENTS` build arg: runtime by default, dev in compose |
| `backend/core/*.py`, `backend/accounts/**/*.py`, `backend/config/*.py`, `backend/manage.py` | Type hints, 2 lint fixes, formatting |
| `backend/core/tests/test_exceptions.py` | The `handle()` helper |
| `.gitignore`, `backend/.dockerignore` | Tool caches, `.env.*` |
| `docs/decisions/006-quality-tooling.md` | New ADR |
| `CLAUDE.md` | The 7 gate commands |
| `openspec/specs/quality-checks/spec.md` | New spec (written by the archive) |
| `docs/backlog.md` | Day 16 split; Day 17 `add-ci-workflow`; later rows +1 |

---

## Check yourself

<details>
<summary>1. Why run pytest a second time with <code>DJANGO_DEBUG=False</code>, if pytest-django already sets <code>DEBUG = False</code>?</summary>

pytest-django changes `settings.DEBUG` at runtime, but `REST_FRAMEWORK` and `REFRESH_COOKIE` were built from
`DJANGO_DEBUG` when `settings.py` was imported. Only a new process started with `DJANGO_DEBUG=False` gets the
production renderer list, auth classes and cookie values.
</details>

<details>
<summary>2. Why django-stubs 5.2 and not the newest 6.1?</summary>

django-stubs follows Django's version numbers. 6.x describes Django 6's API, so mypy could accept code that crashes on
our Django 5.2, or reject valid 5.2 code.
</details>

<details>
<summary>3. Ruff's DJ012 told us to reorder the managers. Why didn't we?</summary>

Django uses the first manager declared as the default. Moving `all_objects` first would make archived rows appear in
admin and related lookups. The rule mistook a manager for a field. So we ignore it on that line, with the code and
the reason.
</details>

<details>
<summary>4. What does <code>isinstance(exc, APIException)</code> add to the exception handler?</summary>

Nothing at runtime (DRF only answers APIExceptions). It *narrows* the type, so mypy, and a reader, can see why
`exc.detail` is safe to use.
</details>

<details>
<summary>5. Why must <code>get_by_natural_key</code> accept <code>None</code>?</summary>

Liskov: the base method accepts `str | None`, and code that works with the parent must work with the child. An
override may widen a parameter, never narrow it.
</details>

<details>
<summary>6. Why is the Dockerfile's default <code>requirements.txt</code> and not the dev file?</summary>

So a build that forgets the flag can only ever be *smaller*: no test tools, no extra attack surface in production.
The dev image asks for the tools explicitly in `docker-compose.yml`.
</details>
