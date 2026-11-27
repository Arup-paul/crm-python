# Backlog: the execution order

This file decides **what gets built next**. The next change is the first row whose status is not ✅.

- One row = one OpenSpec change = one working day = one commit (`day N: <topic>`).
- Every change goes through the pipeline in [CLAUDE.md](../CLAUDE.md): propose → ① spec gate → apply → ② quality gate → ③ expert gate → verify → archive → ④ learn → commit.
- Planning is **rolling wave**: only the current and the next slice are split into changes. Later slices are one line each and get split when they start.
- Detail for every row lives in [CRM-TASK-PLAN.md](../CRM-TASK-PLAN.md), under the "TASK-PLAN days" listed. Read only those days, not the whole file.

> **Two kinds of day numbers.** "Our day" is the real working day in this repo (git commits, `docs/learn/day-NN`).
> "TASK-PLAN day" is the day number inside CRM-TASK-PLAN.md, which was sized for hand-coding. Older docs
> (`architecture.md`, `domain.md`, the ADRs) that say "Day 26" mean a **TASK-PLAN day**.
> Days 1–11 are the same in both.

Status: ✅ done · 🔨 in progress · ⬜ not started

## Phase 1: Backend foundation (done)

| Our day | What | PRD | TASK-PLAN days | Status |
|---|---|---|---|---|
| 1–11 | Docker stack, custom User, base models, DRF + error shape, JWT + cookie refresh, tests, Redis cache + login throttle | PRD-00, PRD-01 | 1–11 | ✅ |

## Setup: the spec-driven harness

These are docs and tooling, so most are not OpenSpec changes (OpenSpec specs describe system behaviour).

| Our day | What | PRD | Learning focus | Status |
|---|---|---|---|---|
| 12 | OpenSpec init, `openspec/config.yaml`, `CLAUDE.md` | PRD-00 | Spec-driven workflow, agent rules | ✅ |
| 13 | `docs/research/competitors.md`, `docs/prd.md`, this backlog, plan documents updated | PRD-00 | Product thinking, scope and non-goals | ✅ |
| 14 | Harness: 5 review agents (`.claude/agents/`), `.mcp.json` (Context7, Playwright; Node 20 path), `.claude/settings.json`, `docs/learn/skills-map.md`, OpenSpec standalone binary, `openspec config profile` to enable `verify`, `new`, `continue` | PRD-00 | Claude Code agents and MCP | ✅ |
| 15 | Baseline specs for what already exists: `auth`, `api-errors`, `health`, `rate-limiting` (checked by the spec-reviewer against the code and tests) | PRD-00, PRD-01 | OpenSpec format: requirements and WHEN/THEN scenarios, on code you already know | ✅ |
| 16 | **`add-quality-gates`**: ruff, mypy (django-stubs 5.2, drf-stubs 3.16), type hints for the existing code, `requirements-dev.txt`, ADR 006. Split at the spec gate (was 22 tasks) | PRD-00 | Py: type hints, generics, `TYPE_CHECKING`; linting vs formatting || ✅ |
| 17 | **`add-ci-workflow`**: GitHub Actions `backend` job (Postgres + Redis services, the 7 checks from Day 16), the Claude Code `ruff format` hook. The first change through all four gates *and* CI | PRD-00 | CI basics: jobs, steps, service containers, least-privilege token. Claude Code hooks || ✅ |

## Phase 2: Frontend foundation

| Our day | Change id | PRD | TASK-PLAN days | Learning focus | Status |
|---|---|---|---|---|---|
| 18 | `add-frontend-scaffold` | PRD-02 | 12 | TS: `tsconfig` strict, `interface` vs `type`. Vite in Docker, dev proxy, ESLint, Vitest || ✅ |
| 19 | `add-design-system` | PRD-02 | 13 | Tailwind, design tokens, shadcn/ui, light/dark | ⬜ |
| 20 | `add-app-shell` | PRD-02 | 14–15 | React Router layout routes, responsive nav. TS: typed Zustand store | ⬜ |
| 21 | `add-api-client-login` | PRD-01 | 16–17 | TS: unions, narrowing, `unknown` vs `any`, a type guard for `ApiError`. Accessible forms | ⬜ |
| 22 | `add-session-handling` | PRD-01 | 18 | Silent refresh, retry once on 401, route guards | ⬜ |
| 23 | `add-server-state` | PRD-02 | 19–20 | TanStack Query: server vs client state, query keys. The four UI states | ⬜ |
| 24 | `add-datatable-forms` | PRD-02 | 21–23 | TS: generics (`DataTable<T>`), `z.infer`. DRF: a small `PATCH /auth/me/`. Vitest + Testing Library | ⬜ |

