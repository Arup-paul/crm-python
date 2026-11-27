# Day 18 — Frontend scaffold: React + TypeScript in Docker

## Today in one minute

- **`frontend/`**: Vite 8 + React 19 + **TypeScript 6** (`strict`, `noUncheckedIndexedAccess`), running in Docker at
  **http://localhost:5173**. It hot-reloads, and `/api/` is proxied to Django, so there is no CORS.
- **The start page** shows the backend's health in four states: loading, ok, degraded and unreachable. It's the first
  typed API call, with `fetchHealth()` returning a **discriminated union**.
- **Frontend gate**: `typecheck → lint → format:check → test → build`. Lint is type-aware, `any` is an error, and warnings
  fail too. **10 unit tests.**
- **The template had moved**: create-vite 9.4 now ships TypeScript 7 + oxlint. You chose to keep **TS 6 + ESLint**,
  because typescript-eslint doesn't support TS 7 yet (ADR 007).
- **Real bugs found today**, none of them by the compiler:
  - the proxy would have answered 400 (spec gate);
  - "Try again" lost keyboard focus, and the status colours had 2.3:1 contrast (expert gate);
  - a stale Vite pre-bundle gave a blank page (browser check).

---

## The big picture

```
 browser ── http://localhost:5173 ──▶ frontend container (Vite dev server, user `node`)
                                       ├─ /src/*.tsx → transformed on the fly, swapped in place (HMR)
                                       └─ /api/*  ──proxy──▶ web:8000 (Django)   Host stays localhost:5173
```

> **Think of the dev proxy as a receptionist.** The browser only ever talks to one desk (`localhost:5173`). Questions
> about `/api/` are walked to the back office (Django) and the answer is brought back. To the browser it's all one
> building, so no "cross-origin" rules apply. In production, nginx plays the same receptionist.

---

## Part 1 — TypeScript ideas you met today

| Idea | Where | In one line |
|---|---|---|
| `strict` | tsconfig | `null` and `undefined` must be handled; no hidden `any` |
| `noUncheckedIndexedAccess` | tsconfig | `xs[0]` is `T \| undefined`, so check before you use it (the proof gave `TS2532`) |
| `interface` vs `type` | `FetchHealthOptions` vs `ServiceStatus`, `HealthResult` | `interface` for object shapes you may extend; `type` for unions and derived types |
| **Structural typing** | `isHealth` | TS compares shapes, so `as Health` "fits" anything. JSON must be *checked* |
| `unknown` + type guard | `isHealth(x: unknown): x is Health` | The one gate where outside data becomes typed |
| **Discriminated union** | `HealthResult`, `ViewState` | One `state` field picks the case; `switch` narrows it; impossible combinations can't exist |
| `never` + `assertNever` | `message()` | Add a fifth state and forget it, and it's a compile error |
| `as const` + derived types | `SERVICES`, `Service`, `Health` | One runtime list, types derived from it, so they can't drift apart (expert-gate fix) |

The expert-gate fix in code:
```ts
export const SERVICES = ["db", "redis"] as const;   // readonly ["db", "redis"]
export type Service = (typeof SERVICES)[number];      // "db" | "redis"
export type Health = Record<Service, ServiceStatus>;  // { db: ...; redis: ... }
```
Before, `Health` was an `interface` and `SERVICES` a separate hand-kept list. Add `celery` to the interface, forget the
list, and the guard would still say "yes, this is a Health", and `health.celery` would be `undefined` at runtime.
**A type guard is a promise you make to the compiler, and the compiler never checks it.** So build it from the same list
the type comes from.

---

## Part 2 — The page and its four states

```tsx
type ViewState = { state: "loading" } | HealthResult;   // one value: never "loading AND error"

<p role="status">{message(view)}</p>                     // one live region, in every state
{(ok or degraded) && <ServiceList …/>}
{showTryAgain && <button aria-disabled={loading} onClick={tryAgain}>Try again</button>}
```

