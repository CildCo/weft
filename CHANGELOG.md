# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

Public versioning restarted at 1.1.0; later releases follow semantic
versioning. The git history remains available.

## [1.2.2] - 2026-12-10

### Fixed

- The engine job list refreshes every five seconds while a job is pending or
  running, so a completed Spark job leaves "running" without a manual refresh.
- The Spark lakehouse profile sets `spark.sql.defaultCatalog` to the Iceberg
  catalog, so SQL written as `schema.table` resolves without a three-part name.
- The scheduled audit retention job records its outcome after an apply run;
  a misplaced local import previously made every apply run fail.

## [1.2.1] - 2026-12-09

### Fixed

- Pipeline run history refreshes while its drawer is open instead of showing
  the state from the moment it was opened.
- Editors now see "submitted for approval" when publishing, and approvers see
  the requester's username in the change list and notification.
- API drafts can be tested before publishing; the test action previews the
  current draft and published APIs keep the published test endpoint.
- Visual datasets accept `select *` and expand the base table columns; joined
  tables still require explicit columns.
- The global search palette applies each list as it arrives instead of waiting
  for every collection before showing results.

## [1.2.0] - 2026-12-09

### Engine authoring

- Spark jobs are written in the console as SQL, Python or a prebuilt package
  instead of requiring a main application file path.
- Submitted code is stored with the job, mounted through a ConfigMap and
  removed when the job ends; SQL scripts run through a generated PySpark
  driver.
- The job form offers resource presets and per-field driver and executor
  settings, with image, Spark version, service account, arguments and Spark
  configuration under advanced settings.
- Job details render configuration as fields, with raw JSON collapsed; engine
  profiles render default Spark settings the same way.
- The pipeline Spark node uses the same form and opens code in a full editor
  from the narrow inspector.

### Lakehouse control plane

- The lakehouse page opens a table drawer with overview, columns, data
  preview, snapshots, files, partitions, maintenance and governance tabs.
- Schema selection, table search and server-side pagination replace the
  free-text schema filter; the page explains how to add a Trino data source
  when none exists.
- Snapshots can be compared and rolled back, and table properties are
  submitted from the drawer.
- An ingest wizard creates an editable pipeline from a source table to a
  Trino/Iceberg target; the Trino sink supports append, upsert and CDC modes
  with optional table creation.
- Synced lakehouse tables link to their catalog asset, lineage, quality rules
  and access grants.

### Console lists and pagination

- A shared pager and paged-list composable replace per-page slicing and
  one-off pagination markup; search and filters reset the page and stale
  responses are discarded.
- Collection pages now page on the server: users, project members, asset
  grants and requests, audit, changes, files, webhooks and deliveries,
  engine jobs, operations jobs, alerts and dead letters, dependencies, CDC
  sources, governance terms and contracts, admin projects, quality rules and
  results, dataset comments and history, asset catalog, and datasources.
- Selector endpoints keep returning arrays; dedicated collection endpoints
  serve the corresponding list pages.
- User listings carry last-administrator and self flags so pagination does not
  weaken the last-administrator guard.

### Console design system

- Five-step type scale, a 4px spacing base, 32px controls, 48px table rows and
  6/8/12px radii as shared tokens; Element Plus defaults aligned with them.
- Shared page primitives for page toolbars, filter bars, section cards, form
  sections, action menus and list pages.
- Every console page now uses one of five shells driven by a single route
  manifest: page, list, studio, run and administration.
- Editor chrome is unified: dashboard, app and pipeline editors expose one
  primary publish action, save, preview and an overflow menu.
- Added automated static layout checks, runtime composition audits,
  accessibility checks and deterministic visual baselines.

### Console experience

- Shared canvas kernel for dashboards and apps: multi-select, marquee
  selection, group drag, copy/paste/duplicate, keyboard nudging, a layers
  panel and a selection toolbar, all backed by undo history.
- In-editor preview mode for dashboards and apps, plus a desktop/mobile switch
  that stacks dashboard widgets on narrow layouts.
- Light, dark and system themes with a persisted preference, themed Element
  Plus tokens, ECharts and CodeMirror variants.
- Searchable property inspector with inline binding hints and per-widget error
  boundaries.
- Searchable template market with tags and dashboard starter templates.
- Virtualised table for large SQL workbench result sets.

### Operations and governance

- Cron builder with presets, raw expression editing and a backend endpoint
  that previews the next five run times.
- Run Gantt chart and a structured execution log viewer in operations.
- Lineage workspace with node search, graph/list modes and a minimap.
- Catalog search facets for source and tag, plus recently used searches.
- Asset-level comments and a unified activity feed combining audit entries,
  versions and comment events.
- Datasource creation fits a 1366x768 laptop; connection fields use two
  columns and the footer stays visible.
- Operations navigation is grouped into core, analysis and tools instead of
  fourteen equal tabs.

