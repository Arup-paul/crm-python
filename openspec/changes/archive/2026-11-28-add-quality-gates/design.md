# Design

## Context

- The backend is about 1,300 lines of Python in `core/`, `accounts/`, `config/` and `manage.py`, with no type hints, plus 55 tests.
- The hand-written code uses a 120-character line and double quotes. `config/settings.py` still has
  `startproject`'s single quotes, and `import os` after `from pathlib`.
- `backend/requirements.txt` holds both the runtime packages and `pytest` / `pytest-django`.
- The image is `python:3.12-slim`, running as a non-root user. Compose mounts `./backend` at `/app`, so tool caches
  written inside the container land in the repo.
- Another project holds port 8000, so commands run as `docker compose run --rm --no-deps -T web …` after
  `docker compose up -d db redis`.
- `settings.py` derives `REST_FRAMEWORK` and `REFRESH_COOKIE` from `DJANGO_DEBUG` at import time (Known gap 9).
  pytest-django sets `settings.DEBUG = False` at runtime in every run, so the only way to test the production
  values is to start pytest with `DJANGO_DEBUG=False` in the environment.
- Versions resolved by `pip install --dry-run` against `Django>=5.2,<5.3`: **django-stubs 5.2.9**,
  **djangorestframework-stubs 3.16.9**, **mypy 1.19.1**, ruff 0.17.6. django-stubs follows Django's version numbers
  (6.x targets Django 6.x), and drf-stubs 3.17 and newer need django-stubs 6.

## Goals / Non-Goals

**Goals:**
- One config file (`backend/pyproject.toml`) for ruff, mypy and the stubs plugin.
- Every application function is annotated. A new unannotated function fails the type check.
- `CLAUDE.md` lists the exact commands, the same list Day 17's CI will run.

**Non-Goals:**
- `mypy --strict`. It gets turned on later, flag by flag, once the codebase has services and QuerySets worth the cost.
- CI and the format hook (Day 17).
- Any API behaviour change.

## Concepts

| Concept | What it is | Why it's the idiomatic choice | The shortcut it replaces |
|---|---|---|---|
| **Type hints** (`def f(user: User) -> str:`) | Annotations that Python ignores at runtime and tools read | They document the contract in code, and mypy proves callers keep it | Comments like `# user is a User` that nobody checks |
| **`X \| None`** (PEP 604) | "An `X`, or `None`" | 3.10+ syntax; ruff's `UP` rules rewrite `Optional[X]` to it | `Optional[X]` |
| **Generics** (`BaseUserManager["User"]`, `QuerySet[User]`) | A type that takes a type parameter | mypy knows what a manager returns, so `.first()` is `User \| None` | `Any` everywhere |
| **`TYPE_CHECKING`** | `if TYPE_CHECKING:` imports are seen only by mypy | Breaks import cycles (a manager typing its model) with no runtime cost | Imports inside functions |
| **Stubs + mypy plugin** | Type info for libraries, plus a plugin that understands Django's metaprogramming (`objects`, field types, `settings`) | Django builds managers and fields when a class is created; plain mypy can't see them | `# type: ignore` on every ORM line |
| **Linter vs formatter** | A linter finds likely bugs (unused imports, mutable defaults); a formatter only changes layout | ruff does both, fast, from one config | flake8 + isort + black, three configs |
| **`pyproject.toml`** | The standard config file for Python tools | Every tool reads it | One dotfile per tool |
| **Dev vs runtime dependencies** | What the app needs to run vs what developers need to check it | A production image shouldn't ship test tools (more size, more attack surface) | One requirements file for everything |

## Decisions

### 1. ruff for both lint and format
- **Rules:** `E`, `W`, `F` (pycodestyle, pyflakes), `I` (import order), `UP` (pyupgrade to 3.12), `B` (bugbear:
  likely bugs), `C4` (comprehensions), `SIM` (simplify) and `DJ` (Django: `null=True` on string fields, a model
  `__str__`, `__all__` or `exclude` on ModelForms). DRF serializers' `fields = "__all__"` is **not** covered by
  any ruff rule, so the expert review still checks it.
- **Settings:** `line-length = 120` (what the code already uses), `target-version = "py312"`,
  `extend-exclude = ["**/migrations/**"]` and **`force-exclude = true`**. Without that last setting, a file named
  on the command line is checked even if it is excluded, so `ruff format core/migrations/0001_initial.py`
  would reformat a migration.
- **Format:** ruff's default (black-compatible, double quotes).
- *Alternatives:* black + flake8 + isort (three tools, slower, three configs) and pylint (slow, noisy). Rejected.
- The fixes are done in steps: `ruff check --fix`, then the tests, then `ruff format`, then the tests again. That
  way any break is traced to one step. It all goes into the Day 16 commit (CLAUDE.md: one commit per day).

### 2. mypy with the django-stubs and drf-stubs plugins, not `--strict` yet
```toml
[tool.mypy]
python_version = "3.12"
plugins = ["mypy_django_plugin.main", "mypy_drf_plugin.main"]
disallow_untyped_defs = true      # every app function must be annotated
check_untyped_defs = true
warn_unused_ignores = true
warn_redundant_casts = true
strict_equality = true

[[tool.mypy.overrides]]           # tests: type-checked, but no annotations required
module = ["*.tests.*", "conftest"]
disallow_untyped_defs = false

[[tool.mypy.overrides]]
module = ["*.migrations.*"]
ignore_errors = true

[tool.django-stubs]
django_settings_module = "config.settings"
```
- The plugin imports `config.settings`, so mypy needs Django's environment variables. The container has them
  (`env_file: .env`). Without them it fails clearly with `KeyError: 'DJANGO_SECRET_KEY'`.
