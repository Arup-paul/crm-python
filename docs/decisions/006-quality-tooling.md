# ADR 006: Quality tooling (ruff, mypy with Django stubs) and dev requirements

- **Status:** Accepted
- **Date:** 2026-11-28
- **Change:** `add-quality-gates` (our Day 16)

## Context

The ② quality gate in `CLAUDE.md` names `ruff` and `mypy`, but neither was installed, and the backend had no type
hints. The test tools (`pytest`, `pytest-django`) were in `requirements.txt`, which a production image will
install. Slice 1 starts adding services, QuerySets and serializers, so the rules should exist before that code does.

## Decision

**ruff** (lint + format), range `>=0.17,<0.18` (0.17.6 today).
- One tool and one config (`backend/pyproject.toml`) instead of flake8 + isort + black. It's fast enough to run
  on every save.
- Rules: `E`, `W`, `F`, `I`, `UP`, `B`, `C4`, `SIM`, `DJ`. `line-length = 120`. Migrations are excluded
  (`force-exclude = true`, so they stay excluded even when named on the command line).
- The narrowest range of all our packages, because a new ruff minor can add rules and change the format. Upgrading
  is a deliberate change.
- *Rejected:* black + flake8 + isort (three tools, three configs, slower) and pylint (slow, noisy).

**mypy through the Django stubs.** `django-stubs[compatible-mypy]>=5.2,<5.3` (5.2.9) and
`djangorestframework-stubs[compatible-mypy]>=3.16,<3.17` (3.16.9). mypy itself is 1.19.1, chosen by the extras.
- The stubs' mypy plugins understand what Django builds at runtime (managers, field types, `settings`). Without
  them, the ORM is `Any`.
- **django-stubs follows Django's version numbers**: 5.2.x is for Django 5.2, and 6.x types the code against
  Django 6.x APIs. So we pin the series that matches `Django>=5.2,<5.3`.
- drf-stubs 3.17 and newer need django-stubs 6, so drf-stubs stays on 3.16 while DRF is 3.18. This is a known lag:
  an API newer than 3.16 may type as `Any`. It's re-checked whenever Django is upgraded.
- **mypy is not listed separately.** The `compatible-mypy` extras choose a version the plugins support, so a
  separate pin can't conflict with them.
- Settings: `disallow_untyped_defs` for application code, `ignore-without-code` (a bare `# type: ignore` is an error), tests checked without needing annotations,
  migrations ignored. Not `--strict` yet.
- *Rejected:* pyright (no Django plugin), `--strict` now (much `Any` noise from DRF for little gain), and
  django-stubs 6.x (the wrong Django version).

**`backend/requirements-dev.txt`.** It starts with `-r requirements.txt`, then adds the test and quality tools.
- `requirements.txt` keeps only what the app needs to run.
- The Dockerfile takes `ARG REQUIREMENTS=requirements.txt`, so the **default is runtime only**: a plain `docker build`
  can never ship test tools by accident. `docker-compose.yml` opts the dev image in with
  `REQUIREMENTS: requirements-dev.txt`. (First written the other way round; the expert gate turned it around.)
- `django-stubs-ext`, which django-stubs pulls in, is pinned to the same `5.2` series; unpinned it resolved to 6.x.
- *Rejected:* optional dependencies in `pyproject.toml` (the backend isn't an installable package) and lock-file
  tools such as uv or pip-tools (a new tool, for a later ADR).

## Consequences

- Every new application function must have type hints, or `mypy .` fails.
- The image must be rebuilt after a requirements change (`docker compose build web`).
- mypy imports `config.settings`, so it needs Django's environment variables (present in the container, and set in
  CI from Day 17).
- Django and the stubs move together: upgrading Django to 6.x means moving to django-stubs 6.x and a newer
  drf-stubs in the same change.