| Decision | Why |
|---|---|
| `AbortController` in the effect, cleanup aborts | Unmount and StrictMode's double effect cancel the old call. Seen live: request 1 `ERR_ABORTED`, request 2 `200` |
| `fetchHealth` throws only on *our* abort | A cancelled call is never shown as "unreachable" |
| 5 s timeout (`AbortSignal.any([signal, AbortSignal.timeout(…)])`) | A hanging backend ends as "did not answer in time", not as eternal loading |
| Status **and** body must agree | "200 but Redis down" is a broken contract, so it's shown as unexpected, not as "ok" |
| One persistent `role="status"` holding only the message | Screen readers announce only *changes inside an existing* live region; the whole region is re-read |
| **"Try again" stays mounted while loading** | If React unmounts the focused button, focus falls to `<body>`. Proven: the same DOM node keeps focus, with `aria-disabled="true"` |

**The documented exception:** the health result lives in `useState`. The State rules say server data belongs in
TanStack Query. This is allowed until Day 23, which replaces the effect with `useQuery` (see the `TODO(add-server-state)`
comment). The `fetchHealth({ signal })` signature already matches `queryFn: ({ signal }) => …`.

---

## Part 3 — Docker for a Node project

```dockerfile
FROM node:26-alpine
WORKDIR /app
RUN chown node:node /app
USER node                                   # everything below as uid 1000, the same as you
COPY --chown=node:node package.json package-lock.json .npmrc ./
RUN npm ci                                  # exact tree from the lock; .npmrc: ignore-scripts=true
COPY --chown=node:node . .
```
compose: `./frontend:/app` (the live source) + **`frontend_node_modules:/app/node_modules`** (a named volume).

| Trap | What happens | Rule |
|---|---|---|
| `npm ci` as root | The volume is seeded root-owned, so Vite can't write `node_modules/.vite` (EACCES) | `USER node` *before* `npm ci` |
| The named volume keeps its first contents | `docker compose build` doesn't refresh it | After a `package.json` change: `docker compose run --rm frontend npm ci` |
| **`npm ci` while the dev server runs** (hit today) | The pre-bundle is stale, you get `504 Outdated Optimize Dep`, and a **blank page** | Then `docker compose restart frontend` |
| Install scripts | A dependency's `postinstall` could run code during `npm ci` | `.npmrc` `ignore-scripts=true` (it also skips `pre`/`post` hooks of `npm run`) |
| `VITE_*` env names | Vite puts them into browser code | Server-only config has no prefix: `API_PROXY_TARGET` |

---

## Part 4 — The proxy and the `Host` header (spec-gate finding, proven)

```ts
proxy: { "/api/": { target: process.env.API_PROXY_TARGET ?? "http://localhost:8000" } }   // no changeOrigin
```
`changeOrigin: true` rewrites `Host` to `web:8000`. Django's `ALLOWED_HOSTS` doesn't know that name:
`curl -H 'Host: web:8000' …` gives **400**, and `Host: localhost:5173` gives **200**. Keeping the browser's `Host` also
makes `Origin` and `Host` match, which Django's CSRF check needs on Day 21. And Vite itself rejects a foreign `Host` with
403, which blocks DNS-rebinding attacks (checked by the security auditor).

---

## What the gates found

**① Spec gate (16 findings):**
- the proxy would have answered 400 (above);
- `node_modules` would have been owned by root;
- no task created the lock file;
- `eslint.config.js` isn't in any tsconfig;
- `test:` needs the Vitest type reference;
- StrictMode would have logged "Uncaught AbortError";
- there was no timeout;
- the live region unmounted;
- three scenarios had no proof;
- the `VITE_` env name;
- the port would have been on every interface.

**While building:**
- the template's TS 7 + oxlint (your call: TS 6 + ESLint);
- no `"strict"` in the template;
- `allowDefaultProject` broke on `import.meta.dirname`, so type-aware lint is now off for `.js`;
- fake timers don't drive `AbortSignal.timeout`, so the timeout is a `timeoutMs` option;
- type-aware lint caught two `any`s in my *tests*;
- the blank page;
- "cannot be reached. could not be reached".

**③ Expert gate:**

