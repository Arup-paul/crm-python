# Day 12 — OpenSpec setup & rules for the agent

## Today in one minute

- We changed **how** the CRM gets built: from "ask the AI for code" to **spec-driven development**. First a small written spec, then the code.
- **OpenSpec 2.2** is installed and set up in the repo: an `openspec/` folder and 7 skills (slash commands) for Claude Code.
- **`CLAUDE.md`** is the contract for the agent: the commands, the workflow, and a strict DO / DON'T list. The biggest rule: **no feature code without an approved OpenSpec change**.
- **`openspec/config.yaml`** holds the project's rules for every proposal, design, spec and task list.
- The frontend will be **TypeScript from the start**, and every change will pass **four gates**.
- No backend code changed today. The 11 tests are untouched.

---

## The big picture

Days 1–11 worked like this: you asked for a day's work, I explained and wrote the files. That works, but nothing
written down says *what the system must do*. The only record was the code itself.

"Vibe coding" is the extreme of that: keep prompting until it seems to work. It breaks down as a project grows,
because nobody (not you, not the agent in a new session) can say what is supposed to be true.

**Spec-driven development** turns it around:

```
        vibe coding                          spec-driven
   idea → prompt → code → hope       idea → SPEC (reviewed) → code → check against the spec
```

> **Think of it like building a house.**
> Vibe coding is telling the builder "make it nice" and visiting every evening to say "no, not like that".
> Spec-driven is agreeing on a drawing first. The drawing is small (one room at a time), you check it before
> any brick is laid, and afterwards you can hold the room up against the drawing.

The idea came from a post you shared (JoulesLabs): one developer covering backend, frontend, infra, QA and
security with an agent, where a senior first prepares the **harness**: the rules, the tools and the specs that
keep the agent on track. Their finding: *controlling* the AI is harder than *driving* it. Today we built the
first part of that harness.

---

## Part 1 — What OpenSpec is

OpenSpec is a small command-line tool plus a folder layout. It keeps two things apart:

| Folder | Holds | Changes when |
|---|---|---|
| `openspec/specs/` | What the system does **now**: the source of truth | Only when a change is archived |
| `openspec/changes/<id>/` | One **proposed** piece of work | While you plan and build it |
| `openspec/changes/archive/` | Finished changes, kept as history | On archive |

> **Think of it like git, but for behaviour.** `specs/` is the `main` branch of "what the system does".
> A change is a small branch. Archiving is the merge.

### What is inside one change

| File | Answers |
|---|---|
| `proposal.md` | **Why** are we doing this, and **what** changes? What is out of scope? |
| `design.md` | **How**: the approach, the data model, the Django/React concepts used |
| `specs/<capability>/spec.md` | **What must be true afterwards**, as requirements and scenarios (a "delta": only what is added or changed) |
| `tasks.md` | The checklist of small steps to build it |

### What a spec looks like

A spec is a list of **requirements**. Each requirement has **scenarios** in WHEN / THEN form:

```markdown
## ADDED Requirements

### Requirement: Login is throttled
The system SHALL limit login attempts to 5 per minute per IP address.

#### Scenario: Sixth attempt in a minute
- **WHEN** a client sends a 6th login request within 60 seconds
- **THEN** the response is 429 with a `Retry-After` header and the standard error shape

#### Scenario: Attempts below the limit
- **WHEN** a client sends its 5th login request within 60 seconds
- **THEN** the request reaches the login view as normal
```

Look at the first scenario: it is exactly the test we wrote on Day 11. That is the point. **One scenario
becomes at least one test**, so "done" stops being a feeling.

### The life of a change

```
/openspec-propose  →  you review the spec  →  /openspec-apply-change  →  /openspec-archive-change
   (4 files)            (the key moment)         (build, task by task)      (deltas merge into specs/)
```

### The skills we got

`openspec init` created 7 skills. The real files are in `.agents/skills/`; `.claude/skills/` holds links to
them, which is where Claude Code looks.

| Skill | Use it to |
|---|---|
| `/openspec-explore` | Think an idea through before proposing anything |
| `/openspec-propose` | Create a change with all four files |
| `/openspec-apply-change` | Build the tasks of a change |
| `/openspec-update-change` | Revise the plan of a change (never edits code) |
| `/openspec-sync-specs` | Copy a change's deltas into the main specs without archiving |
| `/openspec-archive-change` | Finish a change and merge it into `specs/` |
| `/openspec` | The starting point when you're not sure which one you need |

