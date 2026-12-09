import re
from datetime import date, datetime
from decimal import Decimal

from odf.connectors.base import Sink, Source
from odf.connectors.sql import format_cursor, parse_cursor
from odf.trino.client import client_for_datasource, literal

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")


def _quote(part: str) -> str:
    if not isinstance(part, str) or not _IDENT.match(part):
        raise ValueError("invalid identifier: %s" % part)
    return '"%s"' % part


def quote_ident(name: str) -> str:
    return _quote(name)


def quote_table(name: str) -> str:
    if not isinstance(name, str) or not name:
        raise ValueError("invalid identifier: %s" % name)
    return ".".join(_quote(part) for part in name.split("."))


def _cursor_value(raw, kind: str):
    if raw is None:
        return None
    if kind == "varchar":
        return str(raw)
    if kind == "timestamp":
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    if kind == "date":
        return date.fromisoformat(str(raw)[:10])
    if kind in ("bigint", "integer", "double"):
        return float(raw) if kind == "double" else int(raw)
    try:
        return int(raw)
    except (TypeError, ValueError):
        pass
    try:
        return float(raw)
    except (TypeError, ValueError):
        pass
    return str(raw)


class TrinoSource(Source):
    def __init__(self, ds, dag):
        self.ds, self.dag = ds, dag

    def read(self, cursor, limit):
        table = quote_table(self.dag["source_table"])
        column = self.dag.get("cursor_column")
        pk = self.dag.get("pk")
        if isinstance(pk, list):
            pk = pk[0] if pk else None
        column_sql = _quote(column) if column else ""
        pk_sql = _quote(pk) if pk else ""
        cursor_kind = self.dag.get("cursor_type") or "auto"

        sql = "SELECT * FROM %s" % table
        current = parse_cursor(cursor)
        if column and current:
            value = _cursor_value(current[0], cursor_kind)
            if len(current) > 1 and current[1] is not None and pk:
                previous = _cursor_value(current[1], cursor_kind)
                sql += (' WHERE ((%s > %s) OR (%s = %s AND %s > %s))'
                        % (column_sql, literal(value), column_sql,
                           literal(value), pk_sql, literal(previous)))
            else:
                sql += " WHERE %s > %s" % (column_sql, literal(value))
        if column:
            sql += " ORDER BY %s" % column_sql
            if pk and pk != column:
                sql += ", %s" % pk_sql
        sql += " LIMIT %d" % max(1, int(limit))

        result = client_for_datasource(self.ds).query(sql, max_rows=limit)
        rows = result["rows"]
        new_cursor = cursor
        if column and rows:
            last = rows[-1]
            if column in last and (not pk or pk in last):
                new_cursor = format_cursor(last[column],
                                           last[pk] if pk else last[column])
        return rows, new_cursor


class TrinoSink(Sink):
    batch = 500

    def __init__(self, ds, dag):
        self.ds, self.dag = ds, dag

    def _client(self):
        return client_for_datasource(self.ds)

    @staticmethod
    def _columns(rows):
        columns = []
        for row in rows:
            for key in row:
                if key.startswith("__odf_") or key in columns:
                    continue
                columns.append(key)
        return columns

    @staticmethod
    def _type(rows, column):
        for row in rows:
            value = row.get(column)
            if value is None:
                continue
            if isinstance(value, bool):
                return "boolean"
            if isinstance(value, int):
                return "bigint"
            if isinstance(value, float):
                return "double"
            if isinstance(value, Decimal):
                return "decimal(38, 9)"
            if isinstance(value, datetime):
                return "timestamp(6)"
            if isinstance(value, date):
                return "date"
            if isinstance(value, (bytes, bytearray)):
                return "varbinary"
            return "varchar"
        return "varchar"

    def _values(self, rows, columns):
        return ", ".join(
            "(%s)" % ", ".join(literal(row.get(column)) for column in columns)
            for row in rows)

    def _create(self, client, table, rows, columns):
        body = ", ".join("%s %s" % (_quote(column),
                                    self._type(rows, column))
                         for column in columns)
        client.execute("CREATE TABLE IF NOT EXISTS %s (%s)" % (table, body))

    def _append(self, client, table, rows, columns):
        for start in range(0, len(rows), self.batch):
            chunk = rows[start:start + self.batch]
            client.execute("INSERT INTO %s (%s) VALUES %s" % (
                table, ", ".join(_quote(column) for column in columns),
                self._values(chunk, columns)))

    def _merge(self, client, table, rows, columns, keys):
        for row in rows:
            if any(row.get(key) is None for key in keys):
                raise ValueError("upsert needs primary key values")
        quoted_keys = [_quote(key) for key in keys]
        for start in range(0, len(rows), self.batch):
            chunk = rows[start:start + self.batch]
            using = "(VALUES %s) AS s (%s)" % (
                self._values(chunk, columns),
                ", ".join(_quote(column) for column in columns))
            on = " AND ".join("t.%s = s.%s" % (key, key)
                              for key in quoted_keys)
            parts = ["MERGE INTO %s t USING %s ON (%s)"
                     % (table, using, on)]
            updates = [column for column in columns if column not in keys]
            if updates:
                parts.append("WHEN MATCHED THEN UPDATE SET " + ", ".join(
                    "%s = s.%s" % (_quote(column), _quote(column))
                    for column in updates))
            parts.append("WHEN NOT MATCHED THEN INSERT (%s) VALUES (%s)" % (
                ", ".join(_quote(column) for column in columns),
                ", ".join("s.%s" % _quote(column) for column in columns)))
            client.execute(" ".join(parts))

    def _delete(self, client, table, rows, keys):
        for row in rows:
            if any(row.get(key) is None for key in keys):
                raise ValueError("cdc delete needs primary key values")
        for start in range(0, len(rows), self.batch):
            chunk = rows[start:start + self.batch]
            conditions = []
            for row in chunk:
                conditions.append(" AND ".join(
                    "%s = %s" % (_quote(key), literal(row.get(key)))
                    for key in keys))
            client.execute("DELETE FROM %s WHERE %s"
                           % (table, " OR ".join(conditions)))

    def write(self, rows):
        if not rows:
            return
        table = quote_table(self.dag["sink_table"])
        mode = self.dag.get("mode") or "upsert"
        if mode not in ("append", "upsert", "cdc"):
            raise ValueError("unsupported sink mode: %s" % mode)
        keys = self.dag.get("pk") or []
        if not isinstance(keys, list):
            keys = [keys]
        keys = [key for key in keys if key]
        if mode in ("upsert", "cdc") and not keys:
            raise ValueError("%s sink needs a primary key" % mode)
        columns = self._columns(rows)
        if not columns:
            return
        client = self._client()
        if self.dag.get("create"):
            self._create(client, table, rows, columns)
        if mode == "cdc":
            deletes = [row for row in rows
                       if row.get("__odf_op") == "delete"]
            rows = [row for row in rows
                    if row.get("__odf_op") != "delete"]
            if deletes:
                if not keys:
                    raise ValueError("cdc sink needs a primary key")
                self._delete(client, table, deletes, keys)
        if not rows:
            return
        if mode in ("upsert", "cdc") and keys:
            self._merge(client, table, rows, columns, keys)
        else:
            self._append(client, table, rows, columns)
