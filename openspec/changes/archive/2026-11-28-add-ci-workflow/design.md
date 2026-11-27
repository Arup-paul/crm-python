# Design

## Context

- Day 16 defined the backend gate: 7 checks, in the order listed in `CLAUDE.md` (spec `quality-checks`).
  `backend/requirements-dev.txt` installs every tool they need.
- `settings.py` reads `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DB_NAME/USER/PASSWORD/HOST/PORT`,
  `REDIS_URL` and `REDIS_CACHE_URL` from the environment, and fails with `KeyError` if a required one is missing.
  mypy's plugin imports the settings too, so it needs the same variables.
- The image is `python:3.12-slim`. Compose runs Postgres `17-alpine` and Redis `7-alpine`.
- The repo `github.com/Arup-paul/crm-python` is **public**, so the Actions REST API (runs, jobs, steps) can be read
  without a token. Job **logs** need a token, so the developer reads those in the browser. `gh` is not installed.
- Current actions: `actions/checkout` v7.0.1 = `3d3c42e5aac5ba805825da76410c181273ba90b1`, and `actions/setup-python`
  v7.1.0 = `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`. Both are lightweight tags, so the SHA is the commit.
- Claude Code hooks: `hooks.PostToolUse[]` → `{matcher, hooks: [{type: "command", command, timeout}]}`. The command
  gets the tool call as JSON on stdin (`tool_input.file_path`, an absolute **host** path). `$CLAUDE_PROJECT_DIR` is the
  repo root. Hooks load at session start. **Nobody sees a hook's stderr when it exits 0** (only `--debug` does). To tell
  the agent something, a PostToolUse hook prints JSON with `hookSpecificOutput.additionalContext` on stdout.
- The host has Python 3.12.3 with PyYAML 6.0.1 (checked).
- Compose mounts `./backend` at `/app`, so a host path `<root>/backend/core/views.py` is `/app/core/views.py` (or
  `core/views.py` from the working directory `/app`) inside the container.

## Goals / Non-Goals

**Goals:**
- One `backend` job that runs exactly the `quality-checks` list, green on a clean push and red on a bad one.
- The trial proves the PR trigger and a real failure, without a red commit ever landing on `main`.
- A hook that formats the agent's Python edits and can never get in the agent's way.

**Non-Goals:**
- Frontend job, `concurrency`, branch protection, security scans, an image build in CI.
- Making CI faster than "a few minutes". Caching pip is enough for now.

## Concepts

| Concept | What it is | Why it's the idiomatic choice | The shortcut it replaces |
|---|---|---|---|
| **Workflow / job / step** | A YAML file in `.github/workflows/`. A *job* runs on a fresh VM, and its *steps* run in order; one failing step stops the job | The repo describes its own checks, versioned with the code | "Run the tests before you push" |
| **Triggers** (`on: push`, `pull_request`) | Events that start the workflow | `push` checks every branch; `pull_request` checks the code a PR would merge | Checking only after merging |
| **Service containers** | Side containers (Postgres, Redis) that GitHub starts for the job, reachable on `localhost:<port>` | The same services as compose, fresh for each run | A shared test database |
| **`permissions:`** | What the job's automatic `GITHUB_TOKEN` may do | Least privilege: a compromised step can't push or change settings | The default, wider token |
| **Pinning by SHA** | `uses: actions/checkout@<40-char sha> # v7.0.1` | A tag can be moved to new code; a commit SHA can't | `@v7`, which runs whatever v7 points at today |
| **`setup-python` with `cache: pip`** | Restores pip's download cache, keyed on a hash of the requirements files | A fast install, invalidated automatically when the requirements change | Downloading every package on every run |
| **`PostToolUse` hook** | A command the harness runs after a tool call | A *lock* the harness enforces (Day 14), not an instruction the model may forget | "Remember to run ruff format" |

## Decisions

### 1. CI uses the runner's Python, not our image
- `actions/setup-python` with `python-version: "3.12"` (the Dockerfile has `python:3.12-slim`, and each file has a comment
  naming the other) and `cache: pip` with `cache-dependency-path: backend/requirements*.txt`. Then
  `pip install -r requirements-dev.txt`.
- *Alternative:* `docker compose build` + `run` in CI. It matches dev exactly, but it's slower (an image build every
  push) and needs a `.env` in CI. Rejected for now; the security slice adds an image build and scan anyway.

