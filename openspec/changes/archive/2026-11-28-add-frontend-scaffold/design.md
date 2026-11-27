# Design

## Context

- There is no `frontend/` folder. The backend runs in compose as `web` (Django runserver on 8000, now reachable again,
  because the other project that held port 8000 is stopped).
  `/api/health/` answers `200 {"db": "ok", "redis": "ok"}` or `503` with the failing service set to `"error"`.
- The host user is uid 1000. The official `node` image has a non-root `node` user, also uid 1000, so files created in
  the container belong to the developer.
- Versions on 2026-11-28 (`npm view`): Node 26.13.1 (LTS image), create-vite 9.4.0, Vite 8.4.0, React 19.3.1,
  @vitejs/plugin-react 6.3.0, ESLint 10.16.0, typescript-eslint 8.74.0, Vitest 5.1.2, Prettier 3.10.1.
- **TypeScript:** `latest` is 7.0.2 (the Go-native compiler), but **typescript-eslint 8.74 declares `typescript >=4.8.4
  <6.1.0`**. So the newest version the lint stack supports is **6.0.3**.
- `CLAUDE.md` state rules: server data lives in TanStack Query (Day 23). Day 17's rule: the allow list has exact
  commands only.
- Ports: 5173 is free.

## Goals / Non-Goals

**Goals:**
- `docker compose up -d` starts the frontend at :5173, with hot reload, and with `/api` proxied to `web`.
- Strict TypeScript and type-aware lint from the very first file, so `any` can never get in.
- Four frontend checks, one npm script each, run the same way as the backend gate.

**Non-Goals:**
- Styling and design tokens (Day 19), routing (Day 20), server-state library (Day 23), component tests (Day 24), CI
  frontend job (a follow-up).

## Concepts

| Concept | What it is | Why it's the idiomatic choice | The shortcut it replaces |
|---|---|---|---|
| **Vite dev server + HMR** | Serves source as native ES modules, and swaps changed modules in the running page (Hot Module Replacement) | Instant start; state survives an edit | Rebuilding a bundle on every change |
| **Dev proxy** (`server.proxy`) | Vite forwards `/api/*` to `http://web:8000` | One origin for the browser: no CORS in dev, and the same relative URLs as in production behind nginx | Hard-coding `http://localhost:8000` and enabling CORS |
| **`node_modules` in a named volume** | The bind mount brings in the source; a named volume holds the installed packages | Linux-built packages stay in Linux, and the host folder stays clean | Installing on the host (needs the right Node on the host) |
| **`strict` + `noUncheckedIndexedAccess`** | `strict` turns on null checks and implicit-`any` errors; the second makes `arr[0]` be `T \| undefined` | Catches the most common runtime crash (`undefined` access) at compile time | Assuming an index exists |
| **`interface` vs `type`** | Both describe object shapes. `interface` can be extended and merged; `type` can also express unions, intersections and mapped types | Use `interface` for object shapes you may extend (props, API objects) and `type` for unions such as `HealthResult` | — |
| **Structural typing** | TypeScript compares shapes, not names: any object with the right fields fits | That's why we must *check* JSON at runtime, because a cast "fits" without proof | Trusting `as Health` |
| **Discriminated union** | `{ state: "ok", … } \| { state: "degraded", down: … } \| { state: "unreachable" }`, with a shared literal field | `switch (result.state)` narrows each branch, and the compiler checks that every case is handled | Booleans like `isError` and `isLoading` that can contradict each other |
| **Type guard** (`x is Health`) | A function whose `true` result narrows the type | The one place that turns `unknown` JSON into a typed value | `as` casts |
| **Type-aware lint** | typescript-eslint rules that use the type checker (`no-floating-promises`, `no-unsafe-*`) | They find real bugs: a forgotten `await`, unsafe `any` flowing in | Style-only lint |
| **Vitest** | A test runner on Vite's pipeline (same config, same transforms) | No second build setup; Jest-compatible API | Jest + Babel config |

## Decisions

### 1. Scaffold with the official template, then tighten
- Run `npm create vite@9.4.0 frontend -- --template react-ts --no-interactive` in a throwaway `node:26-alpine`
  container as uid 1000 (no Node on the host needed). It writes files only; a separate `npm install` creates
  `package-lock.json`.
- Then: pin `typescript` to `~6.0.3`, add `noUncheckedIndexedAccess`, switch ESLint to typescript-eslint's
  **`recommendedTypeChecked`** with `parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname }`, and
  `tseslint.configs.disableTypeChecked` for `**/*.js`. The config file itself is in no tsconfig. The first plan,
  `allowDefaultProject`, gave it a default project without Node's types, so `import.meta.dirname` failed
  `no-unsafe-assignment` (found while applying), and add Prettier with `eslint-config-prettier`
  (so lint and format never fight) and Vitest.
