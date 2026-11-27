# Proposal

**Serves:** PRD-02 (app shell and design system: the frontend foundation every screen builds on).
**Backlog row:** Our Day 18, `add-frontend-scaffold`. TASK-PLAN reference: Day 12 (React with Vite in a container).

## Why

There is no frontend yet. Every later frontend change (design system on Day 19, app shell on Day 20, login on Day 21)
needs the same base: a React + TypeScript project running in Docker, a dev server that reaches the Django API
without CORS, and frontend checks that work like the backend gate. Setting these rules now, on an empty project,
costs almost nothing. Adding strict typing or lint rules to a grown codebase costs days.

## What Changes

- **`frontend/`**: a Vite + React + TypeScript project (from the official `react-ts` template), in `strict` mode with
  `noUncheckedIndexedAccess`.
- **`frontend/Dockerfile`** and a **`frontend` service** in `docker-compose.yml`:
  - It runs on Node 26 LTS as the image's non-root `node` user.
  - `node_modules` lives in a named volume, and the source is bind-mounted, so edits hot-reload.
  - The dev server is at http://localhost:5173.
- **Dev proxy**: Vite forwards `/api/*` to `http://web:8000`, so the browser only ever talks to one origin and the
  backend needs no CORS.
- **A start page** showing the backend's health (`/api/health/`) in the four UI states: loading, ok, degraded and
  unreachable. It's the first real API call from the frontend, through a typed `fetchHealth()` that returns a
  discriminated union.
- **Frontend checks**, one npm script each: `typecheck` (`tsc -b --noEmit`), `lint` (ESLint with typescript-eslint,
  type-aware, `any` forbidden), `format:check` (Prettier) and `test` (Vitest). There are unit tests for `fetchHealth()`.
- **ADR 007**: the frontend toolchain, versions and package policy. TypeScript is **6.0**, not 7: typescript-eslint 8.74
  supports `<6.1`.
- `CLAUDE.md`: the frontend commands and the frontend gate. `.claude/settings.json`: the exact frontend gate commands
  on the allow list (no wildcards, Day 17's rule).

## Capabilities

### New Capabilities
- `web-client`: how the browser app is served in development, how it reaches the API, and what the start page shows
  about the backend's health.

### Modified Capabilities
- `quality-checks`: adds a "Frontend checks" requirement (typecheck, lint, format, tests), next to the backend checks.

## Out of scope

- Tailwind, shadcn/ui and design tokens (Day 19), the app shell and routing (Day 20), login (Day 21).
- TanStack Query (Day 23). The start page fetches inside `useEffect` for now, as a documented exception to the
  "server state lives in TanStack Query" rule (design.md Decision 5). Day 23 replaces it.
- The **CI frontend job** and a format hook for `.ts`/`.tsx`. They need a backlog row of their own (proposed in
  design.md, "Follow-ups").
- A production build or image for the frontend (Phase 5). `npm run build` must succeed, but nothing serves it.
- Testing Library and component tests (Day 24, `add-datatable-forms`). The four UI states are checked in a real
  browser today (Playwright MCP).

## Impact

- New: `frontend/` (Vite project, `Dockerfile`, `.dockerignore`, `package-lock.json`), `docs/decisions/007-frontend-toolchain.md`.
- Changed: `docker-compose.yml` (the `frontend` service and a `frontend_node_modules` volume), `CLAUDE.md`,
  `.claude/settings.json` (allow list), `.gitignore` (`frontend/dist/`).
- Backend: no change. The backend gate must still pass.
- Needs `web` running. Port 8000 is now free (the other project is stopped), and port 5173 is free.
