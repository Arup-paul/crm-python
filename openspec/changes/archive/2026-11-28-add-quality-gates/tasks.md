# Tasks

> Run commands as `docker compose run --rm --no-deps -T web …` after `docker compose up -d db redis` (another
> project holds port 8000). Baseline: **55 passed**. After every task that touches Python, the 55 tests must still
> pass. A failing test means the task changed behaviour: fix the code, not the test.

## 1. Dependencies and ADR

- [x] 1.1 Write `docs/decisions/006-quality-tooling.md` (Status, Date, Context, Decision, Consequences, as in ADR 005): ruff, mypy through django-stubs 5.2 + djangorestframework-stubs 3.16 (and why not 6.x / 3.18), no separate `mypy` pin, the `requirements-dev.txt` split. Verify: every new package is named with its range, its resolved version and the rejected alternative.
- [x] 1.2 Create `backend/requirements-dev.txt` (`-r requirements.txt`, `pytest`, `pytest-django`, `ruff>=0.17,<0.18`, `django-stubs[compatible-mypy]>=5.2,<5.3`, `djangorestframework-stubs[compatible-mypy]>=3.16,<3.17`); remove `pytest` and `pytest-django` from `backend/requirements.txt`; in `backend/Dockerfile` add `ARG REQUIREMENTS=requirements-dev.txt`, copy both files and install `${REQUIREMENTS}`; add `.ruff_cache/` and `.mypy_cache/` to `.gitignore` and `backend/.dockerignore`. Verify: `docker compose build web` succeeds; `docker compose run --rm --no-deps -T web sh -c "ruff --version; mypy --version; pip show django-stubs | grep Version; pytest -q | tail -1"` prints ruff 0.17.x, mypy 1.19.x, django-stubs 5.2.x and 55 passed.

## 2. ruff

- [x] 2.1 Create `backend/pyproject.toml` with `[tool.ruff]` (`line-length = 120`, `target-version = "py312"`, `extend-exclude = ["**/migrations/**"]`, `force-exclude = true`) and `[tool.ruff.lint] select = ["E", "W", "F", "I", "UP", "B", "C4", "SIM", "DJ"]`. Verify: `ruff check .` runs and lists the violations (write the count in the day note).
- [x] 2.2 Run `ruff check --fix .`, then fix the rest by hand (a `# noqa: CODE` only with a reason, never a bare `noqa`). Verify: `ruff check .` prints "All checks passed!" and pytest reports 55 passed.
- [x] 2.3 Run `ruff format .`. Verify: `ruff format --check .` passes, `git diff -w --stat` shows layout-only changes (biggest in `config/settings.py`), and pytest reports 55 passed.

## 3. mypy and type hints

- [x] 3.1 Add `[tool.mypy]`, the two overrides and `[tool.django-stubs]` to `backend/pyproject.toml` (design.md, Decision 2). Verify: `mypy .` runs (the plugin loads `config.settings`) and lists the errors (write the count in the day note).
- [x] 3.2 Type `core/`: `models.py` (base models, managers, `save`/`delete` overrides), `views.py` (`Request` → `Response`, helpers `-> str`), `exceptions.py` (`Exception, dict[str, Any] -> Response | None`). Verify: `mypy .` reports no errors in `core/*.py` outside `tests/`.
- [x] 3.3 Type `accounts/`: `managers.py` (`BaseUserManager["User"]`, `TYPE_CHECKING` import), `models.py`, `admin.py` (no `ModelAdmin[...]` subscripting), `api/views.py`, `api/serializers.py`, `api/urls.py`. Verify: `mypy .` reports no errors in `accounts/` outside `tests/`.
- [x] 3.4 Type `config/` (`urls.py`, settings where mypy asks) and `manage.py` (`def main() -> None`), and fix what mypy reports in the tests and `conftest.py` (type errors only, no annotations needed). Verify: `mypy .` prints "Success: no issues found", pytest reports 55 passed, `makemigrations --check --dry-run` prints "No changes detected".

## 4. Docs

- [x] 4.1 Update `CLAUDE.md`: the commands table lists the 7 checks from design.md, Decision 5 (with the `run --rm --no-deps` form, the `-e DJANGO_DEBUG=False` pytest run, and "rebuild `web` after a requirements change"); Workflow step 4 no longer says backend tools are "not set up yet". Verify: each command in the table runs as written.

## 5. Quality gate (②)

- [x] 5.1 Run pytest with `DJANGO_DEBUG=False`: `docker compose run --rm --no-deps -T -e DJANGO_DEBUG=False web pytest -q`. Verify: 55 passed; if a test fails only here, fix the test or record a gap, and write it in the day note.
- [x] 5.2 Run the 7 checks from `CLAUDE.md` in order. Verify: each exits 0 ("Clean code passes every check"); write the summary lines in the day note.
- [x] 5.3 Prove each failure scenario with a temporary edit, undone right after: an unused import in `core/views.py` (lint fails, names file:line); single quotes in a line (format check fails); `def f() -> str: return 1` and an unannotated function in `core/` (mypy fails for each); an unannotated test function (mypy passes); a `ForeignKey("nope.Missing")` on a model (`manage.py check` fails with a check id); a new model field without a migration (`makemigrations --check` fails); a temporary test asserting `BrowsableAPIRenderer` is in `settings.REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"]` (passes with debug on, fails with `-e DJANGO_DEBUG=False`); an unused import and single quotes in a migration, checked both with `.` and by file name (lint and format pass). Verify: each result matches its spec scenario, and `git status` shows none of the temporary edits afterwards.
- [x] 5.4 Confirm the diff. Verify: `git status --short` lists only the files in proposal.md "Impact" plus `openspec/` and `docs/`; `git diff -w` of `core/`, `accounts/`, `config/` and `manage.py` contains only type hints, lint fixes and formatting.

## 6. Expert gate (③)

- [x] 6.1 Run `django-drf-expert` (the backend diff: type hints, lint fixes, `pyproject.toml`, requirements, Dockerfile) and `security-auditor` (the requirements split and Dockerfile; no API change) in parallel, with the change id and the diff, not our conclusions. Verify: each returns a report; real findings are fixed, and the developer sees the findings and the fixes.

## 7. Verify, archive, learn

- [x] 7.1 Run `openspec validate add-quality-gates --strict` and `/openspec-verify-change`. Verify: both pass, and each spec scenario maps to a result in 5.2 or 5.3.
- [x] 7.2 Run `/openspec-archive-change` and add a `CHANGELOG.md` entry. Verify: `openspec list --specs` shows `quality-checks`.
- [x] 7.3 Write `docs/learn/day-16-quality-gates.md` (with "Expert lens" and "Python inside Django": type hints, generics, `TYPE_CHECKING`, how the mypy plugin sees `objects`); update `docs/learn/skills-map.md`, `docs/learn/README.md`, `docs/learning-log.md`; mark Day 16 ✅ in `docs/backlog.md`. Verify: the links resolve.

## Workflow follow-up

- Commit `day 16: quality gates` only when the developer says so.
