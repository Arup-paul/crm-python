# Skills map

What I know so far, topic by topic, and where it was learned. The agent updates this at the end of every day
(④ Learn); the `tutor` agent checks it at the end of each slice and proposes changes.

## Levels

| Level | Means | Evidence needed |
|---|---|---|
| **seen** | It is in the code; I saw it go by | — |
| **explained** | It was explained to me while building, and I followed | A day note covers it |
| **explain-back** | I explained it correctly in my own words | My answer to a "why" question or a tutor checkpoint |
| **expert** | I used it without help, or spotted it in a review | A spec/code I wrote, or a review finding I caught |

Levels only go up with evidence. An honest "seen" is more useful than a generous "explained".

## Python

| Topic | Level | Where | Next |
|---|---|---|---|
| `os.environ` for config | explained | [Day 2](day-02-django-in-docker.md) | — |
| `Decimal` for money (not float) | explained | [Day 3](day-03-domain-map.md) | Slice 2 (deal amounts) |
| Class inheritance, abstract base classes | explained | [Day 6](day-06-base-models.md) | — |
| Decorators | seen | [Day 7](day-07-drf-health-errors.md) (`@api_view`, `@permission_classes` in `core/views.py`), [Day 10](day-10-tests.md) (`@pytest.fixture`) | Day 26 (`@transaction.atomic`, `@action`) |
| Context managers (`with`) | explained | [Day 7](day-07-drf-health-errors.md), [Day 10](day-10-tests.md), [Day 16](day-16-quality-gates.md) (`contextlib.suppress` in logout) | Day 26 (`atomic` as decorator *and* `with`) |
| Descriptors (`Company.objects` vs `company.objects`) | seen | [Day 6](day-06-base-models.md) (managers) | Day 25 |
| Type hints (`x: int`, `-> str`, `X \| None`, `dict[str, Any]`) | explained | [Day 16](day-16-quality-gates.md) (every app function in `core`, `accounts`, `config`) | Day 26 (services: keyword-only, typed) |
| Generics (PEP 695 `class A[M: Model]`), `TYPE_CHECKING` imports | explained | [Day 16](day-16-quality-gates.md) (`ActiveManager`, `UserManager`) | Day 25 (`QuerySet[Contact]`) |
| Type narrowing (`isinstance`, `is None`, `assert`) | explained | [Day 16](day-16-quality-gates.md) (exception handler, test helper) | — |
| Liskov substitution (overrides may widen params, not narrow) | explained | [Day 16](day-16-quality-gates.md) (`get_by_natural_key`) | — |
| Generators / lazy evaluation | — | — | Day 25 (QuerySets are lazy) |
| Keyword-only args (`def f(*, user)`) | seen | [architecture.md](../architecture.md) | Day 26 (services) |
| Closures (inner function remembers outer variables) | explained | [Day 15](day-15-baseline-specs.md) (`_raise(error)` in `test_health.py`) | — |
| Module globals: names looked up at call time (why `monkeypatch` on `core.views.connection` works) | explained | [Day 15](day-15-baseline-specs.md) | — |
| Dunder methods (`__getitem__` behind `token["exp"]`) | seen | [Day 15](day-15-baseline-specs.md) | Day 25 (model `__str__`) |

## Django

| Topic | Level | Where | Next |
|---|---|---|---|
| Project / app structure, settings | explained | [Day 2](day-02-django-in-docker.md) | — |
| Custom `User` (`AbstractUser`, `AUTH_USER_MODEL`) | explained | [Day 5](day-05-custom-user.md) | — |
| Migrations (make, apply, why order matters) | explained | [Day 5](day-05-custom-user.md) | Day 25 (migration safety) |
| Field options: `null` vs `blank`, `on_delete` | explained | [Day 3](day-03-domain-map.md) | Day 25 |
| Abstract models, custom managers (`objects` / `all_objects`) | explained | [Day 6](day-06-base-models.md) | Day 25 |
| `auto_now` + `save(update_fields=...)` | explained | [Day 6](day-06-base-models.md) | — |
| Why no signals for business logic | explained | [Day 6](day-06-base-models.md) | — |
| Cache framework (Redis backend) | explained | [Day 11](day-11-cache-throttling.md) | Slice 5 (cache invalidation) |
| FK / M2M / `JSONField` / indexes in practice | — | [Day 3](day-03-domain-map.md) (on paper) | Day 25 |
| Custom QuerySet (`visible_to`) | — | — | Day 25 |
| Services + `transaction.atomic` | — | [architecture.md](../architecture.md) (on paper) | Day 26 |
| `select_related` / `prefetch_related`, N+1 | — | — | Day 27 |
| `select_for_update`, race conditions | — | — | Slice 2 |
| `annotate` / `aggregate` / `F()` | — | — | Slices 3, 5 |

