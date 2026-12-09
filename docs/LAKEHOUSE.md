# Lakehouse table management

The Lakehouse page manages Apache Iceberg tables on a Trino datasource. It
uses Iceberg metadata tables and Trino maintenance procedures; it does not
introduce another table catalog.

## Table inspection

Select a Trino datasource and optional schema, then search or page through the
tables. Opening a table shows eight tabs:

- **Overview**: file count and size, small-file count, snapshot count,
  partition count and issues. More than half small files, too many snapshots
  or a skewed partition produces a warning.
- **Columns**: the schema and column types.
- **Data preview**: a bounded sample query with a row limit.
- **Snapshots**: `$snapshots` metadata with snapshot id, committed time,
  operation and summary.
- **Files**: the physical file layout, size and small-file concentration.
- **Partitions**: partition count, row groups and skew.
- **Maintenance**: optimisation, snapshot expiry and scheduled plans.
- **Governance**: links to the synced catalog asset, lineage, quality rules and
  access grants.

## Snapshots and time travel

The snapshot tab can compare two snapshots and show the added and removed
files, the operation and the summary difference. It can also query a snapshot
id or timestamp with `FOR VERSION AS OF` / `FOR TIMESTAMP AS OF`, and roll the
table back to an earlier snapshot after an explicit confirmation.

## Ingestion

The **Ingest** action opens a three-step wizard:

1. Choose a source datasource, table and optional column subset.
2. Choose a Trino target, schema, table and write mode. Append, upsert and CDC
   are supported; upsert and CDC require a primary key. The target table can
   be created automatically when it does not exist.
3. Review the generated pipeline, then create it. The pipeline is editable,
   versioned and can be scheduled like any other pipeline.

The sink batches rows and uses `INSERT`, `MERGE` or delete-plus-merge depending
on the write mode. Table creation infers column types from the source schema.

## Maintenance

Immediate maintenance accepts:

- optimize small files with a size threshold such as `128MB`
- expire snapshots with a retention such as `7d`
- a table list, or blank for the whole schema

Scheduled maintenance stores datasource, schema, optional table, cron,
retention, threshold and both switches. The scheduler enqueues a
`lakehouse_maintenance` job; the worker runs the same Trino procedures and
writes the result to the job. Failures raise a workspace alert and are
recorded on the schedule.

Run a schedule immediately from the schedule list. Deleting a schedule leaves
the table untouched.

## Permissions

Reading health, snapshots, files, partitions and time travel requires a signed-in
user in the project. Running maintenance, ingesting and changing schedules
requires the editor role. Every action is project-scoped through the
datasource; a schema that belongs to another project is rejected.

## Limits

- The page is for Trino-backed Iceberg tables; other datasources are rejected.
- Metadata listings are bounded (up to 2000 rows) and large tables may report
  a listing-limit warning.
- Orphan-file removal is not exposed because the installed Trino version does
  not provide that procedure; use a Spark maintenance job if needed.
- Generated code and maintenance configuration are stored with the job or
  schedule and removed when no longer needed.