---

## Part 2 — Installing it (and the Node problem)

OpenSpec is a Node program, and it needs **Node 20.19 or newer**. This machine's default Node is **v14**.

Changing the default would risk every other project in `/var/www/html`. `nvm` (Node Version Manager) solves
this: it keeps several Node versions side by side, and a `.nvmrc` file tells it which one a project wants.

```
.nvmrc  →  20.20.2        (already installed in nvm; the default v14 stays as it is)
```

| Command | What it does |
|---|---|
| `nvm use` | Reads `.nvmrc` and switches **this terminal** to Node 20.20.2 |
| `npm i -g @fission-ai/openspec@latest` | Installs the `openspec` command, inside Node 20 only |
| `openspec init --tools claude --scope project` | Creates `openspec/` and the skills for Claude Code, inside this project |

A global npm package belongs to the Node version it was installed under. So `openspec` exists only after
`nvm use`. That is awkward for the agent, and it is why the Day 14 work installs OpenSpec's standalone
version, which needs no Node.

### 🧪 Try it yourself

```bash
cd /var/www/html/crm-python
source ~/.nvm/nvm.sh && nvm use      # → Now using node v20.20.2
openspec --version                   # → 2.2.0
openspec list                        # → No active changes found.
openspec list --specs                # → No specs found.   (they come on Day 15)
openspec context                     # → shows the project root OpenSpec is working in
```

Open a **new** terminal and run `openspec --version` without `nvm use`. It fails with "command not found".
Now you know why.

---

## Part 3 — `openspec/config.yaml`: the project's rules

Every time the agent writes a proposal, a design, a spec or a task list, OpenSpec hands it this file's content.
It is where "how we do things here" lives, so nobody has to repeat it in every prompt.

| Section | What ours says |
|---|---|
| `context` | The product, the stack, the documents to read first, and the hard constraints (every write goes through `services.py`, lists start with `visible_to(user)`, no hard deletes, no signals for business logic, no new dependency without an ADR) |
| `rules.proposal` | Name the PRD item it serves; always list what is out of scope; keep the change small enough for one day |
| `rules.design` | Include a **"Concepts"** section: which Python / Django / DRF / React / TypeScript concepts are used, why that is the idiomatic way, and which shortcut it replaces |
| `rules.specs` | Every requirement has a success scenario **and** a failure scenario; API scenarios name the status code and response shape |
| `rules.tasks` | Backend order: model → migration → QuerySet → service → serializer → view → tests. Frontend order: types → hook → components → page → tests. End with the gates |
| `operations` | Run everything in Docker; explain each file before writing it; one test per scenario |

The "Concepts" rule is there for your learning: every design must say out loud what Django or React idea it
uses and why.

---

## Part 4 — `CLAUDE.md`: the contract for the agent

Claude Code loads `CLAUDE.md` automatically at the start of **every** session in this folder. Whatever is in it,
the agent knows without being told again. Ours has four parts:

1. **Commands**: the exact Docker commands, so the agent never runs Python on the host.
2. **Workflow**: the pipeline below.
3. **DO / DON'T**: the rules that keep the code and the process clean.
4. **Where things are**: a map of the repo.

### The pipeline with four gates

```
explore → propose → ① SPEC GATE → apply → ② QUALITY GATE → ③ EXPERT GATE → verify → archive → ④ LEARN → commit
```

| Gate | Who checks | What |
|---|---|---|
| ① Spec | The validator, a spec-reviewer agent, then **you** | Is the spec small, complete and right? Nothing is built before this |
| ② Quality | Tools | Tests, lint, types, migrations; a real browser for UI changes |
| ③ Expert | Review agents, in parallel | Django/DRF, React/TypeScript and security experts read the diff |
| ④ Learn | You | The day note, with an "Expert lens", and the skills map |

Some of these pieces don't exist yet (the agents, the type checker, the browser check). They arrive on
Days 14–16, and until then those steps are skipped.

### The most important DON'Ts