- **Versions:** `django-stubs[compatible-mypy]>=5.2,<5.3` matches `Django>=5.2,<5.3`.
  `djangorestframework-stubs[compatible-mypy]>=3.16,<3.17` is the newest line that accepts django-stubs 5.2. It is
  one minor version behind DRF 3.18, a known lag, recorded in ADR 006. **`mypy` is not listed on its own**: the
  `compatible-mypy` extras choose it (1.19.1 today), so the two can't conflict.
- *Alternatives:* pyright (fast, but no Django plugin, so the ORM is `Any`), `--strict` now (lots of `Any` from DRF
  internals for little gain today), and the newest django-stubs 6.x (it types the code against Django 6.1 APIs).
  All rejected.

### 3. Dev requirements in their own file
- `requirements-dev.txt` starts with `-r requirements.txt`, then lists `pytest`, `pytest-django`,
  `ruff>=0.17,<0.18` (the narrowest range, because new ruff minors add rules and change the format) and the
  two stubs packages with their extras.
- `Dockerfile`: `ARG REQUIREMENTS=requirements.txt`, copy both files, `pip install -r ${REQUIREMENTS}`. The default is
  runtime only; `docker-compose.yml` passes `REQUIREMENTS: requirements-dev.txt` for the dev image. (Changed at the
  expert gate: the first version defaulted to dev, so a forgotten build arg would have shipped test tools.)
- *Alternatives:* `[project.optional-dependencies]` (needs the backend to be an installable package) and
  uv or pip-tools lock files (a new tool, worth its own ADR later).

### 4. How the existing code gets its types
- Views: `def post(self, request: Request, *args: Any, **kwargs: Any) -> Response`. The function views in
  `core/views.py` take `request: Request`, and the helpers return `str`.
- Exception handler: `def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None`.
- Manager: `class UserManager(BaseUserManager["User"])`, with `"User"` imported under `TYPE_CHECKING`.
  Subscripting a manager works at runtime, because Django's `BaseManager` has `__class_getitem__`.
- **No runtime subscripting of `admin.ModelAdmin`, serializers or views** (`ModelAdmin[User]` raises `TypeError`
  at import unless `django_stubs_ext.monkeypatch()` runs, which would make `django-stubs-ext` a runtime
  dependency). They stay unparameterised. That's allowed, because `disallow_any_generics` is off.
- `manage.py`: `def main() -> None`.
- **The one runtime change:** mypy rejects `get_by_natural_key(self, email: str)`, because the base accepts
  `str | None` (an override may not narrow a parameter: Liskov). Accepting `None` needs a branch, so `None` now raises
  `DoesNotExist` instead of `AttributeError`. No caller passes `None` (`ModelBackend.authenticate` returns early), so
  no real path changes.
- **To check on Day 25 (first concrete soft-delete model):** `reveal_type(Contact.objects.filter())` must be
  `QuerySet[Contact]`. If the plugin doesn't bind `ActiveManager[M]` per model, annotate `objects` per model.
- `# type: ignore[code]` only with a specific code and a reason; `warn_unused_ignores` catches stale ones.

### 5. The checks, as `CLAUDE.md` will list them
Each check runs as `docker compose run --rm --no-deps -T web <cmd>`:
1. `ruff check .`
2. `ruff format --check .`
3. `mypy .`
4. `python manage.py check`
5. `python manage.py makemigrations --check --dry-run`
6. `pytest`
7. `pytest` again, with `-e DJANGO_DEBUG=False` passed to `run` (that flag goes before `web`, as an option of `run`)

The caches (`.ruff_cache/`, `.mypy_cache/`) go in `.gitignore` and `backend/.dockerignore`.

## Permissions and error cases

- No API, permission or data change.
- The error cases are the failure scenarios in the spec. Task 5.3 proves each one with a temporary edit that is
  undone right after.

## Data model and migrations

None. `makemigrations --check` must still print "No changes detected" after the type hints.

## Risks / Trade-offs

- **[A lint autofix changes behaviour]** → The tests run after each step (see Decision 1).
- **[drf-stubs 3.16 lags DRF 3.18]** → It may miss a newer API, which would type as `Any` or need an ignore.
  Re-check when django-stubs moves on with Django.
- **[`DJANGO_DEBUG=False` run fails]** → For example `ALLOWED_HOSTS` (pytest-django adds `testserver`) or the
  renderer list. If a test really depends on debug mode, that is a finding: fix the test or record a gap, never
  skip it.
- **[Big diff in `settings.py`]** → It's formatting only. Review it with `git diff -w`.

## Carried to Day 17 (`add-ci-workflow`), from this spec gate

- The hook gets the **host** path (`/var/www/html/crm-python/backend/…`), but the container sees `/app/…`. Strip
  `$CLAUDE_PROJECT_DIR/backend/` and run `docker compose --project-directory "$CLAUDE_PROJECT_DIR"`. The command
  is `"${CLAUDE_PROJECT_DIR}/.claude/hooks/ruff-format.sh"`. The test must check that the file actually changed,
  not only the exit code.
- The Postgres service needs `POSTGRES_DB/USER/PASSWORD` equal to the job's `DB_*`, with healthchecks via
  `options: --health-cmd …`.
- "A pull request is checked" needs a real PR (`gh` isn't installed: open it in the browser) or a file check.
- "No write access" is a configuration check (`permissions: contents: read`), not a runtime test.
