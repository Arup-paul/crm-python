# Proposal

**Serves:** PRD-00 (engineering foundation: every change is checked before it lands).
**Backlog row:** Our Day 17, `add-ci-workflow`. It was split out of Day 16 at its spec gate. TASK-PLAN reference:
Day 124 (CI backend job), trimmed.

## Why

Day 16 made the backend gate real: 7 checks, each one command (spec `quality-checks`). They still run only when
someone remembers to run them, on one machine, with that machine's `.env`. A push to GitHub is checked by
nobody. And every file the agent edits still has to be formatted by a separate step, which can be forgotten.

## What Changes

- **GitHub Actions CI** (`.github/workflows/ci.yml`). On every push, and on every pull request into `main`, a
  `backend` job runs the 7 `quality-checks` in the same order as `CLAUDE.md`:
  - It runs against fresh PostgreSQL 17 and Redis 7 service containers, with throwaway settings written in the file.
  - Its token is read-only.
  - The actions are pinned to commit SHAs.
- **A Claude Code `PostToolUse` hook** (`.claude/hooks/ruff-format.sh`, registered in `.claude/settings.json`).
  After the agent writes or edits a `backend/**/*.py` file (migrations excluded), it runs `ruff format` on that
  file inside the dev container. It never blocks the agent.
- **Allow list** in `.claude/settings.json`: the `run --rm --no-deps` forms of the gate commands, and
  `WebFetch(domain:api.github.com)` to read this repo's Actions runs (GET only). `curl` stays un-allowed: a `*` in a
  Bash rule also matches extra URLs, `-d @file` and `-o`, so a "read-only" curl rule could send `.env` anywhere
  without asking.
- **`CLAUDE.md`**: CI runs the gate on every push; how to read a run.

## Capabilities

### New Capabilities
- `continuous-integration`: which automatic checks run on a push or pull request, against what environment, with
  what access, and how a failure shows. Later changes add the frontend job, security scans and branch rules here.
- `agent-guardrails`: what the harness does automatically around the agent's own edits, as opposed to the
  instructions it is asked to follow. The first one is formatting edited Python files. Later hooks join it.

### Modified Capabilities
<!-- None. quality-checks stays the source of the list of checks; CI runs that list and adds no new check. -->

## Out of scope

- The frontend job, `concurrency` (cancelling outdated runs), branch protection and a PR template (Day 18 on and
  TASK-PLAN Day 125).
- Security scans (`pip-audit`, Trivy) and Dependabot (TASK-PLAN Day 126).
- Building our Docker image in CI (design.md, Decision 1).
- A `ruff check --fix` hook. The hook only formats (design.md, Decision 3).
- Installing `gh` on this machine. Runs are read through the public GitHub API, and the developer opens the trial
  pull request in the browser.

## Impact

- New: `.github/workflows/ci.yml`, `.claude/hooks/ruff-format.sh`.
- Changed: `.claude/settings.json` (hook and allow list), `CLAUDE.md`.
- No backend code, no migrations, no dependencies (the CI installs the existing `requirements-dev.txt`).
- No trial pushes (the developer's decision). CI first runs on the day-end push to `main`; the result is read and
  reported then.
- The hook takes effect at the **next** session start (hooks load at start, like agents on Day 14).