| Rule | Why |
|---|---|
| No feature code without an approved OpenSpec change | The spec is the only place where you decide *what* gets built. Skip it and we're back to vibe coding |
| Never read or edit `.env` | Secrets stay out of the agent's hands and out of git |
| No new dependency without an ADR | Every package is a long-term cost; the reason should be written down |
| Never hand-edit `openspec/specs/` | Specs change only by archiving a change, so they always match what was really built |
| Never commit unless you say so | Your standing rule: one commit per day, and you decide when |

---

## Problems we hit

| Problem | Cause | Fix |
|---|---|---|
| OpenSpec won't run on the default Node | The default is v14; OpenSpec needs ≥ 20.19 | `.nvmrc` with `20.20.2` (already installed) + `nvm use`; the default stays v14 |
| `Rules for 'tasks' must be an array of strings, ignoring this artifact's rules` | A YAML list item contained `: ` without quotes (`- End with: run pytest…`). YAML reads `key: value` there, so the item became a mapping, not a string | Put the whole item in double quotes |
| The first backlog put all the backend before the frontend | It ignored your earlier choice in the task plan: build feature by feature, end to end | The order now follows the task plan's slices (fixed on Day 13 in `docs/backlog.md`) |

The YAML one is worth remembering. **OpenSpec only warned and then ignored all the task rules.** Nothing
crashed. We only saw it because we ran `openspec context` to check. Silent failures like this are why
every setup step ends with a check.

---

## New words

| Word | Meaning |
|---|---|
| **Vibe coding** | Prompting an AI until the result seems to work, with no written spec |
| **Spec-driven development** | Agree on a written spec first; build and test against it |
| **Harness** | Everything around the agent that keeps it on track: rules, tools, checks, skills |
| **Change** (OpenSpec) | One small proposed piece of work, in `openspec/changes/<id>/` |
| **Delta spec** | A spec that lists only what a change adds, modifies or removes |
| **Scenario** | One WHEN / THEN example of a requirement; it becomes a test |
| **Archive** | Finish a change: its deltas merge into `openspec/specs/` |
| **Skill** | A packaged instruction set Claude Code can run as a slash command |
| **nvm / `.nvmrc`** | A tool that keeps several Node versions; the file names the version a project uses |
| **Gate** | A check a change must pass before it moves on |

---

## Files changed today

| File | What |
|---|---|
| `.nvmrc` | New: pins Node 20.20.2 for this project |
| `openspec/config.yaml` | New: project context and rules for OpenSpec |
| `openspec/specs/`, `openspec/changes/archive/` | New, empty for now |
| `.agents/skills/openspec*/` | New: the 7 OpenSpec skills |
| `.claude/skills/` | New: links to those skills, for Claude Code |
| `CLAUDE.md` | New: the agent's rules |

---

## Check yourself

<details>
<summary>1. What is the difference between <code>openspec/specs/</code> and <code>openspec/changes/</code>?</summary>

`specs/` is what the system does now, the source of truth. `changes/` holds proposed work. A change's deltas
only reach `specs/` when the change is archived.
</details>

<details>
<summary>2. Why must every requirement have a failure scenario too?</summary>

Bugs and security holes live in the unhappy paths: bad input, no permission, not found. If the spec only
describes success, nothing forces a test for those cases.
</details>

<details>
<summary>3. Why <code>.nvmrc</code> instead of changing the default Node to 20?</summary>

Other projects on this machine may depend on Node 14. `.nvmrc` changes the version only for this project,
and only in a terminal where `nvm use` was run.
</details>

<details>
<summary>4. The YAML line <code>- End with: run pytest</code> broke the rules. Why, and how did we notice?</summary>

Unquoted `: ` makes YAML read the item as a key and a value, so it was no longer a string. OpenSpec didn't
crash; it printed a warning and ignored the task rules. We noticed because we ran `openspec context`
after editing.
</details>

<details>
<summary>5. Which file does the agent read automatically in every session, and which one does OpenSpec feed into every proposal?</summary>

`CLAUDE.md` is loaded by Claude Code at the start of every session. `openspec/config.yaml` is given to the
agent by OpenSpec whenever it writes a proposal, design, spec or task list.
</details>

<details>
<summary>6. In your own words: why "no feature code without an approved change"?</summary>

The spec review is where you, as the tech lead, decide what gets built and check that you understand it.
If code can appear without it, the specs stop matching the system and you lose the overview.
</details>
