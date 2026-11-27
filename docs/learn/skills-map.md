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
| Decorators | seen | [Day 7](day-07-drf-health-errors.md) (`@api_view`, `@permission_classes` in `core/views.py`), [Day 10](day-10-tests.md) (`@pytest.fixture`) | Day 25 (`@transaction.atomic`, `@action`) |
| Context managers (`with`) | seen | [Day 7](day-07-drf-health-errors.md) (`with redis.Redis.from_url(...)` in the health check), [Day 10](day-10-tests.md) | Day 16 or 24 (a short box), Day 25 (`atomic` as decorator *and* `with`) |
| Descriptors (`Company.objects` vs `company.objects`) | seen | [Day 6](day-06-base-models.md) (managers) | Day 24 |
| Type hints | — | — | Day 16 (mypy) |
| Generators / lazy evaluation | — | — | Day 24 (QuerySets are lazy) |
| Keyword-only args (`def f(*, user)`) | seen | [architecture.md](../architecture.md) | Day 25 (services) |
| Closures (inner function remembers outer variables) | explained | [Day 15](day-15-baseline-specs.md) (`_raise(error)` in `test_health.py`) | — |
| Module globals: names looked up at call time (why `monkeypatch` on `core.views.connection` works) | explained | [Day 15](day-15-baseline-specs.md) | — |
| Dunder methods (`__getitem__` behind `token["exp"]`) | seen | [Day 15](day-15-baseline-specs.md) | Day 24 (model `__str__`) |

## Django

| Topic | Level | Where | Next |
|---|---|---|---|
| Project / app structure, settings | explained | [Day 2](day-02-django-in-docker.md) | — |
| Custom `User` (`AbstractUser`, `AUTH_USER_MODEL`) | explained | [Day 5](day-05-custom-user.md) | — |
| Migrations (make, apply, why order matters) | explained | [Day 5](day-05-custom-user.md) | Day 24 (migration safety) |
| Field options: `null` vs `blank`, `on_delete` | explained | [Day 3](day-03-domain-map.md) | Day 24 |
| Abstract models, custom managers (`objects` / `all_objects`) | explained | [Day 6](day-06-base-models.md) | Day 24 |
| `auto_now` + `save(update_fields=...)` | explained | [Day 6](day-06-base-models.md) | — |
| Why no signals for business logic | explained | [Day 6](day-06-base-models.md) | — |
| Cache framework (Redis backend) | explained | [Day 11](day-11-cache-throttling.md) | Slice 5 (cache invalidation) |
| FK / M2M / `JSONField` / indexes in practice | — | [Day 3](day-03-domain-map.md) (on paper) | Day 24 |
| Custom QuerySet (`visible_to`) | — | — | Day 24 |
| Services + `transaction.atomic` | — | [architecture.md](../architecture.md) (on paper) | Day 25 |
| `select_related` / `prefetch_related`, N+1 | — | — | Day 26 |
| `select_for_update`, race conditions | — | — | Slice 2 |
| `annotate` / `aggregate` / `F()` | — | — | Slices 3, 5 |

## DRF

| Topic | Level | Where | Next |
|---|---|---|---|
| Settings: default auth, permissions, pagination | explained | [Day 7](day-07-drf-health-errors.md) | — |
| Custom exception handler (error shape) | explained | [Day 7](day-07-drf-health-errors.md) | — |
| `APIView` and generic views | explained | [Days 7–9](day-08-jwt-auth.md) | Day 25 (ViewSets) |
| JWT with SimpleJWT (access, refresh, rotation, blacklist) | explained | [Day 8](day-08-jwt-auth.md) | — |
| Overriding a library view (`get_serializer`) | explained | [Day 9](day-09-browser-auth.md) | — |
| Throttling (`ScopedRateThrottle`) | explained | [Day 11](day-11-cache-throttling.md) | — |
| `ModelSerializer`, explicit fields, read-only fields | seen | [Day 8](day-08-jwt-auth.md) | Day 25 |
| `ModelViewSet`, routers, `@action` | — | — | Day 25 |
| Object-level permissions | — | — | Days 25, 30 |
| django-filter, search, ordering | — | — | Day 26 |
| OpenAPI schema (drf-spectacular) | — | — | Day 25 |

## Testing

| Topic | Level | Where | Next |
|---|---|---|---|
| pytest + pytest-django, `--reuse-db`, rollback per test | explained | [Day 10](day-10-tests.md) | — |
| Fixtures and factory fixtures (`make_user`) | explained | [Day 10](day-10-tests.md) | — |
| Test isolation for state outside the DB (cache) | explained | [Day 11](day-11-cache-throttling.md) | — |
| Testing failure cases (bad tokens) | explained | [Day 8](day-08-jwt-auth.md), [Day 15](day-15-baseline-specs.md) (20 failure scenarios in `auth`) | — |
| `@pytest.mark.parametrize` (incl. over callables, `ids=`) | explained | [Day 15](day-15-baseline-specs.md) | Day 26 |
| `monkeypatch`, mocking at the boundary (not the unit under test) | explained | [Day 15](day-15-baseline-specs.md) | Slice 4 (Celery, email) |
| `settings` and `caplog` fixtures; import-time settings can't be overridden | explained | [Day 15](day-15-baseline-specs.md) | Day 16 (CI env) |
| A test must fail when its code breaks (weak-test review) | explained | [Day 15](day-15-baseline-specs.md) (expert-gate findings) | Day 16 |
| Query-count tests (`django_assert_num_queries`) | — | — | Day 26 |
| Vitest + Testing Library | — | — | Days 17, 23 |
| Browser QA (Playwright MCP) | — | [Day 14](day-14-agents-mcp.md) (set up) | Day 18 |

