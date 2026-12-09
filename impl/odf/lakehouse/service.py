import re

from odf.connectors.trino import quote_ident
from odf.trino.client import client_for_datasource, literal

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")


def project_schema(project_id: int) -> str:
    return "odf_p%d" % int(project_id)


def _catalog(client) -> str:
    catalog = getattr(client, "catalog", "") or ""
    if not _IDENT.match(catalog):
        raise ValueError("trino datasource needs a catalog in the dsn")
    return catalog


def ensure_schema(client, project_id: int) -> str:
    schema = project_schema(project_id)
    client.execute('CREATE SCHEMA IF NOT EXISTS "%s"."%s"'
                   % (_catalog(client), schema))
    return schema


def _column_rows(client, where: str) -> list:
    sql = ("select table_name, column_name, data_type "
           "from %s.information_schema.columns where %s "
           "order by table_name, ordinal_position"
           % (_catalog(client), where))
    return client.query(sql, max_rows=200000)["rows"]


def list_tables(client, schema: str) -> list:
    grouped = {}
    for row in _column_rows(client, "table_schema = %s" % literal(schema)):
        grouped.setdefault(row["table_name"], []).append(
            {"name": row["column_name"], "type": row["data_type"]})
    return [{"table": name, "columns": columns}
            for name, columns in grouped.items()]


def table_columns(client, schema: str, table: str) -> list:
    where = ("table_schema = %s and table_name = %s"
             % (literal(schema), literal(table)))
    return [{"name": row["column_name"], "type": row["data_type"]}
            for row in _column_rows(client, where)]


def _check_ident(value: str, label: str) -> str:
    if not isinstance(value, str) or not _IDENT.match(value):
        raise ValueError("invalid %s" % label)
    return value


def list_table_names(client, schema: str, q: str | None = None) -> list:
    _check_ident(schema, "schema name")
    where = ("table_schema = %s and table_type = 'BASE TABLE'"
             % literal(schema))
    if q:
        where += " and table_name like %s" % literal("%" + q + "%")
    sql = ("select table_name from %s.information_schema.tables "
           "where %s order by table_name" % (_catalog(client), where))
    return [row["table_name"]
            for row in client.query(sql, max_rows=200000)["rows"]]