## DRF

| Topic | Level | Where | Next |
|---|---|---|---|
| Settings: default auth, permissions, pagination | explained | [Day 7](day-07-drf-health-errors.md) | — |
| Custom exception handler (error shape) | explained | [Day 7](day-07-drf-health-errors.md) | — |
| `APIView` and generic views | explained | [Days 7–9](day-08-jwt-auth.md) | Day 26 (ViewSets) |
| JWT with SimpleJWT (access, refresh, rotation, blacklist) | explained | [Day 8](day-08-jwt-auth.md) | — |
| Overriding a library view (`get_serializer`) | explained | [Day 9](day-09-browser-auth.md) | — |
| Throttling (`ScopedRateThrottle`) | explained | [Day 11](day-11-cache-throttling.md) | — |
| `ModelSerializer`, explicit fields, read-only fields | seen | [Day 8](day-08-jwt-auth.md) | Day 26 |
| `ModelViewSet`, routers, `@action` | — | — | Day 26 |
| Object-level permissions | — | — | Days 26, 31 |
| django-filter, search, ordering | — | — | Day 27 |
| OpenAPI schema (drf-spectacular) | — | — | Day 26 |

## Testing

| Topic | Level | Where | Next |
|---|---|---|---|
| pytest + pytest-django, `--reuse-db`, rollback per test | explained | [Day 10](day-10-tests.md) | — |
| Fixtures and factory fixtures (`make_user`) | explained | [Day 10](day-10-tests.md) | — |
| Test isolation for state outside the DB (cache) | explained | [Day 11](day-11-cache-throttling.md) | — |
| Testing failure cases (bad tokens) | explained | [Day 8](day-08-jwt-auth.md), [Day 15](day-15-baseline-specs.md) (20 failure scenarios in `auth`) | — |
| `@pytest.mark.parametrize` (incl. over callables, `ids=`) | explained | [Day 15](day-15-baseline-specs.md) | Day 27 |
| `monkeypatch`, mocking at the boundary (not the unit under test) | explained | [Day 15](day-15-baseline-specs.md) | Slice 4 (Celery, email) |
| `settings` and `caplog` fixtures; import-time settings can't be overridden | explained | [Day 15](day-15-baseline-specs.md), [Day 16](day-16-quality-gates.md) (second pytest run with `DJANGO_DEBUG=False`) | — |
| A test must fail when its code breaks (weak-test review) | explained | [Day 15](day-15-baseline-specs.md), [Day 16](day-16-quality-gates.md) (each check proven to fail) | — |
| Query-count tests (`django_assert_num_queries`) | — | — | Day 27 |
| Vitest (unit tests, `vi.stubGlobal`, typed mocks) + Testing Library | explained (Vitest) | [Day 18](day-18-frontend-scaffold.md) | Day 24 (Testing Library) |
| Browser QA (Playwright MCP): states, keyboard, widths, network, HMR | explained | [Day 18](day-18-frontend-scaffold.md) | Day 19 |

## Security

| Topic | Level | Where | Next |
|---|---|---|---|
| Secrets out of git (`.env`, `.env.example`) | explained | [Day 2](day-02-django-in-docker.md) | — |
| Password hashing (`set_password`) | explained | [Day 5](day-05-custom-user.md) | — |
| JWT payload is readable, signature protects it | explained | [Day 8](day-08-jwt-auth.md) | — |
| `HttpOnly` / `SameSite` / `path` cookies vs XSS | explained | [Day 9](day-09-browser-auth.md) | Day 22 |
| Rate limiting login | explained | [Day 11](day-11-cache-throttling.md) | — |
| User enumeration (same error for every failed login) | explained | [Day 15](day-15-baseline-specs.md) | — |
| OWASP API Top 10 (IDOR, mass assignment, …) | seen | [Day 14](day-14-agents-mcp.md) (`security-auditor` checklist) | Days 26, 31 |
| Prompt injection through tool output; least privilege for agents and CI tokens | explained | [Day 17](day-17-ci-workflow.md) | Slice 1 review |
| Supply chain: pinned versions, actions pinned to SHAs | explained | [Day 14](day-14-agents-mcp.md), [Day 17](day-17-ci-workflow.md) | Slice review (Dependabot later) |

## Docker and infra

