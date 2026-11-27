# Tasks

> Backend baseline: the 7 backend checks pass, 55 passed, `web` running on :8000. Frontend commands run in Docker:
> `docker compose exec frontend npm run <script>`, or `docker compose run --rm frontend …` before the service is up.

## 1. ADR and scaffold

- [x] 1.1 Write `docs/decisions/007-frontend-toolchain.md`: Node 26 LTS, Vite 8, React 19, TypeScript `~6.0.3` (and why not 7: the typescript-eslint peer range), ESLint 10 + typescript-eslint `recommendedTypeChecked`, Prettier + eslint-config-prettier, Vitest 5, npm with a committed lock file and `npm ci`. Verify: every package is named with its version and the rejected alternative.
- [x] 1.2 Scaffold: `docker run --rm -u 1000:1000 -v "$PWD":/work -w /work node:26-alpine npm create vite@9.4.0 frontend -- --template react-ts --no-interactive`. Then pin `typescript` to `~6.0.3` and create the lock: `docker run --rm -u 1000:1000 -v "$PWD/frontend":/app -w /app node:26-alpine npm install`. Then remove the demo (counter, logos, `App.css`), add `noUncheckedIndexedAccess` to the app tsconfig, add `frontend/dist/` to `.gitignore`. Verify: `frontend/package.json` lists `typescript ~6.0.3`; `package-lock.json` exists; `git status` shows no `node_modules/` (ignored).

## 2. Docker

- [x] 2.1 Create `frontend/Dockerfile` and `frontend/.dockerignore` (design.md, Decision 3), and add the `frontend` service and the `frontend_node_modules` volume to `docker-compose.yml`. Verify: `docker compose build frontend` succeeds; `docker compose up -d frontend`; `curl -s localhost:5173/` returns the HTML page; `docker compose exec frontend stat -c %u /app/node_modules` prints 1000; port 5173 is bound to 127.0.0.1 only.
- [x] 2.2 `vite.config.ts`: `server` with `host`, `port 5173`, `strictPort`, and the `/api/` proxy to `API_PROXY_TARGET` (no `VITE_` prefix: those reach browser code); the Vitest `test` block. Verify: `curl -s localhost:5173/api/health/` returns `{"db":"ok","redis":"ok"}`, and `curl -s localhost:5173/api/nope/` returns the backend's JSON 404 (`not_found`).

## 3. Lint, format, test tooling

- [x] 3.1 ESLint + Prettier: `docker compose run --rm frontend npm install -D prettier eslint-config-prettier` (updates `package.json` and the lock); ESLint config with `recommendedTypeChecked`, `projectService`, `tsconfigRootDir`, `disableTypeChecked` for `**/*.js`, and `eslint-config-prettier` last; `.prettierrc`, `.prettierignore` (`package-lock.json`). Verify: `npm run lint` passes on the clean scaffold (including `eslint.config.js`).
- [x] 3.2 Vitest + scripts: `npm install -D vitest`; the npm scripts `typecheck`, `lint`, `format`, `format:check`, `test`, `build` (design.md, Decision 6); then `docker compose run --rm frontend npm ci` so the named volume matches the lock. Verify: each script runs; `npm run format` then `format:check` passes.

## 4. Start page

