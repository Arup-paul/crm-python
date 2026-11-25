# Day 14 — Review agents, MCP servers & permissions

## Today in one minute

- The **harness** got its checkers: 5 read-only **review agents** in `.claude/agents/`, so the code no longer
  depends on you alone to catch mistakes.
- Two **MCP servers** in `.mcp.json`: **Context7** (current library docs, so reviewers stop relying on memory)
  and **Playwright** (a real browser for UI checks from Day 18 on).
- **`.claude/settings.json`**: shared permission rules. Commit and push now *always* ask you; `.env` is denied.
- **OpenSpec** now runs as a standalone binary (no `nvm use` any more), with 3 more workflows:
  `/openspec-verify-change`, `/openspec-new-change`, `/openspec-continue-change`.
- **`docs/learn/skills-map.md`**: every topic so far, with an honest level and the day it comes next.
- No backend code changed. The 11 tests are untouched.

---

## The big picture

Day 12 wrote down the *rules* (CLAUDE.md, `config.yaml`). Today adds the *checkers*. The JoulesLabs post said
controlling an agent is harder than driving it. Control comes from **independent verification**: someone who
did not write the code reads it against the spec.

```
                 the agent that builds
                         │ writes code
                         ▼
   ┌──────────── ③ expert gate (in parallel) ────────────┐
   │ django-drf-expert   react-ts-expert   security-auditor│ ← fresh context, read-only,
   └──────────────────────────┬──────────────────────────┘   checks facts in Context7
                              ▼
                 findings → the builder fixes → you see both
```

> **Think of it like a newspaper.** The reporter (the building agent) writes the story. A fact-checker and an
> editor (the review agents) read it *without* the reporter in the room. If the reporter explained the story
> to them first, they'd be checking the reporter's opinion, not the story.

---

## Part 1 — OpenSpec without Node, and more workflows

`openspec install` downloaded a **standalone binary** (Node is bundled inside) to `~/.local/bin/openspec`.
That folder is first on the PATH, so `openspec` now works in any terminal, and in Claude Code, whose own
PATH still has Node 14.

OpenSpec's **profile** decides which workflows (skills) a project gets. `core` has 6. We switched to `custom`:

```bash
openspec config set profile custom
openspec config set workflows '["propose","explore","new","continue","apply","update","sync","verify","archive"]'
openspec update            # writes the new skill files into .agents/skills/ (+ links in .claude/skills/)
```

| New skill | Why we want it |
|---|---|
| `/openspec-verify-change` | Checks the code against the change's spec **before** archiving. It is the "verify" step of the pipeline |
| `/openspec-new-change` + `/openspec-continue-change` | Build a change **one file at a time**. You'll use these on Day 29 when you write a spec yourself |

`openspec config profile` is an interactive picker, which can't run in the agent's shell. Reading OpenSpec's
source showed that the profile is just two keys in `~/.config/openspec/config.json`, and `config set` accepts
a JSON list. **When a tool is interactive, look for the setting it writes.**

---

## Part 2 — Subagents: the review agents

A **subagent** is a Markdown file in `.claude/agents/`. The main agent can hand a task to it, and it works
in its **own, empty context**: it sees its prompt, `CLAUDE.md` and the short task, but not our conversation.

```markdown
---
name: django-drf-expert                    ← the id used to call it
description: Senior Django + DRF reviewer… ← tells the main agent WHEN to use it
tools: Read, Grep, Glob, Bash, mcp__context7__resolve-library-id, mcp__context7__query-docs
model: inherit                             ← same model as the main session
---
You are a senior Django and Django REST Framework reviewer…   ← the system prompt: its whole job
```

| Agent | Gate | Checks |
|---|---|---|
| `spec-reviewer` | ① | Size, PRD link, success + failure scenarios, ADR fit, "Concepts" in design. **Baseline mode**: each requirement against real code and a test (Day 15) |
| `django-drf-expert` | ③ | Layers, N+1, transactions, migrations, serializers, permissions, tests, type hints |
| `react-ts-expert` | ③ | Strict TS, state rules, hooks, 4 UI states, accessibility, responsive (from Day 17) |
| `security-auditor` | ③ + per slice | OWASP API Top 10: IDOR, auth, mass assignment, throttling, misconfiguration… |
| `tutor` | per slice | Questions about *this repo's* code with hidden answers, and gaps in the skills map |