- Remove the template's demo (counter, logos, `App.css`). Keep `index.css` minimal: real styling arrives on Day 19.
- *Alternative:* hand-write the config. Rejected, because the template is maintained alongside Vite and tracks its
  defaults.

### 2. Package policy (ADR 007)
- **`package-lock.json` is committed, and installs use `npm ci`**, so every install gets the exact same tree.
- `package.json` keeps npm's `^` ranges, except TypeScript `~6.0.3`, so it can't jump to 6.1 or 7 past typescript-eslint.
- npm, not pnpm or yarn: it comes with Node, and there's one tool fewer to learn.
- *Rejected:* TypeScript 7 now (the lint stack doesn't support it; revisit when typescript-eslint does), and exact pins
  everywhere (the lock file already pins exactly).

### 3. Docker and compose
`frontend/Dockerfile` (dev only):
```dockerfile
FROM node:26-alpine
WORKDIR /app
RUN chown node:node /app
USER node
COPY --chown=node:node package.json package-lock.json ./
RUN npm ci
COPY --chown=node:node . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
```
- **`node_modules` must belong to `node`** (spec-gate finding): the empty named volume is seeded from the image, with
  the image's ownership. If `npm ci` ran as root, Vite couldn't write `node_modules/.vite`, and `tsc -b` couldn't write
  its build info. So `/app` is `chown`ed and everything runs after `USER node`.
- compose `frontend`:
  - `build: ./frontend`, `ports: ["127.0.0.1:5173:5173"]`: localhost only. The dev server has had file-read CVEs,
    and the proxy would give the LAN a path to the API (`web`'s `8000` on all interfaces is a follow-up)
  - volumes `./frontend:/app` and `frontend_node_modules:/app/node_modules`
  - `depends_on: [web]`, with `environment: {API_PROXY_TARGET: http://web:8000}`
- **The named-volume trap:** a named volume keeps its first contents. After `package.json` changes, run
  `docker compose run --rm frontend npm ci` (or remove the volume), not only `build`. This goes in `CLAUDE.md`.
- `frontend/.dockerignore`: `node_modules`, `dist`.

### 4. `vite.config.ts`
- `/// <reference types="vitest/config" />` on line 1, so the `test` key type-checks under `tsc -b`.
- `server: { host: true, port: 5173, strictPort: true, proxy: { "/api/": { target: process.env.API_PROXY_TARGET ??
  "http://localhost:8000" } } }`.
  - **No `changeOrigin`** (spec-gate finding, confirmed): it would rewrite `Host` to `web:8000`, which isn't in
    `ALLOWED_HOSTS`, so Django answers 400 (checked: `Host: web:8000` → 400, `Host: localhost:5173` → 200). Without it,
    `Host` stays `localhost:5173`, and `Origin` and `Host` match for Django's CSRF check on Day 21.
  - The key is `"/api/"` with the slash, so `/apiary` isn't proxied.
  - `API_PROXY_TARGET`, **not `VITE_…`**: Vite exposes every `VITE_*` variable to browser code.
- `test: { environment: "node", unstubGlobals: true }`. The unit tests need no DOM (so no jsdom yet), and
  `unstubGlobals` undoes each `vi.stubGlobal("fetch", …)` after the test.

### 5. The start page and `fetchHealth()`
- `src/api/health.ts`:
  - `interface Health { db: ServiceStatus; redis: ServiceStatus }`, with `type ServiceStatus = "ok" | "error"`.
  - `function isHealth(x: unknown): x is Health`
  - `type HealthResult = { state: "ok"; health: Health } | { state: "degraded"; health: Health; down: (keyof Health)[] } | { state: "unreachable"; reason: string }`
  - `async function fetchHealth(signal?: AbortSignal): Promise<HealthResult>`:
    - 200 + a valid body → `ok`;
    - 503 + a valid body → `degraded`, listing the keys that aren't `"ok"`;
    - anything else (network error, another status, non-JSON, wrong shape) → `unreachable`.
    - It calls `fetch` with `signal: AbortSignal.any([signal, AbortSignal.timeout(5000)])`. A **timeout** (5 s, a hanging
      backend) maps to `unreachable`.
    - It **never throws**, except when the *caller's* signal aborted. Then it rethrows the `AbortError`, so a cancelled
      call never shows up as "unreachable".
- `src/App.tsx`: `type ViewState = { state: "loading" } | HealthResult`. A `useEffect` with an `AbortController` (it
  cancels on unmount and under StrictMode's double effect) and a `retry` counter in the dependency list. The effect does
  `fetchHealth(signal).then(r => { if (!signal.aborted) setView(r) }).catch(e => { if (!signal.aborted) throw e })`,
  so only *our own* abort is swallowed, and StrictMode leaves no "Uncaught AbortError" in the console. The UI is a
  `switch` on `state`, rendered **inside one persistent `<div role="status" aria-live="polite">`** that exists in every
  state. A live region must exist *before* its content changes, or screen readers announce nothing:
  - **loading:** the loading text inside that region;
  - **degraded / unreachable:** a real `<button>` "Try again", keyboard-operable by default.
- **The documented exception:** this is server state in `useState`, which the state rules say belongs in TanStack
  Query. It's allowed here because the query library is Day 23's change. That change moves `fetchHealth` behind
  `useQuery` and deletes the effect. A `// TODO(add-server-state)` comment marks it.
- Unit tests (`src/api/health.test.ts`): ok, degraded, a network error, non-JSON, another status, the wrong shape, a
  timeout (a `timeoutMs` parameter, default 5000, set to 20 ms in the test: Vitest's fake timers don't control
  Node's `AbortSignal.timeout`; found while applying), and a caller abort (rejects with `AbortError`, not `unreachable`). `fetch` is stubbed with
  `vi.stubGlobal`.

### 6. Frontend checks and commands
- npm scripts: `typecheck` = `tsc -b --noEmit`, `lint` = `eslint .`, `format` = `prettier --write .`,
  `format:check` = `prettier --check .`, `test` = `vitest run`, `build` = `tsc -b && vite build` (from the template).
- Gate order (cheap first): `typecheck` → `lint` → `format:check` → `test` → `build`.
- `CLAUDE.md`: `docker compose exec frontend npm run <script>`.
- `.prettierignore`: `package-lock.json` (npm writes it; Prettier already skips what `.gitignore` lists).
- Allow list (exact): `Bash(docker compose exec frontend npm run typecheck)`, `… lint`, `… format:check`, `… test`,
  `… build`. **Not `format`**, because it writes files, and **not `npm run *`**.

## Permissions and error cases

- No API or permission change. The proxy forwards cookies, so Day 21's refresh cookie on `/api/v1/auth/` will work
  from :5173 without CORS.
- Error cases are the start page's degraded and unreachable states, plus the check failures in the spec. Task 6.3 proves
  each one.

## Data model and migrations

None.

## Risks / Trade-offs

- **[A template version drifts from this design]** → Apply-time differences (file names, ESLint config shape) are
  followed as the template has them, and written down in the day note.
- **[Hot reload over a bind mount]** → On Linux, inotify works through bind mounts. If it doesn't, set
  `server.watch.usePolling`, at the cost of CPU.
- **[The named volume holds stale packages]** → Documented, and the fix is one command.
- **[TypeScript 6 vs 7]** → We stay one major behind until typescript-eslint supports 7. Recorded in ADR 007, with the
  check to do.
- **[The `useEffect` fetch gets copied as a pattern]** → It's marked with the TODO and the design reference; Day 23
  removes it.

## Changed at the expert gate (react-ts-expert, security-auditor)

- **The Health type is derived from one runtime list**: `SERVICES = ["db", "redis"] as const`, `Service`, and `Health =
  Record<Service, ServiceStatus>`. A hand-kept list next to an `interface` could drift, and then the type guard would lie.
- **`fetchHealth({ signal, timeoutMs })`** takes an options object (an `interface`), which matches TanStack Query's
  `queryFn: ({ signal }) => …` on Day 23. A non-JSON body is "an unexpected answer (HTTP n)", not "no connection".
  **Status and body must agree**: a 200 with a service down, or a 503 with everything ok, is unexpected.
- **"Try again" stays mounted** (`aria-disabled` while loading), so keyboard focus isn't lost on retry. The
  `role="status"` region holds only the one-line message.
- **Contrast:** the status colours are at least 6:1 in light and dark mode (they were 2.3:1 with `darkorange`).
- **`lint` is `eslint . --max-warnings 0`**: `react-hooks/exhaustive-deps` is a warning, and warnings exited 0.
- **`frontend/.npmrc` sets `ignore-scripts=true`** (no dependency install scripts; it holds no secrets and never may), and
  `.dockerignore` keeps `.env*`, `*.local`, keys and `.git` out of the image.

## Follow-ups (need backlog rows)

- **Bind `web` and `db` to 127.0.0.1** (`"127.0.0.1:8000:8000"`, `"127.0.0.1:5433:5432"`): today they listen on every
  interface, and Postgres is open to the LAN (security-auditor).

- **CI frontend job:** `npm ci` plus the five scripts, with `concurrency`. It fits naturally with Day 19 or as its own
  small change.
- **A format hook for `.ts`/`.tsx`:** the same pattern as Day 17's ruff hook, running `prettier --write` on the edited file.