- [x] 4.1 `src/api/health.ts`: `Health`, `ServiceStatus`, `isHealth()`, `HealthResult`, `fetchHealth()` (design.md, Decision 5). Verify: `npm run typecheck` and `npm run lint` pass.
- [x] 4.2 `src/api/health.test.ts`: one test each for ok (200), degraded (503, names `redis`), unreachable on a network error, on a non-JSON body, on another status (500), on a 200 with the wrong shape, on a timeout (a 20 ms `timeoutMs`, because fake timers don't control `AbortSignal.timeout`), and a caller abort (rejects with `AbortError`, not `unreachable`). Verify: `npm run test` shows the 8 tests passing.
- [x] 4.3 `src/App.tsx` and `src/main.tsx`: the four states with a `switch` on `state` inside one persistent `<div role="status" aria-live="polite">`, the abort-safe effect (design.md, Decision 5), a `<button>` "Try again" that re-runs the call, `AbortController` cleanup, and the `TODO(add-server-state)` comment. Minimal CSS in `index.css` (readable at 375 px). Verify: typecheck, lint and format check pass.

## 5. Docs and permissions

- [x] 5.1 `CLAUDE.md`: the frontend commands, the frontend gate order (`typecheck → lint → format:check → test → build`), the named-volume note (`docker compose run --rm frontend npm ci` after a `package.json` change). Also change the gate text that says `tsc --noEmit` to `npm run typecheck` (with the template's solution-style tsconfig, a plain `tsc --noEmit` checks nothing). `.claude/settings.json`: allow `Bash(docker compose exec frontend npm run typecheck)`, `… lint`, `… format:check`, `… test`, `… build` (exact; not `format`, no `*`). Verify: the JSON parses; no new allow entry contains `*`.

## 6. Quality gate (②)

- [x] 6.1 Frontend gate: `typecheck`, `lint`, `format:check`, `test`, `build` in the container. Verify: each exits 0; write the test summary line in the day note.
- [x] 6.2 Backend gate: the 7 checks. Verify: each exits 0 (nothing in `backend/` changed).
- [x] 6.3 Prove the frontend check failures with temporary edits, undone right after: `const n: string = 1` (typecheck fails, file:line); `const x = [1][0]; x.toFixed()` (typecheck fails: possibly undefined); `let a: any` (lint fails, file:line); a badly formatted line (format check fails, names the file); a failing `expect` (test fails, names the test). Verify: each fails as the spec says; `git status` shows none of the edits afterwards.
- [x] 6.4 Browser check (Playwright MCP) at 375 px and 1280 px: the ok state (stack up); **no cross-origin requests** (`browser_network_requests` lists only `localhost:5173` URLs); **hot reload**: run `window.__hmr = 1` with `browser_evaluate`, edit the `<h1>` text in `src/App.tsx`, then the new text shows and `window.__hmr === 1` (no full reload), then undo the edit; **loading and hang**: `docker compose pause web`, open the page, snapshot the loading text inside `role="status"`, wait past 5 s, and the unreachable state appears; `docker compose unpause web`; **degraded**: stop `redis`, then "Try again"; **unreachable**: stop `web`, then "Try again"; "Try again" with the keyboard (Tab until focused, focus visible, Enter); no sideways scroll at 375 px (`document.documentElement.scrollWidth <= 375`); restart the stopped services. Verify: snapshots for each state, and no console errors other than the expected failed-resource line for `/api/health/` in the degraded and unreachable states.

## 7. Expert gate (③)

- [x] 7.1 Run `react-ts-expert` (the `frontend/` diff) and `security-auditor` (the Dockerfile, compose, proxy, settings change) in parallel, with the change id and the diff, not our conclusions. `django-drf-expert` is skipped (no backend diff). Verify: reports; real findings fixed; the developer sees the findings and the fixes.

## 8. Verify, archive, learn

- [x] 8.1 Run `openspec validate add-frontend-scaffold --strict` and `/openspec-verify-change`. Verify: both pass; each scenario maps to a test (4.2), a check proof (6.3), a curl check (2.2) or a browser check (6.4).
- [x] 8.2 Run `/openspec-archive-change` and add a `CHANGELOG.md` entry. Verify: `openspec list --specs` shows `web-client`, and `quality-checks` has the frontend requirement.
- [x] 8.3 Write `docs/learn/day-18-frontend-scaffold.md` (with "Expert lens" and a "TypeScript inside React" section in place of "Python inside Django"); update `docs/learn/skills-map.md`, `docs/learn/README.md`, `docs/learning-log.md`; mark Day 18 ✅ in `docs/backlog.md` and add rows for the two follow-ups (CI frontend job, prettier hook). Verify: the links resolve.

## Workflow follow-up

- Commit `day 18: frontend scaffold` only when the developer says so.