### 2. The workflow file
```yaml
name: CI
on:
  push:                       # every branch
  pull_request:
    branches: [main]
permissions:
  contents: read
jobs:
  backend:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    services:
      postgres:
        image: postgres:17-alpine
        env: {POSTGRES_DB: crm_ci, POSTGRES_USER: crm_ci, POSTGRES_PASSWORD: ci-not-a-secret}
        ports: ["5432:5432"]
        options: >-
          --health-cmd "pg_isready -U crm_ci -d crm_ci" --health-interval 5s --health-timeout 5s --health-retries 10
      redis:
        image: redis:7-alpine
        ports: ["6379:6379"]
        options: >-
          --health-cmd "redis-cli ping" --health-interval 5s --health-timeout 3s --health-retries 10
    env:                      # throwaway values: nothing here is a secret
      DJANGO_SECRET_KEY: ci-not-a-secret
      DJANGO_DEBUG: "True"
      DJANGO_ALLOWED_HOSTS: localhost
      DB_NAME: crm_ci
      DB_USER: crm_ci
      DB_PASSWORD: ci-not-a-secret
      DB_HOST: localhost      # services are on localhost from the runner, not "db"
      DB_PORT: "5432"
      REDIS_URL: redis://localhost:6379/0
      REDIS_CACHE_URL: redis://localhost:6379/1
    defaults:
      run:
        working-directory: backend
    steps:
      - checkout (pinned by SHA, `with: {persist-credentials: false}`) and setup-python (pinned by SHA), then pip install
      - ruff check .
      - ruff format --check .
      - mypy .
      - python manage.py check
      - python manage.py makemigrations --check --dry-run
      - pytest                                   # name: "pytest (DJANGO_DEBUG=True)"
      - pytest, with step env DJANGO_DEBUG: "False"  # name: "pytest (DJANGO_DEBUG=False)"
```
- **`persist-credentials: false`**: by default checkout leaves the job token in `.git/config`, readable by every later
  step (pip install hooks, our tests). No step needs git credentials, so it isn't stored.
- **Step names match `CLAUDE.md`**, so the failing step's name tells you which local command to run.
- **The Postgres user** that the image creates is a superuser, so pytest can create its `test_crm_ci` database.
  `--reuse-db` (from `pytest.ini`) is harmless here, because the database is new on every run.
- **Duplicate runs:** a push to a branch with an open PR starts both a `push` and a `pull_request` run. That's accepted
  for now; `concurrency` comes with the frontend job.

### 3. The format hook
`.claude/settings.json`:
```json
"hooks": { "PostToolUse": [ { "matcher": "Edit|Write|MultiEdit",
  "hooks": [ { "type": "command", "command": "\"${CLAUDE_PROJECT_DIR}\"/.claude/hooks/ruff-format.sh", "timeout": 30 } ] } ] }
```
`.claude/hooks/ruff-format.sh` (bash, executable):
1. It reads `tool_input.file_path` from stdin with `python3 -c` (standard-library `json` only; the host has no `jq`).
   In the same call it **normalises** the path with `os.path.realpath`, so `backend/../x.py` can't pass the prefix
   check. If it can't parse the input, it reports and exits 0. The hook runs on the host, outside Docker, so this is
   the **one exception to "never the host Python"** (the same goes for the YAML check in task 2.1).
2. It continues only if the real path is under `"$CLAUDE_PROJECT_DIR"/backend/`, ends in `.py`, and isn't under
   `migrations/`. Otherwise it exits 0 silently.
