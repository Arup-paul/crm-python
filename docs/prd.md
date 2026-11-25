# Product Requirements (PRD)

- **Status:** MVP scope agreed 2026-11-25. Re-read at the start of every slice.
- **Inputs:** [CRM-TASK-PLAN.md](../CRM-TASK-PLAN.md) (detail), [research/competitors.md](research/competitors.md), [domain.md](domain.md), ADRs in [decisions/](decisions/).
- **Rule:** every OpenSpec proposal names the `PRD-xx` it serves. If it serves none, either the PRD changes first or the change isn't needed.

## 1. Vision

A **self-hosted, pipeline-first sales CRM** for small teams, sold as a one-time purchase. It has a modern stack
(Django + React/TypeScript), a clean UI that works on a phone, and the core features included, not sold
as add-ons. Later it gains local strengths for Bangladesh (BDT, Bangla, bKash/SSLCommerz, local SMS).

## 2. Users

| Persona | Who | Needs |
|---|---|---|
| **Rep** (main user) | A salesperson in a 3–20 person team | See *my* contacts and deals, move deals fast, log calls, never forget a follow-up |
| **Manager** | Leads the team | See the whole team's pipeline, who is stuck, the numbers for the month |
| **Admin** | Owner or ops person | Users and roles, pipeline stages, lost reasons, tags, company settings |
| **Buyer / installer** | Buys on CodeCanyon, installs on their own server | Easy install, backups, upgrades, their data on their server |

## 3. Problem

Per-seat SaaS CRMs get expensive for small teams: a 10-person team pays $140–990/month. Cheap self-hosted
scripts run on old stacks and sell basic features as paid add-ons (see the research). Small teams want a
simple pipeline and reminders, at a fair one-time price, with their data in their own hands.

## 4. MVP scope → `v0.1.0` (TASK-PLAN Phases 1–5)

| ID | Requirement | Must be true | TASK-PLAN |
|---|---|---|---|
| **PRD-00** | Engineering foundation | Docker dev stack; tests, lint, types and CI on every push; OpenSpec specs for all behaviour | Phase 1, 7.1 (early) |
| **PRD-01** | Sign in and session | Email login, short-lived access token, refresh in an HttpOnly cookie, logout, login throttling, a page that stays logged in after reload | Days 5–11, 16–18 |
| **PRD-02** | App shell and design system | Responsive (375–1920 px), light/dark, keyboard accessible (Lighthouse a11y ≥ 90), loading/empty/error/success states everywhere | Days 12–15, 19–23 |
| **PRD-03** | Companies and contacts | Create, edit, archive/restore, tags, custom fields (JSON, ADR 001), filter/search/sort, detail pages | Days 24–37 |
| **PRD-04** | Roles and visibility | Rep sees own records, manager and admin see all; another person's record → 404; every list goes through `visible_to(user)` | Day 24 + every slice |
| **PRD-05** | Pipeline and deals | Ordered stages, deals with value, a Kanban board with drag and drop, safe concurrent stage moves, append-only stage/value history, lost reasons | Days 38–55 |
| **PRD-06** | Activities and tasks | Log calls/emails/meetings/notes against contact/company/deal (ADR 004), a timeline, tasks with due dates, "last activity" on deals | Days 56–67 |
| **PRD-07** | Reminders | Background jobs: overdue-task alerts and inactive-deal nudges by email, with retries | Days 68–74 |
| **PRD-08** | Reports and dashboard | Pipeline value by stage, conversion rate, rep leaderboard, KPI cards and chart; cached; fixed query counts | Days 75–86 |
| **PRD-09** | Admin panel (in the React app) | Users and roles, pipeline stages, lost reasons, tags, organization settings; UI hides what a role can't do | Days 87–98 |
| **PRD-10** | Performance and security | Realistic data volume, EXPLAIN-tuned indexes, fast search, a security pass (OWASP API Top 10), structured logging | Days 99–104 |
| **PRD-11** | Production and install | Production Docker stack, nginx, HTTPS, backups, `INSTALL.md`, smoke test, tag `v0.1.0` | Days 105–114 |

### MVP non-goals (not in v0.1.0)

Email inbox integration, multiple pipelines, a custom-field builder UI, quotes/invoices, webhooks/API keys,
leads and web-to-lead, lead scoring, multi-currency/Bangla, WhatsApp/SMS, AI features, multi-tenancy/SaaS
billing, native mobile apps. All of these are in "Later releases".

## 5. Success metrics (MVP)

| Area | Target |
|---|---|
| Speed | List endpoints p95 < 300 ms on seed data (300+ contacts, 1,000+ deals); zero N+1 queries, locked by tests |
| Quality | CI green on `main`; every `PRD-xx` covered by an archived OpenSpec spec; every spec scenario has a test |
| UX | Lighthouse accessibility ≥ 90; works at 375 / 768 / 1280 / 1920 px; keyboard-only for every action |
| Security | No open CONFIRMED findings from the security-auditor at the end of each slice |
| Install | A fresh server goes from zero to running with `INSTALL.md` in under 30 minutes |
| Learning | `docs/learn/skills-map.md` shows every MVP topic at "explained" or higher |

## 6. Later releases (one line each; detailed when they start)

| Release | TASK-PLAN | Highlights |
|---|---|---|
| **v1.0 CodeCanyon launch** | Phase 7 | CI/CD with security scans, multiple pipelines, custom fields and objects, roles and permissions, quotes and invoices, webhooks and API keys, white-labeling, demo, installer, updater |
| v1.1 | Phase 8 | Monitoring, sessions and login security, notifications, comments, bulk actions, command palette, AI starter |
| v1.2 | Phase 9 | Search and saved views, audit log/GDPR, **leads and web-to-lead + rule-based lead score**, import/export, CRM migration |
| v1.3 | Phase 10 | Email integration, segments, broadcasts, automation engine |
| v1.4 | Phase 11 | Helpdesk, SLAs, knowledge base, customer portal, live chat |
| v1.5 | Phase 12 | Multi-currency and Bangla, WhatsApp/SMS, bKash/Nagad/SSLCommerz, Mushak VAT, telephony |
| v1.6–v1.11 | Phases 13–18 | Subscriptions and MRR, forecasting, AI copilot, integrations, SSO/2FA, growth marketing |
| **v2.0 hosted SaaS** | Phase 19 | Multi-tenancy, plans and usage limits |