### How "read-only" is enforced

`tools:` is an **allowlist**. Write and Edit are not on it, so the agents *cannot* change files. Bash *is* on
it (they need `git diff`, `pytest`, `openspec validate`), and Bash can technically write. That part is
protected only by the prompt ("read-only commands only"). Be honest about which rules are **locks** and which
are **instructions**: a lock always holds; an instruction holds as long as the model follows it.

### Every agent answers in the same shape

```
1. [CONFIRMED|PLAUSIBLE] [high|medium|low] backend/accounts/views.py:42 — what is wrong
   Why: the Django concept
   Fix: the concrete change
   Source: Context7 doc / test run / file read
```

CONFIRMED means the agent proved it (ran a test, read the doc). PLAUSIBLE means "probably; here is how to
confirm". One shape lets the main agent merge three parallel reports into one list for you.

---

## Part 3 — MCP: giving the agent new tools

**MCP (Model Context Protocol)** is a standard way to plug tools into an AI agent. An MCP server is a small
program. Claude Code starts it as a child process and talks to it in **JSON-RPC over stdin/stdout**: it sends
`{"method": "tools/list"}` and gets back the tools the server offers.

We did exactly that by hand to learn the tool names before writing the agents:

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize",...}' \
              '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' | npx -y @upstash/context7-mcp@4.8.0