3. It turns the host path into a container path by stripping `"$CLAUDE_PROJECT_DIR"/backend/` (giving
   `core/views.py`, which is relative to the container's `/app`).
4. It checks for `web` with `docker compose --project-directory "$CLAUDE_PROJECT_DIR" ps --status running --quiet web`.
   If that prints an id, it runs `… exec -T web ruff format -- "$rel"`; otherwise `… run --rm --no-deps
   --pull never -T web ruff format -- "$rel"`. The `--` stops a file named `-x.py` from being read as an
   option, and `--pull never` stops a missing image from triggering a long build or pull. No `--quiet`: it would also hide the error message the agent needs (found while testing).
5. On any failure it prints, on **stdout**,
   `{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"ruff-format hook: <rel> was not formatted (<reason>)."}}`.
   The JSON is built with `python3 -c "import json…"`, never by joining strings, because the file name goes inside it.
   The same line also goes to stderr for `--debug`. **It always exits 0.**
- **Format only, not `ruff check --fix`.** An autofix in the middle of a multi-step edit could delete an import
  that the next edit is about to use.
- **Cost:** about 1–2 s per Python edit (`run --rm`). Acceptable; if not, the hook can be removed without losing
  anything CI checks.

### 4. Reading CI results without `gh`
- `curl -s https://api.github.com/repos/Arup-paul/crm-python/actions/runs?branch=ci-trial` gives the runs.
  `…/actions/runs/<id>/jobs` gives each step's `name` and `conclusion`. No token is needed for a public repo, and the
  rate limit is 60 per hour, which is plenty.
- Logs likely need a token, so the developer reads the failing test's name in the browser. The spec's "which check
  failed" is the step name, readable through the API.
- **No allow rule for reading the API** (changed at the expert gate). Each read asks the developer, and the agent reads
  only `status`, `conclusion` and step names, never titles or commit messages, which strangers can write in a public
  repo (prompt injection). `WebFetch(domain:api.github.com)` was in the plan and was dropped, because it allowed any
  path on the API. `curl` stays un-allowed too: a `*` in a Bash rule also matches extra URLs, `-d @.env` and
  `-o file`, so a curl rule that looks read-only could send `.env` anywhere without a prompt (spec-gate finding).
  The developer can use the same URLs in the browser, or `curl -s "<url>"` with the URL **quoted** (`?` and `&` are
  special in the shell).

### 5. Checking CI without a trial branch (developer's decision)
- The plan first had a throwaway `ci-trial` branch with a draft PR and a red test. The developer chose **not to push
  before the day-end commit**, which is a fair call: pushing isn't deploying, but it's still putting work on GitHub.
- So today: the workflow is checked from the file (task 2.1 and 5.2), and the red-test behaviour is re-proven locally.
  The first real run is the day-end push to `main`, and it gets read and reported then.
- Trade-off: if the first run is red, `main` gets one red commit, and a small follow-up change fixes it. "A pull
  request is checked" is first confirmed on a real PR, from Day 18 on.

## Permissions and error cases

- **CI token:** `contents: read` only; no `secrets.` used. A fork's PR gets a read-only token and no secrets anyway.
- **Hook:** it runs only on the path of a file the agent itself just wrote, inside the existing container as the
  non-root `app` user. The path is passed as one quoted argument, never through `eval` or a shell string, so a file
  name with spaces or `;` can't run anything. Failures are printed and ignored.
- **Allow list = exact gate commands, no wildcards** (expert-gate finding). The container gets the real `.env` values
  (`env_file`), so `ruff:*` would allow `ruff check /proc/self/environ`, which prints every secret: the reviewer proved it
  with a dummy file. `pytest:*` would allow `--basetemp=/app`, which deletes `backend/`. Every ruff, mypy, pytest and
  `manage.py` rule (Day 14's too) is now an exact command. Deny rules cover `*/proc/*environ*`, `--basetemp`,
  `--junit-xml`, `--output-file` and `--unsafe-fixes`. Lock-in check: no such allow entry ends in `:*` or ` *`.
- **Project hooks run on the host as the developer.** Whoever can change `.claude/` in a branch you check out runs code
  in your next session. Today it's a one-person repo; with collaborators, add CODEOWNERS for `/.claude/` and `/.github/`.

## Data model and migrations

None.

## Risks / Trade-offs

- **[CI green locally but red on GitHub]** → For example, a missing env variable or the service host. The step names
  point at the exact local command. Fix the workflow, not the code, unless the code really is wrong.
- **[Python drift]** → Cross-referencing comments; a later image build in CI removes it.
- **[A moved or deleted pinned action]** → A SHA keeps working as long as the commit exists. Upgrades are deliberate
  changes (Dependabot from TASK-PLAN Day 126).
- **[The hook can't be tested live in this session]** → It loads at the next start. Today it's tested by piping the
  exact JSON the harness sends. The first edit of the next session confirms it live (a follow-up, not a task).
- **[Trial pushes add commits to GitHub]** → Only on `ci-trial`, which is deleted afterwards. The runs stay in the
  Actions history; that's harmless.

## Open questions

None that change what gets built.