## Security

| Topic | Level | Where | Next |
|---|---|---|---|
| Secrets out of git (`.env`, `.env.example`) | explained | [Day 2](day-02-django-in-docker.md) | — |
| Password hashing (`set_password`) | explained | [Day 5](day-05-custom-user.md) | — |
| JWT payload is readable, signature protects it | explained | [Day 8](day-08-jwt-auth.md) | — |
| `HttpOnly` / `SameSite` / `path` cookies vs XSS | explained | [Day 9](day-09-browser-auth.md) | Day 21 |
| Rate limiting login | explained | [Day 11](day-11-cache-throttling.md) | — |
| User enumeration (same error for every failed login) | explained | [Day 15](day-15-baseline-specs.md) | — |
| OWASP API Top 10 (IDOR, mass assignment, …) | seen | [Day 14](day-14-agents-mcp.md) (`security-auditor` checklist) | Days 25, 30 |
| Supply chain: pinned versions | seen | [Day 14](day-14-agents-mcp.md) | Day 16 (CI) |

## Docker and infra

| Topic | Level | Where | Next |
|---|---|---|---|
| Compose services, healthchecks, named volumes | explained | [Day 1](day-01-docker-databases.md) | — |
| Dockerfile, layer caching, non-root user | explained | [Day 2](day-02-django-in-docker.md) | — |
| `build` / `up -d` / `restart`: which one when | explained | [Days 7, 11](day-07-drf-health-errors.md) | — |
| Redis DBs (0 = Celery, 1 = cache) | explained | [Day 11](day-11-cache-throttling.md) | Slice 4 |
| CI (GitHub Actions) | — | — | Day 16 |

## Workflow and tooling

| Topic | Level | Where | Next |
|---|---|---|---|
| ADRs | explained | [Day 4](day-04-adrs.md) | Day 16 (ADR 006) |
| Spec-driven development, OpenSpec changes and specs | explained | [Day 12](day-12-openspec-setup.md), [Day 15](day-15-baseline-specs.md) | Day 16 (first full feature change) |
| Writing requirements and WHEN/THEN scenarios; baseline specs, Known gaps | explained | [Day 15](day-15-baseline-specs.md) | Day 29 (you write one) |
| Verify and archive a change (deltas → `openspec/specs/`) | explained | [Day 15](day-15-baseline-specs.md) | Day 16 |
| PRD, non-goals, backlog, rolling-wave planning | explained | [Day 13](day-13-prd-backlog.md) | Day 21 (re-estimate) |
| Claude Code subagents (review agents) | explained | [Day 14](day-14-agents-mcp.md) | Day 16 (first full gate run) |
| MCP servers (Context7, Playwright) | explained | [Day 14](day-14-agents-mcp.md) | Day 18 |
| Claude Code permissions (`allow` / `ask` / `deny`) | explained | [Day 14](day-14-agents-mcp.md) | Day 16 (hooks) |
| Writing an OpenSpec proposal yourself | — | — | Day 29 |
| ruff, mypy | — | — | Day 16 |

## React

| Topic | Level | Where | Next |
|---|---|---|---|
| Components, props, `useState` (basics, from before) | seen | — | Day 17 |
| Vite in Docker, dev proxy | — | — | Day 17 |
| Tailwind, shadcn/ui, design tokens | — | — | Day 18 |
| React Router layout routes | — | — | Day 19 |
| TanStack Query (server state, query keys, mutations) | — | — | Days 22, 28 |
| URL as state | — | — | Day 27 |
| react-hook-form + zod | — | — | Days 23, 28 |
| The four UI states, accessibility | — | — | Days 20, 22 |

## TypeScript

| Topic | Level | Where | Next |
|---|---|---|---|
| `strict` mode, `interface` vs `type` | — | — | Day 17 |
| Typed Zustand store | — | — | Day 19 |
| Unions, narrowing, `unknown` vs `any`, type guards | — | — | Day 20 |
| Generics (`DataTable<T>`), `z.infer` | — | — | Day 23 |
| Types generated from the OpenAPI schema | — | — | Day 25 |

## Gaps to watch

- **Nothing is at "explain-back" yet.** The first evidence will come from the "why" questions on Day 16 and the
  tutor checkpoint on Day 30.
- **Python type hints** start on Day 16. Every service and QuerySet method after that must have them.
- **Python language features under Django** (descriptors, lazy evaluation, context managers) are planned for
  Days 24–25. Each day note's "Python inside Django" section is where they show up.