**Follow-ups from Day 18** (small changes, scheduled with Day 19 or as their own short day):
- `add-ci-frontend-job`: an `npm ci` + the five frontend scripts in CI, with `concurrency`.
- A prettier format hook for `.ts`/`.tsx`, the same pattern as Day 17's ruff hook.
- Bind `web` and `db` to 127.0.0.1 in `docker-compose.yml` (today they listen on every interface).

After Day 22: **re-estimate.** Compare real days against this plan and update the milestones below.

## Slice 1: Companies & Contacts

| Our day | Change id | PRD | TASK-PLAN days | Learning focus | Status |
|---|---|---|---|---|---|
| 25 | `add-crm-core-models` | PRD-03, PRD-04 | 24–25 | Django: FK and `on_delete`, M2M, `JSONField`, indexes, custom QuerySet (`visible_to`), `bulk_create`. Py: descriptors behind model fields | ⬜ |
| 26 | `add-companies-contacts-api` | PRD-03 | 26–27 | Django: services, `transaction.atomic`. DRF: `ModelSerializer`, `ModelViewSet`, routers, `@action`, OpenAPI. TS: types generated from the schema | ⬜ |
| 27 | `add-list-filtering` | PRD-03, PRD-04 | 28–29 | DRF: django-filter, search, ordering. Django: `select_related` / `prefetch_related`, N+1, query-count tests | ⬜ |
| 28 | `add-contacts-list-ui` | PRD-03 | 30–31 | React: URL as state, `useQuery` with filters, debouncing | ⬜ |
| 29 | `add-contact-form-detail` | PRD-03 | 32–33 | React: react-hook-form + zod, async combobox, mutations and cache invalidation | ⬜ |
| 30 | `add-companies-ui` — **the developer writes this proposal** (`/openspec-new-change` + `/openspec-continue-change`, enabled on Day 14); the spec-reviewer gives feedback | PRD-03 | 34–35 | Writing a spec yourself; repeating a pattern without help | ⬜ |
| 31 | Slice 1 review: slice checklist, full security-auditor pass, mastery checkpoint (tutor), tag `slice-1-done` | PRD-03, PRD-04 | 36–37 | Review and consolidation | ⬜ |

## Later (one line each; split into changes when the slice starts)

| Slice / phase | PRD | TASK-PLAN days | Est. changes | Ends ≈ our day | Main learning |
|---|---|---|---|---|---|
| Slice 2: Pipeline & Deals | PRD-05 | 38–55 | ~9 | 40 | `select_for_update`, race-condition tests, append-only history, drag and drop, optimistic updates |
| Slice 3: Activities & Tasks | PRD-06 | 56–67 | ~6 | 46 | `CheckConstraint`, cursor pagination, annotations, timeline UI |
| Slice 4: Background jobs | PRD-07 | 68–74 | ~4 | 50 | Celery worker + beat in Docker, retries, idempotent tasks, Mailpit |
| Slice 5: Reports & Dashboard | PRD-08 | 75–86 | ~6 | 56 | `annotate` / `aggregate` / `F()`, caching and invalidation, charts, code splitting |
| Slice 6: Admin panel | PRD-09 | 87–98 | ~6 | 62 | DRF permissions, role-aware UI |
| Phase 4: Performance & hardening | PRD-10 | 99–104 | ~3 | 65 | `EXPLAIN`, indexes, trigram search, security pass, logging |
| Phase 5: Production | PRD-11 | 105–114 | ~5 | **≈ 71 → `v0.1.0` (MVP)** | Settings per environment, gunicorn, nginx, HTTPS, backups |
| ~~Phase 6: TypeScript migration~~ | — | ~~115–122~~ | 0 | — | Removed: TypeScript is used from Day 17 |
| Phase 7 → v1.0 CodeCanyon launch | PRD §6 | 123–221 | ~45 | ≈ 116 | See TASK-PLAN Phase 7 |
| Phases 8–19 → v2.0 | PRD §6 | 222–805 | ~260 | ≈ 376 | See TASK-PLAN |

**Milestones are estimates** (about 2–3 TASK-PLAN days per change). They are re-checked after Day 22 and at the end of each slice.