| Finding | Fix |
|---|---|
| "Try again" loses keyboard focus on retry | The button stays mounted (`aria-disabled`) |
| `darkorange` on white is 2.3:1; dark mode about 3.6:1 | AA colours for both schemes: 6.0–11.2:1 |
| ESLint exits 0 on warnings (`exhaustive-deps` is a warning) | `eslint . --max-warnings 0` |
| The type guard could lie (a hand-kept `SERVICES`) | Types derived from `as const` |
| Non-JSON reported as "no connection"; status and body could disagree | Parse separately; status and body must match |
| The live region re-read the list and the button | It holds only the message |
| Tests asserted too little; `afterEach(restoreAllMocks)` did nothing | Exact `reason`s; the signal is checked; one cleanup mechanism (`unstubGlobals`) |
| The allow-listed `npm run` runs what `package.json` says (security) | **You chose:** editing `frontend/package.json`, `*.config.*`, `.npmrc` and `Dockerfile` always asks |
| `.dockerignore` didn't block `.env.local`; install scripts could run (security) | A fuller `.dockerignore`; `ignore-scripts=true` |
| `web` and `db` publish on every interface (security, older) | A backlog follow-up |

> **Note on the `ask` rule:** it guards the Edit and Write tools. Editing those files through a shell command would
> get around it, so the agent edits them only with Edit/Write.

---

## Scenario → proof table

| Spec / scenario | Proof |
|---|---|
| **web-client** The app loads | `curl localhost:5173/`; browser |
| An API call goes through the web app's origin | `curl …/api/health/` = the backend's JSON; browser: every request `localhost:5173` |
| Unknown API path | `curl …/api/nope/` = the backend's JSON 404 `not_found` |
| Editing a component | `window.__hmr` survives an `<h1>` edit (no full reload) |
| Loading | `docker compose pause web`: "Checking the backend…" in `role="status"` |
| Backend healthy | unit test + browser at 1280 px |
| A service is down | unit test + browser (Redis stopped): "Redis is down" + Try again |
| Backend unreachable | 4 unit tests + browser (`web` stopped, proxy 502) |
| Backend hangs | unit test (20 ms) + browser (paused `web`, unreachable after 5 s) |
| Trying again | browser: mouse and keyboard |
| Keyboard only | browser: Tab → visible 3 px focus → Enter; focus stays on the same node during loading |
| Narrow screen | browser: `scrollWidth` 375 at 375 px |
| **quality-checks** Clean frontend passes every check | 5 of 5 exit 0 |
| Type error | `TS2322` at `tmp1.ts(1,14)`; `TS2532` possibly undefined |
| Explicit any | `no-explicit-any` at `1:15` |
| Unformatted file | `[warn] src/tmp4.ts` |
| Failing test | `× fails on purpose` |

---

## Expert lens

- **React keeps DOM nodes by position and type.** When a different element renders in the same place, the old node is
  removed, *and focus with it*. To keep focus, keep the element mounted and change its props.
- **A live region must exist before its content changes.** Mounting a new `role="status"` element announces nothing.
- **A lint gate is only as strict as its exit code.** Many presets use `warn` for useful rules; agents and CI need
  `--max-warnings 0`.
- **Allow lists and config files are one system.** "Allow `npm run lint`" means "allow whatever `package.json` says
  `lint` is". Guard the files that define the command, not only the command.
- **The template is a moving target.** It switched compiler and linter between planning and applying. Read what a
  generator produced before trusting the plan.

---

## TypeScript inside React

**Why `useEffect` needs the abort:**
```tsx
useEffect(() => {
  const controller = new AbortController();
  fetchHealth({ signal: controller.signal })
    .then((r) => { if (!controller.signal.aborted) setView(r); })
    .catch(() => { /* only our own abort reaches here */ });
  return () => controller.abort();          // runs on unmount, and before the next run of the effect
}, [attempt]);                              // changing `attempt` re-runs it: that's "Try again"
```
In development, StrictMode mounts, unmounts and remounts once, to show effects that don't clean up. Without the abort,
two calls would race and the slower one could overwrite the newer result.

**Typing props inline:** `function ServiceList({ health }: { health: Health })` destructures and types the props in one
step. Once a component has several props, an `interface ServiceListProps` reads better.

**`Record<Service, string>` makes the label map complete:** add `"celery"` to `SERVICES`, and `SERVICE_NAMES` fails to
compile until it gets a label too.

---

## Problems we hit

