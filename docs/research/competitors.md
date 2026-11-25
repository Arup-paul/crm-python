# Competitor research (2026-11-25)

Short on purpose: enough to decide **who we build for and how we're different**, which feeds `docs/prd.md`.
Prices are per user per month, USD. Third-party sources disagree, so treat them as ranges and check the
vendor's pricing page before quoting them to anyone.

## At a glance

| Product | Model | Price (annual / monthly) | Strong at | Common complaints |
|---|---|---|---|---|
| **HubSpot** | SaaS, freemium | Free (≈2 editing users, HubSpot branding); Sales Hub Starter ≈ $9–20; Professional ≈ $90 + $1,500 onboarding | Marketing + sales in one, polished UI, huge ecosystem | Big price jump from Starter to Pro; many editing rights moved off the free plan to paid seats |
| **Pipedrive** | SaaS, no free plan | Lite $14 / $24 · Growth $39 / $49 · Premium ≈ $49–59 · Ultimate $79 / $99 | Visual pipeline, simple for salespeople | Paid add-ons (Projects, Campaigns) on top; gets expensive per seat |
| **Zoho CRM** | SaaS, freemium | Free (3 users) · Standard $14 / $20 · Professional $23 / $35 · Enterprise $40 / $50 | Cheap, deep customization, Zoho suite | Busy, dated UI; steep setup for small teams |
| **Odoo CRM** | Open core (Community free) + SaaS | Standard ≈ $31.10 / $38.90 · Custom ≈ $47–76 (reported increase 2026-10) | CRM inside a full ERP | API access only on Custom; pricing changes; ERP-sized learning curve |
| **Twenty** | Open source (self-host free) + cloud | Self-hosted free | Modern stack and UI, developer-friendly | Younger product, fewer built-in sales features (check its GitHub for current state) |
| **Perfex CRM** (CodeCanyon) | One-time license, self-hosted PHP | Core license not confirmed; add-on modules $10–159 each | Cheap one-off purchase, many modules (invoices, projects, gateways) | CodeIgniter/PHP stack, features spread across paid add-ons |

## What this means for us

1. **Per-seat SaaS pricing hurts small teams.** A 10-person team pays $140–990/month on Pipedrive and much more on
   HubSpot Pro. A **one-time, self-hosted** product (the CodeCanyon model) is a real alternative.
2. **On CodeCanyon, the bar is Perfex-style "everything included" on an older PHP stack.** We win with a modern
   stack (Django + React/TS), a clean UI, and core features that are **included, not sold as add-ons**.
3. **Local gap:** none of the big players focus on Bangladesh: BDT, Bangla UI, bKash/Nagad/SSLCommerz,
   local SMS gateways, Mushak VAT. (These are TASK-PLAN Phase 12; positioning only for now.)
4. **Pipeline-first UX (Pipedrive's strength) with honest pricing** is the sales story for the MVP.
5. **Data ownership:** self-hosted means the customer's data stays on their server. Odoo and Twenty show that
   buyers value this.

## Sources

- Pipedrive: [zeeg.me](https://zeeg.me/post/pipedrive-pricing), [Capterra](https://www.capterra.com/p/132666/Pipedrive/pricing/), [tech.co](https://tech.co/crm-software/pipedrive-pricing)
- HubSpot: [HubSpot CRM pricing](https://www.hubspot.com/pricing/crm), [HubSpot blog: Sales Hub pricing](https://blog.hubspot.com/sales/hubspot-sales-hub-pricing), [SaaSworthy](https://saasworthy.com/blog/hubspot-crm-pricing), [EngageBay](https://www.engagebay.com/blog/?p=23950)
- Zoho: [zeeg.me](https://zeeg.me/post/zoho-crm-pricing), [SpotSaaS](https://www.spotsaas.com/blog/zoho-crm-pricing), [Capterra](https://www.capterra.com/p/155928/Zoho-CRM/pricing/)
- Odoo: [odoo.com/pricing](https://odoo.com/pricing), [Capterra](https://capterra.com/p/135618/Odoo/pricing/), [Software Advice](https://www.softwareadvice.com/crm/odoo-profile/), [ToolRadar](https://toolradar.com/tools/odoo/pricing.md)
- Twenty and self-hosted CRMs: [NocoBase comparison](https://www.nocobase.com/en/blog/the-best-self-hosted-crm-for-enterprise-teams), [zeeg.me open-source CRMs](https://zeeg.me/en/blog/post/open-source-crm)
- Perfex CRM add-ons: [CodeCanyon search](https://codecanyon.net/search/perfex%20crm)
