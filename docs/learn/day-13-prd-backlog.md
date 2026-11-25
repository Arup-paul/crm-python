# Day 13 — PRD, backlog & bringing the old plans up to date

## Today in one minute

- **`docs/prd.md`** says *what product* we're building: who it's for, the 12 MVP requirements (`PRD-00` … `PRD-11`), what is **not** in the MVP, and how we'll know it's good.
- **`docs/research/competitors.md`** compares six CRMs and says where ours can win.
- **`docs/backlog.md`** is now the answer to "what do we build next?": one row per OpenSpec change.
- The old plans were brought in line: **CRM-TASK-PLAN.md** is TypeScript from the start and has no Phase 6 any more; the two oldest plans are marked as history.
- There are now **two kinds of day numbers**: "our day" (real work in this repo) and "TASK-PLAN day" (the detailed plan, sized for typing code by hand).
- Docs only. No code changed.

---

## The big picture

After Day 12 we had a process (OpenSpec + gates) but the plans still described the old way: JavaScript first,
hand-coded days, 805 of them. An agent reading those files would get two different stories.

Today we made the documents agree, and gave each one a single job:

```
 WHY / FOR WHOM        WHAT, IN ORDER         HOW, PER FEATURE            WHAT IS TRUE NOW
   docs/prd.md   ──►   docs/backlog.md  ──►   openspec/changes/<id>  ──►  openspec/specs/
   (PRD-03 …)          (one row = one         (proposal, design,          (after archive)
                        change = one day)      spec, tasks)
                              │
                              └── detail for each row: CRM-TASK-PLAN.md (the days the row names)
```

> **Think of it like a restaurant.**
> The **PRD** is the menu concept: who eats here and what kind of food we serve. The **backlog** is tonight's
> order of dishes. Each **OpenSpec change** is one recipe card. The **task plan** is the big cookbook on the
> shelf: you open it at one page, you don't read it cover to cover.

---

## Part 1 — The PRD

A **PRD** (product requirements document) answers the questions that code can't: for whom, why, and what is
enough for a first release.

| Section | What ours says |
|---|---|
| Vision | A self-hosted, pipeline-first sales CRM for small teams, sold as a one-time purchase |
| Users | Rep (main user), Manager, Admin, and the Buyer who installs it |
| Problem | Per-seat SaaS is expensive for small teams; cheap self-hosted scripts are on old stacks with paid add-ons |
| MVP scope | 12 numbered requirements → release `v0.1.0` |
| Non-goals | What the MVP deliberately leaves out |
| Success metrics | Numbers we can check |
| Later releases | v1.0 → v2.0, one line each |

### Why requirements have ids

Every MVP requirement has an id, for example **PRD-05: Pipeline and deals**. An id lets you follow one
requirement all the way down:

```
PRD-05  →  backlog row  →  OpenSpec change  →  spec scenarios  →  tests
```

This is called **traceability**. It answers two questions at any time: "why does this code exist?" (walk up)
and "is this requirement really done?" (walk down). The rule in `openspec/config.yaml` makes every proposal
name its PRD id.

### Why non-goals matter

The full plan has 24 feature areas and 805 days. Without a line that says "not now", every feature pulls in
the next one, and nothing ships. This is **scope creep**.

The MVP is TASK-PLAN Phases 1–5. Email integration, quotes and invoices, lead scoring, Bangla and bKash,
AI features and SaaS billing are all written down as **later**, so saying no to them today needs no argument.

### Success metrics

A metric turns "it should be fast" into something a test can fail:

| Vague | Ours |
|---|---|
| "Fast" | List endpoints p95 < 300 ms on seed data; zero N+1 queries, locked by tests |
| "Accessible" | Lighthouse accessibility ≥ 90; every action works with the keyboard only |
| "Easy to install" | A fresh server is running in under 30 minutes with `INSTALL.md` |

**p95** means: 95 out of 100 requests are faster than this. It ignores the rare slow one but still catches a
generally slow endpoint.

The persona and these numbers are a first proposal. It's your product: change them if they're wrong.

---

## Part 2 — Competitor research

Six products, compared on model, price and common complaints. The short version:

| Finding | What it means for us |
|---|---|
| SaaS CRMs charge per user per month (a 10-person team: roughly $140–990 a month on Pipedrive) | A one-time, self-hosted price is a real selling point |
| CodeCanyon's well-known CRM runs on an older PHP stack and sells many features as add-on modules | A modern stack with the core features included |
| None of the big ones focus on Bangladesh | BDT, Bangla, bKash/SSLCommerz, local SMS: a later release, but part of the story |
| Pipedrive wins on a simple visual pipeline | Our MVP is pipeline-first |

