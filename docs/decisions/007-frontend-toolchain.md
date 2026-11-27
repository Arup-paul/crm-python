# ADR 007: Frontend toolchain (Vite, React, TypeScript 6, ESLint, Prettier, Vitest) and package policy

- **Status:** Accepted
- **Date:** 2026-11-28
- **Change:** `add-frontend-scaffold` (our Day 18)

## Context

The CRM gets its React + TypeScript frontend. `CLAUDE.md` requires strict TypeScript from the first file (no `any`),
Docker for everything, and a frontend gate (`tsc`, `eslint`, `vitest`). Versions checked with `npm view` on 2026-11-28.

## Decision

| Package | Version | Why | Rejected |
|---|---|---|---|
| Node (image `node:26-alpine`) | 26 LTS | The current LTS; a small image; has a non-root `node` user with uid 1000 (same as the host user) | Node on the host (Docker-first rule) |
| `create-vite` (react-ts template) | 9.4.0 | The official, maintained starting point for Vite + React + TS | A hand-written config; Next.js (we need no server rendering; Django is the backend) |
| `vite` / `@vitejs/plugin-react` | 8.x / 6.x | Instant dev server with HMR, and a `server.proxy` for `/api` | webpack (slow, a lot of config) |
| `react` / `react-dom` | 19.x | The current major | — |
| **`typescript`** | **`~6.0.3`** | The newest version the lint stack supports: **typescript-eslint 8.74 declares `typescript >=4.8.4 <6.1.0`**. Tilde (`~`), so it can't jump to 6.1 or 7 | **TypeScript 7.0** (the Go-native compiler, `latest`): typescript-eslint doesn't support it yet. Re-check when it does, as its own change |
| `eslint` + `typescript-eslint` | 10.x + 8.74 | `recommendedTypeChecked`: type-aware rules (`no-floating-promises`, `no-unsafe-*`, `no-explicit-any`) | Style-only lint |
| `prettier` + `eslint-config-prettier` | 3.x | One formatter; the ESLint config turns off rules that would fight it | ESLint formatting rules |
| `vitest` | 5.x | Runs on Vite's own pipeline (the same config and transforms); Jest-compatible API | Jest + Babel (a second build setup) |

**Package policy**
- **npm**, which comes with Node. No second package manager to learn.
- **`package-lock.json` is committed**, and images and CI install with **`npm ci`**, so every install gets exactly the same
  tree. `npm install <pkg>` only when deliberately adding or upgrading a package.
- `package.json` keeps npm's `^` ranges (the lock pins exactly), except TypeScript (`~`), for the reason above.

**Dev server exposure:** the frontend port is published on **127.0.0.1 only** (`127.0.0.1:5173:5173`). Vite's dev server
isn't meant for a network (it has had file-read CVEs), and its proxy would give the LAN a path to the API.

## Consequences

- After changing `package.json`, refresh the `node_modules` named volume:
  `docker compose run --rm frontend npm ci`. A rebuild alone doesn't refresh a named volume.
- TypeScript stays one major behind until typescript-eslint supports 7. The upgrade is a deliberate change: TS 7, a
  newer typescript-eslint, and a full gate run.
- `any` is a lint error from the first file on (`no-explicit-any` in `recommendedTypeChecked`).