| Topic | Level | Where | Next |
|---|---|---|---|
| Compose services, healthchecks, named volumes | explained | [Day 1](day-01-docker-databases.md) | — |
| Dockerfile, layer caching, non-root user | explained | [Day 2](day-02-django-in-docker.md) | — |
| `build` / `up -d` / `restart`: which one when | explained | [Days 7, 11](day-07-drf-health-errors.md) | — |
| Redis DBs (0 = Celery, 1 = cache) | explained | [Day 11](day-11-cache-throttling.md) | Slice 4 |
| Build args, dev vs runtime requirements (`requirements-dev.txt`) | explained | [Day 16](day-16-quality-gates.md) | Phase 5 (production image) |
| CI (GitHub Actions): jobs, steps, service containers, `permissions`, pinning by SHA | explained | [Day 17](day-17-ci-workflow.md) (first real run: the Day 17 push) | Day 18 (frontend job) |

## Workflow and tooling

| Topic | Level | Where | Next |
|---|---|---|---|
| ADRs | explained | [Day 4](day-04-adrs.md), [Day 16](day-16-quality-gates.md) (ADR 006) | — |
| Spec-driven development, OpenSpec changes and specs | explained | [Day 12](day-12-openspec-setup.md), [Day 15](day-15-baseline-specs.md), [Day 16](day-16-quality-gates.md) (split at the spec gate) | Day 17 |
| Writing requirements and WHEN/THEN scenarios; baseline specs, Known gaps | explained | [Day 15](day-15-baseline-specs.md) | Day 30 (you write one) |
| Verify and archive a change (deltas → `openspec/specs/`) | explained | [Day 15](day-15-baseline-specs.md), [Day 16](day-16-quality-gates.md) | — |
| PRD, non-goals, backlog, rolling-wave planning | explained | [Day 13](day-13-prd-backlog.md) | Day 22 (re-estimate) |
| Claude Code subagents (review agents) | explained | [Day 14](day-14-agents-mcp.md), [Day 15](day-15-baseline-specs.md), [Day 16](day-16-quality-gates.md) (spec + expert gates) | Day 17 |
| MCP servers (Context7, Playwright) | explained | [Day 14](day-14-agents-mcp.md) | Day 19 |
| Claude Code permissions (`allow` / `ask` / `deny`); why a `*` in an allow rule gives power away | explained | [Day 14](day-14-agents-mcp.md), [Day 17](day-17-ci-workflow.md) (exact-command allow list) | — |
| Claude Code hooks (`PostToolUse`, `additionalContext`, hooks load at session start) | explained | [Day 17](day-17-ci-workflow.md) | — |
| Writing an OpenSpec proposal yourself | — | — | Day 30 |
| ruff (lint + format), mypy + django-stubs plugin, `# type: ignore[code]` | explained | [Day 16](day-16-quality-gates.md) | — (runs in CI since [Day 17](day-17-ci-workflow.md)) |

## React

| Topic | Level | Where | Next |
|---|---|---|---|
| Components, props, `useState` (basics, from before) | seen | — | Day 18 |
| `useEffect` with cleanup + `AbortController`; StrictMode double effects; why focus is lost on unmount | explained | [Day 18](day-18-frontend-scaffold.md) | Day 23 (replaced by `useQuery`) |
| Vite in Docker, dev proxy, HMR, `node_modules` named volume | explained | [Day 18](day-18-frontend-scaffold.md) | Day 19 |
| Tailwind, shadcn/ui, design tokens | — | — | Day 19 |
| React Router layout routes | — | — | Day 20 |
| TanStack Query (server state, query keys, mutations) | — | — | Days 23, 29 |
| URL as state | — | — | Day 28 |
| react-hook-form + zod | — | — | Days 24, 29 |
| The four UI states, accessibility (live region, focus kept on retry, contrast) | explained | [Day 18](day-18-frontend-scaffold.md) | Days 21, 23 |

## TypeScript

| Topic | Level | Where | Next |
|---|---|---|---|
| `strict` mode, `noUncheckedIndexedAccess`, `interface` vs `type`, structural typing | explained | [Day 18](day-18-frontend-scaffold.md) | Day 21 |
| Typed Zustand store | — | — | Day 20 |
| Unions, narrowing, `unknown` vs `any`, type guards | explained | [Day 18](day-18-frontend-scaffold.md) (`isHealth`, `HealthResult`, `assertNever`) | Day 21 (`ApiError`) |
| `as const` + derived types (`(typeof X)[number]`, `Record<K, V>`) | explained | [Day 18](day-18-frontend-scaffold.md) | Day 24 |
| Generics (`DataTable<T>`), `z.infer` | — | — | Day 24 |
| Types generated from the OpenAPI schema | — | — | Day 26 |

## Gaps to watch

- **Nothing is at "explain-back" yet.** The first evidence will come from the "why" questions on Day 16 and the
  tutor checkpoint on Day 30.
- **Python type hints** started on Day 16 and are now enforced by `mypy .`: every service and QuerySet method from
  Day 25 on must have them.
- **Python language features under Django** (descriptors, lazy evaluation, context managers) are planned for
  Days 24–25. Each day note's "Python inside Django" section is where they show up.