### Analysis and release loop

- Visual datasets can join up to eight tables with aliases; column masks apply
  to every joined table.
- Version drawers for dashboards, apps, datasets and metrics gain a structural
  diff against the current draft.
- Publishing a dataset, metric, dashboard or app opens an impact preview that
  lists downstream assets and contracts before approval.
- Dashboard toolbar shows data freshness and cache status.

### Performance

- The query cache can use Redis so API replicas share entries; the
  process-local LRU remains the default.
- Dashboard widgets execute concurrently with a bounded worker pool, each on
  its own session.
- Dashboard responses expose generation time, cache state and cache TTL; a
  benchmark script measures endpoint latency and cache hits.

### Fixed

- Pipeline jobs continue past the 100-batch drain window instead of reporting
  success with unread rows; a job requeues itself until the cursor is
  exhausted.
- Administrator accounts are reported as platform administrators by the
  session endpoint, matching the backend permission check.
- A standby scheduler stays running and retries the leader advisory lock
  instead of exiting into a restart loop; it takes over when the leader dies.

## [1.1.0] - 2026-11-27

### Platform

- Unified asset catalogue for datasets, metrics, models, pipelines, APIs,
  dashboards, apps and data products, with versions, approval publishing,
  lineage, ownership, certification and lifecycle notes.
- Project-scoped console with role-aware navigation for administrators,
  editors, approvers and viewers; platform administration separated from
  workspace operations.
- Durable PostgreSQL job queue, retrying workers, leader-elected scheduler,
  dependency-aware scheduling, run priority, duration SLAs, cost attribution,
  dead-letter replay, retention and archive.

### Data integration

- Connector registry covering relational databases, openGauss, KingbaseES,
  GaussDB, Dameng DM, ClickHouse, Trino, DuckDB, Hive/Spark Thrift, S3/MinIO,
  files, HTTP, Elasticsearch, MongoDB, Kafka and Airbyte-protocol sources.
- Visual pipeline studio with source, transform, quality, Spark, Flink SQL and
  sink nodes; validation, preview, versioned publish, backfill, cursors and
  templates.
- Quick sync, datasource health history, metadata sync, schema-drift alerts,
  datasource rate and concurrency limits, and encrypted connection settings.

### Lakehouse and engines

- Trino/Iceberg datasource with table health, snapshots, exact snapshot time
  travel, file optimisation, snapshot expiry and scheduled maintenance.
- Spark applications through the Spark Operator and Flink SQL through the SQL
  Gateway, with submit, inspect, cancel and savepoint operations.
- Debezium CDC sources for PostgreSQL, MySQL and Oracle, generated CDC
  pipelines, schema evolution and delete handling.
- DuckDB quality rules now run through the unified SQL query layer, compatible
  with current `duckdb-engine` releases.

### Modelling and analytics

- Visual and SQL datasets, expression metrics, time grains and period
  comparison, transform models with refs and materialisations, tests and
  warehouse layers, column lineage and model-run history.
- Dashboards with cards, charts, tables, maps and text; filters, drill-through,
  GeoJSON maps, scheduled CSV reports, share links and embed snippets.
- Metric catalogue with owners, definitions, usage and dataset links.

### Applications and products

- Multi-page low-code apps with parameters, bindings, actions, page roles,
  component styles, conditional highlights, containers, tabs, modals, uploads,
  approval queues and lists.
- Built-in application templates and a template marketplace.
- Data products with owner, SLA, terms and member assets; packaging and bundle
  export; cost attribution and usage in one view.

### Governance

- Column classification and masking, row policies, governed SQL restrictions,
  data standards and column mapping, glossary and domains.
- Data contracts with freshness and quality checks, contract check history and
  enforcement.
- Quality rules for freshness, nulls, uniqueness, range, accepted values,
  regex, schema, drift and custom SQL; pass rates, SLA alerts and daily trends.
- External metadata import for dbt and BI metadata; read-only external datasets
  in the physical catalog.
- Approval-gated writes, audit trails, asset grants, requests and public share
  modes that strip write components.

### Administration

- Users, platform roles, projects, quotas, sign-in policy, OIDC/LDAP, branding,
  announcements, feature flags, engine, CDC, Airbyte and lineage settings.
- Backup export, restore guidance, audit filters and CSV export, retention
  policies and system checks.
- Management API, signed public gateway, GraphQL gateway, streamable HTTP MCP
  server and stdio MCP entry point with approval-protected write tools.

### Fixed

- Iceberg snapshot identifiers are returned as strings so time travel keeps
  full 19-digit IDs instead of JavaScript-rounded numbers.
- The desktop application editor no longer auto-stacks components when the
  canvas host is narrow; stacking applies only to tablet preview.
- Choosing a datasource in the pipeline node editor clears the table/topic
  field before the metadata lookup and ignores stale responses, so a topic
  typed immediately after selection is preserved.
