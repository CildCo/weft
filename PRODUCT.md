# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Two layered audiences share one product:

- **Builders** — data engineers, integration engineers and platform operators.
  They work in long sessions: wiring datasources, pipelines, datasets, APIs,
  approvals and operations. They need density, fast scanning, keyboard-friendly
  controls and visible system state.
- **Consumers** — business analysts, operations staff and managers. They read
  metrics, dashboards, apps, catalog search results and lineage. They need
  calmer hierarchy, legible numbers and fewer technical interruptions.

The default entry is the builder workspace; consumer-facing run views and
shared dashboards should read as the quieter layer of the same system.

## Product Purpose

Weft is an API-first, open-source low-code data platform. It lets a
team connect sources, move and transform data, model datasets and metrics,
publish governed APIs, build dashboards/apps, and operate the whole estate from
one project-scoped console. AI operators use the same capabilities through MCP
rather than a built-in chat UI.

Success means a team can take a raw source to a governed, documented API or
business view without leaving the platform, and can diagnose failures without
SSH-ing into the server.

## Positioning

The differentiator is the closed loop from **source → pipeline → model →
API/app → governance/operations**, with human approval gates and an external-AI
surface (MCP) as first-class citizens. It is not a single-purpose BI tool or a
visual ETL toy: lineage, masking, audit, backfill, quality and operational
health are part of the same product model.

## Operating Context

- Chinese-first interface with English technical vocabulary where that is the
  accurate term (SQL, API, MCP, Git-like versioning).
- Desktop, high-density, mouse-and-keyboard work; users monitor jobs, review
  changes, inspect tables and publish assets.
- Project/tenant switching is routine; project identity and environment state
  must stay visible.
- Roles are viewer / editor / approver / admin; approval and audit are normal
  parts of publishing, not edge cases.
- Governed datasources intentionally restrict raw SQL surfaces.
- Existing screens cover: auth, overview, datasources, catalog, pipelines,
  pipelines, API studio, dataset/metric studio, dashboards, apps,
  workbench, grants, webhooks, files, quality, alerts, changes, users, audit,
  workspace branding and account security.

## Capabilities and Constraints

- Vue 3 + Vite frontend served by FastAPI at `/ui/`; Element Plus is the
  current component base and may be deeply rethemed or progressively replaced,
  but product behavior and API contracts must be preserved.
- Existing routes, permissions, Chinese labels and data semantics are product
  truth; interface changes must not rename concepts or remove workflows.
- Asset lifecycle: draft → approval → publish/rollback; pipelines also have
  cursor inspection/reset and bounded backfill.
- Column masking, row policies and governed-datasource restrictions are real
  user-visible states.
- Real-time updates are polling-based today; avoid implying live streaming
  that does not exist.
- The console must remain usable on a 1366px-wide laptop and scale to wide
  monitors; dense tables are expected on builder screens.

## Brand Commitments

- Keep **Weft** as the product name.
- Workspace branding (brand name, primary color, welcome copy, hidden menus) is
  tenant-configurable; workspace branding must leave room for that without letting
  arbitrary colors destroy legibility.
- Visual language should feel like an instrument for data work, not a generic
  admin template. Distinctive, but credible for an enterprise buyer.

## Evidence on Hand

- Public console screenshots are under `docs/images/`.
- No customer logos, testimonials, benchmark claims or marketing imagery are
  available; do not fabricate them.

## Product Principles

1. **Show the system, not just the screen.** Surfaces should reveal state,
   lineage, ownership and consequences before the user asks.
2. **Density with air.** Builders get compact controls, but grouping and
   typography must keep long sessions calm.
3. **Governance is visible.** Masks, approvals, restrictions and audit are
   designed states, never hidden error paths.
4. **One instrument, two distances.** Builder and consumer views share a visual
   language while changing proximity to detail.
5. **AI is a surface, not a mascot.** MCP/AI affordances are precise and
   operational, not chat-bubble decoration.

## Accessibility & Inclusion

No formal standard was confirmed. The console should meet WCAG 2.1 AA for
contrast, focus visibility and keyboard reachability on core workflows, and
must not rely on color alone for status.
