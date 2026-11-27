# Tasks

> Commands run as `docker compose run --rm --no-deps -T web …` after `docker compose up -d db redis`. Baseline: the 7
> checks pass, **55 passed**. No backend code changes today: if a check fails on GitHub, fix the workflow first.

## 1. Format hook

- [x] 1.1 Create `.claude/hooks/ruff-format.sh` (executable) as in design.md, Decision 3. Verify, by piping the hook's JSON into it with `CLAUDE_PROJECT_DIR` set: (a) `backend/core/views.py` with a stray `x = 'a'` line appended gets reformatted (`git diff` shows double quotes), then remove the line; (b) a path under `docs/` and one under `backend/accounts/migrations/` leave the file unchanged (`sha256sum` before and after); (c) a file with a syntax error and a non-JSON input both exit 0 and print valid JSON on stdout with `hookSpecificOutput.additionalContext` (checked with `python3 -m json.tool`); (d) a path with a space, a file named `-x.py`, and `backend/../docs/x.py` are handled safely (one argument; no option parsing; outside the backend = untouched); (e) with Docker unreachable (`DOCKER_HOST=unix:///nonexistent`) it exits 0, leaves the file unchanged (`sha256sum`) and reports as in (c).
- [x] 1.2 Add `hooks.PostToolUse` to `.claude/settings.json` (matcher `Edit|Write|MultiEdit`, the command and `"timeout": 30` from Decision 3) and the allow entries (changed at the expert gate: exact commands, no `*`, no WebFetch; see design.md "Permissions"). First plan, written out: `Bash(docker compose run --rm --no-deps -T web ruff:*)`, `Bash(docker compose run --rm --no-deps -T web mypy:*)`, `Bash(docker compose run --rm --no-deps -T web pytest:*)`, `Bash(docker compose run --rm --no-deps -T -e DJANGO_DEBUG=False web pytest:*)`, `Bash(docker compose run --rm --no-deps -T web python manage.py check:*)`, `Bash(docker compose run --rm --no-deps -T web python manage.py makemigrations --check:*)`, `Bash(docker compose exec web ruff:*)`, `Bash(docker compose exec web mypy:*)` and `WebFetch(domain:api.github.com)`. **No `curl` entry.** Verify: `python3 -m json.tool .claude/settings.json` parses; the developer is told the hook loads at the next session start.

## 2. CI workflow

- [x] 2.1 Create `.github/workflows/ci.yml` as in design.md, Decision 2: triggers, `permissions: contents: read`, `timeout-minutes: 10`, the two services with healthchecks, the throwaway `env`, `checkout` (with `persist-credentials: false`) and `setup-python` pinned to the SHAs in design.md Context, with version comments, the pip cache, and the 7 named steps. Add the cross-reference comment for the Python version (the Dockerfile already points at `ci.yml`). Verify: the YAML parses (`python3 -c "import yaml; yaml.safe_load(open(...))"`); every `uses:` has a 40-character SHA; `grep -c 'secrets\.'` is 0; the 7 step names equal the `CLAUDE.md` gate order; `git ls-remote https://github.com/actions/checkout 'refs/tags/v7.0.1*'` and `… actions/setup-python 'refs/tags/v7.1.0*'` print the pinned SHA (if a `^{}` line appears, pin that SHA instead); `persist-credentials: false` is set. (The YAML check uses the host's PyYAML: see design.md Decision 3.)
- [x] 2.2 Update `CLAUDE.md`: the gate line says CI runs it on every push and PR; add how to read a run (the Actions tab, or the API URL quoted, for example `curl -s "https://api.github.com/repos/Arup-paul/crm-python/actions/runs?branch=main&per_page=1"`). Verify: the commands in it run as written.

## 3. Quality gate (②)

- [x] 3.1 Run the 7 checks locally. Verify: each exits 0, 55 passed in both pytest runs (nothing in `backend/` changed, so this is the baseline CI must match).

## 4. Expert gate (③), before the trial, so the tested workflow is the committed one

- [x] 4.1 Run `security-auditor` on the workflow, the hook script and the settings change (no backend diff, so `django-drf-expert` is skipped), with the change id and the diff, not our conclusions. Verify: a report; real findings fixed; the developer sees the findings and the fixes.

## 5. CI checks without a trial push (developer's decision: push only at day end)

> The developer chose not to push a throwaway branch: CI runs for the first time on the day-end push to `main`. So the
> scenarios that need a real run are checked from the file today and confirmed on that push (see "Workflow follow-up").

- [x] 5.1 Undo the local `ci-trial` commit that was prepared (nothing had been pushed): `git reset --soft main`, `git switch main`, `git branch -D ci-trial`. Verify: `git log -1` is Day 16, there is no `ci-trial` branch, and today's files are still in the working tree.
- [x] 5.2 Check the CI scenarios from the file: (a) "A pull request is checked": `on.pull_request.branches == ["main"]`, and no `pull_request_target`; (b) "A failing check fails the commit": each check is its own named step, so the first failing step's name is the check that failed, and the last step sets `DJANGO_DEBUG: "False"` as a step `env`. Re-run the Day 16 proof locally (a temp test true only with debug on passes with `pytest` and fails with `-e DJANGO_DEBUG=False`), then delete it; (c) "Fresh services": the `services` and `env` blocks name no host path and no `.env`. Verify: each check prints the expected value; `git status` shows no temp test.

## 6. Verify, archive, learn

- [x] 6.1 Run `openspec validate add-ci-workflow --strict` and `/openspec-verify-change`. Verify: both pass; each scenario maps to a hook test (1.1), a file check (2.1, 5.2) or the day-end CI run (follow-up); the verify report names the three scenarios that wait for that run.
- [x] 6.2 Run `/openspec-archive-change` and add a `CHANGELOG.md` entry. Verify: `openspec list --specs` shows `continuous-integration` and `agent-guardrails`.
- [x] 6.3 Write `docs/learn/day-17-ci-workflow.md` (with "Expert lens" and "Python inside Django"); update `docs/learn/skills-map.md`, `docs/learn/README.md`, `docs/learning-log.md`; mark Day 17 ✅ in `docs/backlog.md`. Verify: the links resolve.

## Workflow follow-up

- Commit `day 17: ci workflow` only when the developer says so. **That push is CI's first real run**: read it (each read asks the developer) and confirm "A clean push passes", "Fresh services" and the 7 step names. If it is red, fix it in a small follow-up change, not by rewriting history. "A pull request is checked" is confirmed on the first real PR (from Day 18 on).
- First edit of the next session: confirm the hook live (edit a backend `.py` file badly formatted; it comes back formatted).