| Problem | Cause | Fix |
|---|---|---|
| The template generated TS 7 + oxlint | create-vite 9.4 changed its defaults | Kept TS 6 + ESLint (your choice, ADR 007) |
| `no-unsafe-assignment` in `eslint.config.js` | `allowDefaultProject` has no Node types, so `import.meta.dirname` is an error type | `disableTypeChecked` for `**/*.js` |
| Blank page, `504 Outdated Optimize Dep` | `npm ci` in another container changed `node_modules` under the running server | `docker compose restart frontend` |
| The timeout test needs fake timers | They don't control `AbortSignal.timeout` | A `timeoutMs` option, 20 ms in the test |
| `expect.anything()` / `expect.any()` flagged as `any` | Vitest matchers return `any` | Narrow and assert real values (`mock.calls[0]`) |
| "cannot be reached. could not be reached" | The reason text repeated the message | Reasons say *why* |
| The 1280 px "ok" check failed once | "Try again" clicked while runserver was still booting | Wait until `web` answers, then retry |

---

## New words

| Word | Meaning |
|---|---|
| **Vite / HMR** | The dev server and build tool; Hot Module Replacement swaps changed code in a running page |
| **Dev proxy** | The dev server forwards `/api/` to the backend: one origin, no CORS |
| **CORS** | The browser's rule that blocks reading responses from another origin unless that origin allows it |
| **Named volume** | Docker storage managed by Docker (here: `node_modules`), kept across rebuilds |
| **Lock file** | `package-lock.json`: the exact version of every package; `npm ci` installs exactly that |
| **Type guard** | A function `x is T` whose `true` narrows the type |
| **Discriminated union** | A union whose members share a literal field (`state`) that tells them apart |
| **Live region** | A page area (`role="status"`) whose changes screen readers announce |
| **StrictMode** | A development check that runs effects twice to catch missing cleanup |
| **WCAG AA contrast** | At least 4.5:1 between text and background for normal text |

---

## Files changed today

| File | What |
|---|---|
| `frontend/` | New: the Vite project, `src/api/health.ts` + tests, `App.tsx`, `main.tsx`, `index.css`, `vite.config.ts`, `eslint.config.js`, `.prettierrc`, `.prettierignore`, `.npmrc`, `Dockerfile`, `.dockerignore`, `package-lock.json` |
| `docker-compose.yml` | The `frontend` service (127.0.0.1:5173) and the `frontend_node_modules` volume |
| `docs/decisions/007-frontend-toolchain.md` | New ADR |
| `CLAUDE.md` | The frontend gate, commands, the named-volume rule, the `ask` rule for config files |
| `.claude/settings.json` | 5 exact frontend gate commands allowed; 8 `ask` rules for frontend config files |
| `.gitignore` | `.playwright-mcp/` |
| `openspec/specs/web-client/`, `openspec/specs/quality-checks/` | New spec, plus the "Frontend checks" requirement (written by the archive) |

---

## Check yourself

<details>
<summary>1. Why must <code>fetchHealth</code> check the JSON with a type guard instead of <code>as Health</code>?</summary>

TypeScript's types disappear at runtime and are structural: `as Health` tells the compiler to trust you, and proves
nothing about what the server sent. The guard checks the real value, so the type is true.
</details>

<details>
<summary>2. Why does "Try again" stay on the page (disabled) while loading?</summary>

If React stops rendering the focused button, it removes the DOM node, and focus falls to `<body>`. A keyboard or
screen-reader user would have to Tab from the top again. Keeping the same element mounted keeps focus on it.
</details>

<details>
<summary>3. What does <code>changeOrigin: true</code> break, and why?</summary>

It rewrites the `Host` header to `web:8000`. Django's `ALLOWED_HOSTS` doesn't contain that, so it answers 400, and later
`Origin` and `Host` wouldn't match for CSRF.
</details>

<details>
<summary>4. Why does a named volume "hide" <code>node_modules</code> from the bind mount?</summary>

Two mounts cover the same path. The more specific `/app/node_modules` volume is mounted on top of the `./frontend:/app`
bind mount, so the container sees its own Linux-installed packages, not the host folder.
</details>

<details>
<summary>5. Why a separate <b>degraded</b> state instead of folding a 503 into "unreachable"?</summary>

The user can do different things. Degraded means the backend answers and says which part is broken, so wait or report
"Redis is down". Unreachable means no usable answer at all, so check the connection or whether the server runs.
</details>

<details>
<summary>6. Why does <code>npm run lint</code> need <code>--max-warnings 0</code>?</summary>

ESLint exits 0 when there are only warnings, and rules like `react-hooks/exhaustive-deps` are warnings by default. So a
missing effect dependency would pass the gate silently.
</details>