def page_tables(client, schema: str, page: int = 1, page_size: int = 50,
                q: str | None = None) -> dict:
    _check_ident(schema, "schema name")
    try:
        page = max(1, int(page or 1))
        page_size = max(1, min(int(page_size or 50), 200))
    except (TypeError, ValueError):
        raise ValueError("pagination must be numeric")
    names = list_table_names(client, schema, q)
    total = len(names)
    start = (page - 1) * page_size
    selected = names[start:start + page_size]
    grouped = {}
    if selected:
        where = ("table_schema = %s and table_name in (%s)"
                 % (literal(schema),
                    ", ".join(literal(name) for name in selected)))
        for row in _column_rows(client, where):
            grouped.setdefault(row["table_name"], []).append(
                {"name": row["column_name"], "type": row["data_type"]})
    return {
        "tables": [{"table": name, "columns": grouped.get(name, [])}
                   for name in selected],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def list_schemas(client) -> list:
    sql = ("SELECT schema_name FROM %s.information_schema.schemata "
           "ORDER BY schema_name" % quote_ident(_catalog(client)))
    return [row["schema_name"]
            for row in client.query(sql, max_rows=1000)["rows"]]


def preview(client, schema: str, table: str, limit: int = 100) -> dict:
    _check_ident(schema, "schema name")
    _check_ident(table, "table name")
    try:
        limit = int(limit or 100)
    except (TypeError, ValueError):
        raise ValueError("limit must be a number")
    limit = max(1, min(limit, 1000))
    name = "%s.%s.%s" % (quote_ident(_catalog(client)), quote_ident(schema),
                         quote_ident(table))
    result = client.query("SELECT * FROM %s LIMIT %d" % (name, limit),
                          max_rows=limit)
    return {"columns": result.get("columns") or [],
            "rows": result.get("rows") or [],
            "row_count": result.get("row_count") or 0}


def rollback(client, schema: str, table: str, snapshot_id: int) -> dict:
    _check_ident(schema, "schema name")
    _check_ident(table, "table name")
    try:
        snapshot_id = int(snapshot_id)
    except (TypeError, ValueError):
        raise ValueError("snapshot id must be a number")
    if snapshot_id <= 0:
        raise ValueError("snapshot id must be positive")
    name = "%s.%s.%s" % (quote_ident(_catalog(client)), quote_ident(schema),
                         quote_ident(table))
    client.execute("ALTER TABLE %s EXECUTE rollback_to_snapshot("
                   "snapshot_id => %d)" % (name, snapshot_id))
    return {"table": table, "snapshot_id": snapshot_id}


def _summary(value) -> dict:
    if isinstance(value, dict):
        items = value.items()
    elif isinstance(value, str) and value.strip():
        items = []
        for part in value.split(","):
            key, _, text = part.partition("=")
            if key.strip():
                items.append((key.strip(), text.strip()))
    else:
        items = []
    out = {}
    for key, text in items:
        try:
            out[key] = int(text)
        except (TypeError, ValueError):
            out[key] = text
    return out


def snapshot_diff(client, schema: str, table: str,
                  from_id: int, to_id: int) -> dict:
    rows = snapshots(client, schema, table, 500)
    by_id = {str(row.get("snapshot_id")): row for row in rows}
    start = by_id.get(str(from_id))
    end = by_id.get(str(to_id))
    if not start or not end:
        raise ValueError("snapshot not found")
    before = _summary(start.get("summary"))
    after = _summary(end.get("summary"))
    changes = []
    for key in sorted(set(before) | set(after)):
        left = before.get(key)
        right = after.get(key)
        if isinstance(left, int) and isinstance(right, int):
            changes.append({"key": key, "from": left, "to": right,
                            "delta": right - left})
    return {
        "from": {"snapshot_id": str(start.get("snapshot_id")),
                 "committed_at": start.get("committed_at"),
                 "operation": start.get("operation"),
                 "summary": before},
        "to": {"snapshot_id": str(end.get("snapshot_id")),
               "committed_at": end.get("committed_at"),
               "operation": end.get("operation"),
               "summary": after},
        "changes": changes,
    }


def _meta(client, schema, table, suffix, order=None, limit=200):
    from odf.connectors.trino import quote_ident
    name = "%s$%s" % (table, suffix)
    sql = "SELECT * FROM %s.%s.%s" % (
        quote_ident(_catalog(client)), quote_ident(schema),
        quote_ident(name))
    if order:
        sql += " ORDER BY %s DESC" % order
    sql += " LIMIT %d" % max(1, min(int(limit), 2000))
    return client.query(sql, max_rows=min(int(limit), 2000))


def _exact_snapshot_ids(rows):
    for row in rows:
        if row.get("snapshot_id") is not None:
            row["snapshot_id"] = str(row["snapshot_id"])
    return rows


def snapshots(client, schema, table, limit=100):
    return _exact_snapshot_ids(_meta(client, schema, table, "snapshots",
                                     "committed_at", limit)["rows"])


def files(client, schema, table, limit=500):
    return _meta(client, schema, table, "files", None, limit)["rows"]


def history(client, schema, table, limit=100):
    return _exact_snapshot_ids(_meta(client, schema, table, "history",
                                     "made_current_at", limit)["rows"])


def partitions(client, schema, table, limit=500):
    return _meta(client, schema, table, "partitions", None, limit)["rows"]


def time_travel(client, schema, table, snapshot_id=None, timestamp=None,
                limit=100):
    from odf.connectors.trino import quote_ident
    name = "%s.%s.%s" % (quote_ident(_catalog(client)),
                         quote_ident(schema), quote_ident(table))
    if snapshot_id is not None:
        clause = " FOR VERSION AS OF %d" % int(snapshot_id)
    elif timestamp:
        import re
        value = str(timestamp).strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2}:\d{2})?",
                            value):
            raise ValueError("invalid timestamp")
        clause = " FOR TIMESTAMP AS OF TIMESTAMP '%s'" % value
    else:
        raise ValueError("snapshot_id or timestamp is required")
    result = client.query("SELECT * FROM %s%s" % (name, clause),
                          max_rows=max(1, min(int(limit), 1000)))
    return {"columns": result.get("columns") or [],
            "rows": result.get("rows") or [],
            "row_count": result.get("row_count") or 0}


def health(client, schema, table, small_file_bytes=16 * 1024 * 1024,
           max_snapshots=20):
    file_rows = files(client, schema, table, 2000)
    snap_rows = snapshots(client, schema, table, 500)
    partition_rows = partitions(client, schema, table, 500)
    total_size = sum(int(row.get("file_size_in_bytes") or 0)
                     for row in file_rows)
    small = sum(1 for row in file_rows
                if int(row.get("file_size_in_bytes") or 0) < small_file_bytes)
    issues = []
    status = "ok"
    if len(file_rows) > 0 and small / len(file_rows) > 0.5:
        issues.append("more than half of the files are small")
        status = "warning"
    if len(snap_rows) > max_snapshots:
        issues.append("too many snapshots")
        status = "warning"
    if len(file_rows) >= 2000:
        issues.append("file listing reached the limit")
        status = "warning"
    if any(int(row.get("file_count") or 0) > 200 for row in partition_rows):
        issues.append("partition skew")
        if status == "ok":
            status = "warning"
    return {"status": status, "issues": issues,
            "files": len(file_rows), "size_bytes": total_size,
            "small_files": small, "snapshots": len(snap_rows),
            "partitions": len(partition_rows)}