# → resolve-library-id, query-docs
```

| Server | Tools | Used by |
|---|---|---|
| `context7` | `resolve-library-id` ("Django REST Framework" → an id), `query-docs` (ask the current docs a question) | Every reviewer, before claiming how a library behaves |
| `playwright` | 25 `browser_*` tools: navigate, click, type, resize, screenshot, console… | The ② quality gate for UI: 375 / 1280 px, keyboard, the 4 UI states |

### `.mcp.json` line by line

| Part | Why |
|---|---|
| `"command": "${HOME}/.nvm/versions/node/v20.20.2/bin/npx"` | Absolute path, because Claude Code's PATH finds Node 14 first, and both servers need Node ≥ 18. `${HOME}` is expanded by Claude Code, so no username in git |
| `"args": ["-y", "@upstash/context7-mcp@4.8.0"]` | `-y` = don't ask to install. **Pinned version**, like `requirements.txt`: a new release (or a hijacked one) can't change things silently |
| `"env": {"PATH": ".../v20.20.2/bin:..."}` | `npx` itself starts `node`; it must find Node 20, not 14 |
| `--headless --isolated` (Playwright) | No browser window pops up; a fresh profile each run, so old cookies can't hide a login bug. Drop `--headless` to watch it work |

Not added: a database MCP. `docker compose exec db psql` and `EXPLAIN` do that job, and the agent can't misuse
them in a way you won't see.

---

## Part 4 — Permissions: `.claude/settings.json`

Every tool call is checked against three lists, in this order:

```
deny  →  blocked, always          (.env, git push --force, git reset --hard)
ask   →  you get a prompt          (git commit, git push, editing openspec/specs/**, Playwright's run_code_unsafe)
allow →  runs without asking       (pytest, manage.py check, makemigrations --check, openspec, git status/diff/log/show, Context7, Playwright)
(none of these) → the normal mode: usually a prompt
```

Your rule "commit only when I say so" used to live in memory and CLAUDE.md, which are instructions. Now it is
also in `ask`, which is a lock. `openspec/specs/**` is in `ask`, not `deny`, because `/openspec-sync-specs`
and archiving legitimately edit those files. Deny would break the workflow, while ask makes every edit visible.

| File | Shared? | For |
|---|---|---|
| `.claude/settings.json` | Yes, committed | Team rules |
| `.claude/settings.local.json` | No, in `.gitignore` | Your own extra permissions on this machine |

**Left out on purpose:** auto-approving the `.mcp.json` servers. A committed file that starts `npx` packages
the moment someone opens the repo is a supply-chain risk. So Claude Code asks once per machine, and you
approve them yourself.

---

## Part 5 — The skills map

`docs/learn/skills-map.md` lists every topic so far (Python, Django, DRF, testing, security, Docker,
workflow, React, TypeScript) with a level: **seen → explained → explain-back → expert**.

Days 1–11 start at *explained*. **Nothing is at *explain-back* yet**, because that needs your own words as
evidence. The "Next" column says which backlog day picks each topic up, so gaps are visible: type hints start
on Day 16, and descriptors and lazy QuerySets on Day 24.

---

## Trial run of the agents

The three agents ran **in parallel** on the existing Days 5–11 code, about 4 minutes in total. The real agent
types only appeared after a reload, so the run used *general-purpose* agents that read each agent file and
acted as it. That tested the **prompts**. The loaded agents are checked separately (see the end of this part).

**Both reviewers found the same top bug without seeing each other's work.** That is the best sign that
independent review works.

### Findings: what the code review and the security audit found

| # | Finding | Found by | Severity | Proposed home |
|---|---|---|---|---|
| 1 | **Login throttle can be bypassed.** `NUM_PROXIES` is unset, so DRF takes the whole `X-Forwarded-For` header as the client's identity. A different fake header on each try gives a fresh bucket. Proven by calling the throttle 7 times: `[T,T,T,T,T,F,F]` normally, `[T×7]` with rotating headers. The Day 11 note had it backwards (corrected) | both, independently | high / medium | A small fix change: `NUM_PROXIES: 0` + a test with 5 different headers. Day 15's `rate-limiting` spec would have caught it |
| 2 | Refreshing the token of a **hard-deleted user** gives 500 instead of 401 (`User.DoesNotExist` is not mapped) | django-drf-expert | medium | Day 15 (`auth` spec) + block hard deletes in the admin |
| 3 | **`ActiveManager` is a plain manager.** The first model that writes `objects = CompanyQuerySet.as_manager()` silently loses the archived-row filter | django-drf-expert | medium | **Day 24 design**: `ActiveManager.from_queryset(...)`, a `SoftDeleteQuerySet`, a note in architecture.md |
| 4 | Error handler, health check, API catch-all and `archive()` / `restore()` have **no tests** (`core/tests.py` is an empty stub that pytest never collects) | django-drf-expert | medium | Day 15 baseline specs, with the missing tests |
| 5 | Admin login `/admin/login/` has no rate limit | security-auditor | medium | Day 15 note, fix with the production work |
| 6 | Changing a password does not revoke refresh tokens, and rotation extends the session forever (`CHECK_REVOKE_TOKEN` is off) | security-auditor | medium | A `revoke_all_tokens(user)` service, with the admin/users slice |
| 7 | Login accepts form-encoded bodies and is CSRF-exempt, so a cross-site form can log a victim into the attacker's account (PLAUSIBLE, not tested in a browser) | security-auditor | low | `parser_classes = [JSONParser]` on the three auth views. The Day 9 note was too strong (corrected) |
| 8 | Reusing a rotated refresh token is rejected but does not revoke the whole token family | security-auditor | low | Later, with finding 6 |
| 9 | `get_serializer` override crashes the browsable API in dev (`KeyError` on a GET) | django-drf-expert | low | Day 15 / move the cookie check into `post` |
| 10 | Case-insensitive email uniqueness exists only in Python (`save()`/`clean()`); `update()`, `bulk_create()` and `loaddata` skip it | django-drf-expert | low | `UniqueConstraint(Lower("email"))` + migration |
| 11 | `REST_FRAMEWORK` / refresh cookie are built once at import from `DEBUG`, so the tests run with the dev setup | django-drf-expert | low | Day 16 (CI) |
| 12 | Type hints missing across `core/` and `accounts/`; stub files left over | django-drf-expert | low | **Day 16** (mypy will list them) |
| 13 | `docker-compose.yml` binds ports 8000 and 5433 to all interfaces (anyone on the same Wi-Fi can reach DEBUG mode) | security-auditor | low | Quick fix: `127.0.0.1:8000:8000` |
| 14 | `/api/health/` has no throttle; production HTTPS settings (HSTS, secure cookies, `SECURE_PROXY_SSL_HEADER`) missing | security-auditor | low / production | Phase 5 |

Reading the table: 1 to 4 are real bugs or gaps in code we thought was finished. 5 to 14 are hardening.
**None of this is fixed today.** Day 14 is a harness day, and CLAUDE.md says no feature code without an approved
change. The findings go into Day 15's baseline specs, and finding 1 may deserve its own small change first.

### Tutor: questions and gaps

The tutor wrote 6 questions about the real code, each with a hidden answer. Examples: why `User.clean()` also
lowercases the email (the admin runs `clean()` *before* the uniqueness check); what the monitoring tool gets
if `@permission_classes` is moved above `@api_view` (a 403); why `Company.objects` works but
`company.objects` raises. Its gap check changed the skills map: decorators and context managers were already
in `core/views.py` on Day 7, and descriptors show up on Day 6.

### What the trial showed about the agents

| Result | Detail |
|---|---|
| ✅ Format works | All three followed the output format, with `file:line`, CONFIRMED / PLAUSIBLE and a fix |
| ✅ Proof, not opinion | Both reviewers proved findings in throwaway containers (`docker compose run --rm --no-deps`), and nobody touched the database |
| ✅ Read-only held | No files or git state changed |
| ⚠️ Stack was down | Neither reviewer ran the full `pytest`. Start `docker compose up -d` before the next review |
| ⚠️ **No Context7 yet** | The real `django-drf-expert` loaded, but with only Read and Bash. Both MCP servers show **Pending approval**, so their tools aren't passed on. Until you approve them, reviewers can't check docs and must mark library claims PLAUSIBLE |

**To finish the harness:** approve `context7` and `playwright` yourself. In a terminal, run `claude` in this
folder and answer the approval prompt, or open `/mcp` in a Claude session. Then `claude mcp list` should show
both as "Connected".

---

## Expert lens

- **Context isolation is the feature.** A reviewer that shares the builder's context inherits the builder's
  blind spots. That's why CLAUDE.md says to give reviewers "the diff and spec, not your own conclusions".
- **Locks vs instructions.** `tools:` allowlists, `deny` rules and `.gitignore` are locks. Prompts, CLAUDE.md
  and memory are instructions. Put the rules that must never break into locks where you can.
- **Pin everything that runs code.** `@latest` in an MCP config means any new upload runs on your machine the
  next time Claude Code starts. Pinned versions turn upgrades into decisions.
- **Load time matters.** `CLAUDE.md`, agents, MCP servers and settings are read at session start. Changing
  them mid-session does nothing until a reload. Today's trial run failed with "Agent type not found" for
  exactly this reason.

---

## Python inside the tooling

The MCP probe was a pipe in bash. The same thing in Python shows what Claude Code does under the hood:

```python
import json, subprocess

proc = subprocess.Popen(
    ["npx", "-y", "@upstash/context7-mcp@4.8.0"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
)
def send(msg: dict) -> None:
    proc.stdin.write(json.dumps(msg) + "\n")   # one JSON object per line
    proc.stdin.flush()

send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
      "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
print(proc.stdout.readline())                  # the server's answer to id 1
send({"jsonrpc": "2.0", "method": "notifications/initialized"})
send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
print(json.loads(proc.stdout.readline())["result"]["tools"][0]["name"])   # → resolve-library-id
```

- `subprocess.Popen` starts a child process; `stdin=PIPE` / `stdout=PIPE` give you its input and output
  streams as file objects.
- `text=True` makes them `str` instead of `bytes`.
- `flush()` matters: without it the line stays in Python's buffer and the server waits forever.

---

## Problems we hit

| Problem | Cause | Fix |
|---|---|---|
| Push of Days 12–13 failed: "Invalid username or token" | The GitHub token saved for HTTPS expired | You push after renewing the token (or switch the remote to SSH). The commits are safe locally |
| `openspec config profile` can't be used by the agent | It's an interactive picker | `openspec config set profile custom` + `config set workflows '[...]'`, then `openspec update` |
| `claude` command not found | Claude Code runs from the VS Code extension, not a global install | Read the extension's binary and settings schema to check which agent keys this version supports |
| "Agent type 'django-drf-expert' not found" | Agents are loaded at session start, and no new session had started yet (every `claude` process was older than the agent files) | Reload; meanwhile test the *prompts* with general-purpose agents that read each agent file |
| `security-auditor.md` frontmatter invalid | The description had an unquoted `: ` ("Top 10: object-level…"), so YAML read it as a new key. **Same bug as Day 12's `config.yaml`** | Quote the description. Now every agent file is checked with `yaml.safe_load` after editing |

---

## New words

| Word | Meaning |
|---|---|
| **Subagent** | A helper agent with its own prompt, tools and empty context, defined in `.claude/agents/*.md` |
| **Frontmatter** | The YAML block between `---` lines at the top of a Markdown file; settings for the tool reading it |
| **Allowlist** | A list of what is permitted; everything else is blocked |
| **MCP** | Model Context Protocol: a standard for plugging tools into an AI agent |
| **JSON-RPC** | Messages like `{"id": 2, "method": "tools/list"}`, each answered by a reply with the same `id` |
| **stdio** | A process's standard input and output; MCP servers talk through them |
| **Headless browser** | A real browser running without a window |
| **Supply-chain risk** | Danger that comes in through a package you install, not through your own code |
| **Profile** (OpenSpec) | Which workflows/skills OpenSpec installs into a project |
| **Lock vs instruction** | A rule the tool enforces vs a rule the model is asked to follow |

---

## Files changed today

| File | What |
|---|---|
| `.claude/agents/*.md` | New: 5 review agents |
| `.mcp.json` | New: Context7 and Playwright, pinned, run with Node 20 |
| `.claude/settings.json` | New: allow / ask / deny permissions |
| `.gitignore` | `.claude/settings.local.json` added |
| `.agents/skills/openspec-{verify,new,continue}-change/` (+ links in `.claude/skills/`) | New OpenSpec skills from the custom profile |
| `CLAUDE.md` | OpenSpec command without nvm; agents, `.mcp.json` and settings added to "Where things are" |
| `docs/learn/skills-map.md` | New: topic levels |
| Outside the repo | `~/.local/bin/openspec` (standalone), `~/.config/openspec/config.json` (profile) |

---

## Check yourself

<details>
<summary>1. Why does a review agent get the diff and the spec, but not the builder's explanation?</summary>

Its value is an independent view. With the builder's explanation it would review the builder's opinion and
share the builder's blind spots. With only the diff and the spec, it has to judge the code on its own.
</details>

<details>
<summary>2. The agents can't edit files, but they have Bash. Which part of "read-only" is a lock and which is an instruction?</summary>

The `tools:` allowlist (no Write or Edit) is a lock. "Only run read-only Bash commands" is an instruction in
the prompt. Bash could write a file if the model ignored the prompt.
</details>

<details>
<summary>3. Why does <code>.mcp.json</code> use an absolute path to <code>npx</code> and set <code>PATH</code> again in <code>env</code>?</summary>

Claude Code's PATH finds Node 14 first, and the servers need Node ≥ 18. The absolute path picks Node 20's
`npx`. `npx` then starts `node` itself, so its PATH must also point at Node 20.
</details>

<details>
<summary>4. Why is editing <code>openspec/specs/**</code> in <code>ask</code> and not in <code>deny</code>?</summary>

Syncing and archiving a change legitimately edit those files. Deny would break the workflow; ask still makes
every edit visible, so a hand-edit can't slip through.
</details>

<details>
<summary>5. You add a new agent file in the middle of a session and call it. What happens, and why?</summary>

"Agent type not found." Claude Code reads `.claude/agents/`, `.mcp.json` and settings when a session
starts. Reload (or start a new session) first.
</details>

<details>
<summary>6. What does pinning <code>@upstash/context7-mcp@4.8.0</code> protect you from?</summary>

A new release, broken or compromised, running on your machine automatically the next time Claude Code
starts. With a pin, an upgrade only happens when you change the version on purpose.
</details>