**A lesson about sources:** the price pages on comparison sites disagreed with each other, sometimes by a
lot. So the doc gives ranges, links every source, and says to check the vendor's own page before quoting a
number. One price (the Perfex core license) couldn't be confirmed, and the doc says so. Writing "not
confirmed" is better than a number that looks sure and is wrong.

---

## Part 3 — The backlog and two kinds of days

### One row = one change = one day = one commit

```
| 24 | add-crm-core-models | PRD-03, PRD-04 | 24–25 | Django: FK and on_delete, M2M, JSONField, … | ⬜ |
  │            │                  │            │                    │
our day    OpenSpec change id   why         TASK-PLAN days       what you learn that day
```

The **learning focus** column is there for your goal: every day names the Python, Django, DRF, React or
TypeScript topics it teaches.

### Two kinds of day numbers

| | "Our day" | "TASK-PLAN day" |
|---|---|---|
| Where | `docs/backlog.md`, git commits, `docs/learn/day-NN` | `CRM-TASK-PLAN.md`, and older docs like `architecture.md` |
| Sized for | The agent builds, you review | You type the code, 2–3 hours |
| Example | Our Day 24 = `add-crm-core-models` | covers TASK-PLAN Days 24–25 |

Days 1–11 are the same in both. After that they drift apart, because one change covers about 2–3 TASK-PLAN
days. So when `architecture.md` says "built on Day 26", it means TASK-PLAN Day 26.

### Rolling-wave planning

Only the current and the next slice are split into changes. Later slices are one line each.

> **Think of it like driving at night.** The headlights show the next 100 metres clearly. You know the city
> you're driving to, but you don't plan every turn of a road you can't see yet.

Planning Day 300 in detail today would be wasted: by then you'll know far more. The task plan itself says
"plans this far ahead will change".

### The new estimates

| Milestone | Was (TASK-PLAN day) | Now (our day, estimate) |
|---|---|---|
| MVP `v0.1.0` | Day 114 | ≈ Day 70 |
| v1.0 CodeCanyon launch | Day 221 | ≈ Day 115 |
| v2.0 hosted SaaS | Day 805 | ≈ Day 375 |

These are guesses from one ratio (2–3 days per change). After Day 21 we compare real days with the plan and
correct them.

---

## Part 4 — What changed in the old plans

| File | Change | Why |
|---|---|---|
| `CRM-TASK-PLAN.md` | A status banner; Phase 2 in TypeScript (`react-ts` template, `client.ts`, `DataTable<T>`, `z.infer`, `tsc --noEmit`); Phase 6 removed, with a table of where each topic went; Day 27 generates TS types from the API schema; "How a day works" is the OpenSpec routine | The detailed reference must match how we work now |
| `CRM-PROJECT-ROADMAP.md`, `CRM-DAILY-BREAKDOWN.md` | A "historical source" banner | So nobody, human or agent, follows an outdated plan |
| `CRM-DOCKER-GUIDE.md` | Vite template `react-ts`, `vite.config.ts` | TypeScript from the start |
| `docs/architecture.md`, `docs/domain.md`, ADR 005 | One note: "Day N" means a TASK-PLAN day | Avoids confusion with our days |
| `CLAUDE.md`, `openspec/config.yaml` | A `verify` step before archive | OpenSpec can check the code against the spec; enabled on Day 14 |

### The TypeScript decision (a trade-off worth understanding)

The task plan said: JavaScript first, TypeScript later, "one new thing at a time". That was right when you
were going to **type** every line: learning React patterns and a type system together is slow.

Now the agent writes and you read and review. Reading typed code is easier than writing it, and types are
extra documentation: `request<T>()` tells you what comes back. Starting in TypeScript also removes eight
days of rewriting working code (old Phase 6).

The cost: the first frontend days carry more new ideas. So the TypeScript topics were spread over the days
where they're first needed (unions and type guards with the API client, generics with the data table,
`z.infer` with forms) and not taught all at once.

### Why history is marked, not deleted

The old roadmap files explain *why* the project looks the way it does. Deleting them loses that. Leaving them
unmarked is worse: an agent may read one and follow it. A three-line banner keeps the history and removes
the risk. The same idea applies to ADR 005: we added a note and left the decision text alone, because an
ADR records what was decided at the time.

### 🧪 Try it yourself

```bash
cd /var/www/html/crm-python

# 1. No old JavaScript wording left in the plan or the Docker guide (prints nothing):
grep -n 'JavaScript template\|"tsx": false\|client\.js\|keys\.js\|vite\.config\.js' CRM-TASK-PLAN.md CRM-DOCKER-GUIDE.md

# 2. Follow one requirement down: where is PRD-05 planned?
grep -n 'PRD-05' docs/prd.md docs/backlog.md

# 3. What is next? (the first rows that aren't ✅)
grep -n '🔨\|⬜' docs/backlog.md | head -5

# 4. Where did the Phase 6 topics go?
grep -n 'Phase 6 — TypeScript Migration' -A 18 CRM-TASK-PLAN.md
```

---

## Problems we hit

| Problem | Cause | Fix |
|---|---|---|
| Removing Phase 6 left four mentions of `v0.2.0` in Phase 7 ("upgrade from v0.2.0") | `v0.2.0` was Phase 6's release tag, and later days depended on it | Changed them to `v0.1.0`. Found by searching the whole file after the edit, not just the part we changed |
| One `vite.config.js` survived in the Docker guide | It was in the troubleshooting table, far from the section we edited | The check in "Try it yourself" (1) caught it |
| The backlog named commands (`/opsx:new`) that don't exist in our setup | OpenSpec's docs use short names; our install created skills named `/openspec-new-change` | Used the real skill names |
| Competitor prices disagreed between sources | Comparison sites copy each other and go stale | Ranges, linked sources, and "not confirmed" where needed |
| `CRM-PROJECT-ROADMAP.md` links to a `ROADMAP.md` that isn't in the repo | An older link, from before today | Left as it is (a historical file); noted here |

The first two are the same lesson: **when you remove or rename something, search for everything that pointed
at it.** In code, tests and the type checker do part of this for you. In documents, only a search does.

---

## New words

| Word | Meaning |
|---|---|
| **PRD** | Product requirements document: who the product is for, what it must do, what it won't do yet |
| **Persona** | A short description of a typical user and what they need |
| **MVP** | Minimum viable product: the smallest release that is really useful |
| **Non-goal** | Something deliberately left out, written down so it stays out |
| **Scope creep** | The scope growing a little at a time until nothing ships |
| **Traceability** | Being able to follow a requirement to its spec, code and tests, and back |
| **Backlog** | The ordered list of work still to do |
| **Rolling-wave planning** | Plan the near future in detail and the far future in outline |
| **p95** | The response time that 95% of requests beat |
| **Open core / freemium / per-seat** | Free base with paid extras / free tier with paid upgrades / a price per user |

---

## Files changed today

| File | What |
|---|---|
| `docs/prd.md` | New: vision, users, PRD-00 … PRD-11, non-goals, metrics, later releases |
| `docs/research/competitors.md` | New: six CRMs compared, with sources |
| `docs/backlog.md` | New: the execution order, Days 12–30 in detail |
| `CRM-TASK-PLAN.md` | TypeScript from the start, Phase 6 removed, OpenSpec day routine, status banner |
| `CRM-PROJECT-ROADMAP.md`, `CRM-DAILY-BREAKDOWN.md` | "Historical source" banner |
| `CRM-DOCKER-GUIDE.md` | `react-ts` template, `vite.config.ts` |
| `docs/architecture.md`, `docs/domain.md`, `docs/decisions/005-api-conventions.md` | A note on what "Day N" means |
| `CLAUDE.md`, `openspec/config.yaml` | The `verify` step in the pipeline |

---

## Check yourself

<details>
<summary>1. What is the job of each: PRD, backlog, task plan, OpenSpec change?</summary>

PRD: why and for whom, and what the MVP must contain. Backlog: the order of work, one row per change.
Task plan: the detailed reference for each row. OpenSpec change: the proposal, design, spec and tasks for
one feature.
</details>

<details>
<summary>2. <code>architecture.md</code> says a service is "built on Day 26". Which day is that for us?</summary>

It's TASK-PLAN Day 26. In the backlog that work is in `add-companies-contacts-api`, our Day 25 (which
covers TASK-PLAN Days 26–27).
</details>

<details>
<summary>3. Why write down non-goals?</summary>

To stop scope creep. A feature that is listed as "later" doesn't have to be argued about each time it
comes up, and the MVP stays small enough to ship.
</details>

<details>
<summary>4. Why did moving to TypeScript from the start make sense now, when it didn't before?</summary>

Before, you were going to type every line, so two new things at once would slow you down. Now the agent
writes and you review; typed code is easier to read, and we skip eight days of rewriting JavaScript
into TypeScript.
</details>

<details>
<summary>5. Why are the later slices only one line each in the backlog?</summary>

Rolling-wave planning: detail for work that is far away will be wrong by the time we get there. We split
a slice into changes when it starts, using what we've learned.
</details>

<details>
<summary>6. After removing Phase 6, what broke elsewhere, and how was it found?</summary>

Phase 7 still said "upgrade from v0.2.0", a release that no longer exists. A search of the whole file for
`v0.2.0` and `Phase 6` after the edit found it.
</details>
