import re

AGGREGATES = {"sum", "count", "avg", "min", "max"}
OPS = {"=", "!=", ">", ">=", "<", "<=", "in", "like", "is null",
       "is not null"}
JOIN_TYPES = {"inner": "INNER JOIN", "left": "LEFT JOIN",
              "right": "RIGHT JOIN", "full": "FULL JOIN"}
MAX_JOINS = 8
MAX_IN_VALUES = 100
_ALIAS = re.compile(r"^\w+$", re.UNICODE)


class CompileError(ValueError):
    pass


def quote_ident(name):
    if not isinstance(name, str) or not name or "\x00" in name:
        raise CompileError("invalid identifier")
    return '"%s"' % name.replace('"', '""')


def quote_table(name):
    if not isinstance(name, str) or not name:
        raise CompileError("table is required")
    parts = name.split(".", 1)
    return ".".join(quote_ident(p) for p in parts)


def _alias(name):
    if not isinstance(name, str) or not _ALIAS.fullmatch(name):
        raise CompileError("invalid alias: %s" % name)
    return quote_ident(name)


def _column(name, columns):
    if name not in columns:
        raise CompileError("unknown column: %s" % name)
    return quote_ident(name)


def _split_ref(ref):
    if not isinstance(ref, str) or not ref:
        raise CompileError("column is required")
    if "." in ref:
        alias, column = ref.split(".", 1)
        if not alias or not column:
            raise CompileError("invalid column reference: %s" % ref)
        return alias, column
    return None, ref


def _resolve_ref(ref, base_alias, columns_map, joined):
    alias, column = _split_ref(ref)
    if alias is None:
        alias = base_alias
    if alias not in columns_map:
        raise CompileError("unknown table alias: %s" % alias)
    if column not in columns_map[alias]:
        raise CompileError("unknown column: %s" % ref)
    if joined:
        return "%s.%s" % (quote_ident(alias), quote_ident(column)), column
    return quote_ident(column), column


def _safe_key(name, binds):
    base = re.sub(r"\W", "_", str(name or "p"), flags=re.UNICODE)
    if not base or base[0].isdigit():
        base = "p_" + base
    key, i = base, 1
    while key in binds:
        key = "%s_%d" % (base, i)
        i += 1
    return key


def _select_expr(item, base_alias, columns_map, joined, aliases,
                 output_names):
    if not isinstance(item, dict):
        raise CompileError("select item must be an object")
    ref = item.get("column")
    agg = item.get("agg")
    column = _split_ref(ref)[1]
    if agg:
        if agg not in AGGREGATES:
            raise CompileError("unsupported aggregate: %s" % agg)
        if column == "*" and agg == "count":
            inner = "*"
        else:
            inner = _resolve_ref(ref, base_alias, columns_map, joined)[0]
        expr = "%s(%s)" % (agg.upper(), inner)
    else:
        expr = _resolve_ref(ref, base_alias, columns_map, joined)[0]
    alias = item.get("as")
    if alias:
        expr = "%s AS %s" % (expr, _alias(alias))
        output_name = alias
    else:
        output_name = column
    if output_name in output_names:
        raise CompileError("duplicate output column: %s" % output_name)
    output_names.add(output_name)
    if alias:
        aliases.add(alias)
    return expr


def _filter_expr(item, base_alias, columns_map, joined, params, binds):
    if not isinstance(item, dict):
        raise CompileError("filter must be an object")
    ref = item.get("column")
    col, column = _resolve_ref(ref, base_alias, columns_map, joined)
    op = item.get("op")
    if op not in OPS:
        raise CompileError("unsupported operator: %s" % op)
    if op in ("is null", "is not null"):
        return "%s %s" % (col, op.upper())
    from_param = bool(item.get("param"))
    if from_param:
        name = item["param"]
        if name not in params:
            raise CompileError("missing parameter: %s" % name)
        value = params[name]
        if value is None or value == "":
            return None
    else:
        name = column
        value = item.get("value")
    if op == "in":
        values = value if isinstance(value, list) else [value]
        if not values:
            raise CompileError("in requires at least one value")
        if len(values) > MAX_IN_VALUES:
            raise CompileError("in accepts at most %d values"
                               % MAX_IN_VALUES)
        keys = []
        for i, v in enumerate(values):
            key = _safe_key("%s_%d" % (name, i), binds)
            binds[key] = v
            keys.append(":" + key)
        return "%s IN (%s)" % (col, ", ".join(keys))
    key = _safe_key(name, binds)
    binds[key] = value
    return "%s %s :%s" % (col, op.upper(), key)


def _joins_sql(query, base_alias, columns_map):
    joins = query.get("joins") or []
    if not isinstance(joins, list):
        raise CompileError("joins must be an array")
    if len(joins) > MAX_JOINS:
        raise CompileError("at most %d joins are supported" % MAX_JOINS)
    seen = {base_alias}
    parts = []
    for item in joins:
        if not isinstance(item, dict):
            raise CompileError("join must be an object")
        kind = (item.get("type") or "inner").lower()
        if kind not in JOIN_TYPES:
            raise CompileError("unsupported join type: %s" % kind)
        alias = item.get("alias")
        if not isinstance(alias, str) or not _ALIAS.fullmatch(alias):
            raise CompileError("invalid join alias: %s" % alias)
        if alias in seen:
            raise CompileError("duplicate table alias: %s" % alias)
        seen.add(alias)
        if alias not in columns_map:
            raise CompileError("unknown join table: %s" % alias)
        left, right = item.get("left"), item.get("right")
        for ref in (left, right):
            if "." not in str(ref or ""):
                raise CompileError("join columns must be qualified")
        left_sql, _ = _resolve_ref(left, base_alias, columns_map, True)
        right_sql, _ = _resolve_ref(right, base_alias, columns_map, True)
        parts.append("%s %s AS %s ON %s = %s" % (
            JOIN_TYPES[kind], quote_table(item.get("table")),
            quote_ident(alias), left_sql, right_sql))
    return parts


def compile_visual(query, columns, params, limit_override=None,
                   join_columns=None):
    if not isinstance(query, dict):
        raise CompileError("query must be an object")
    if not query.get("table"):
        raise CompileError("table is required")
    columns = list(columns)
    base_alias = query.get("alias") or "t"
    if not isinstance(base_alias, str) or not _ALIAS.fullmatch(base_alias):
        raise CompileError("invalid table alias: %s" % base_alias)
    join_columns = {k: list(v) for k, v in (join_columns or {}).items()}
    joins = query.get("joins") or []
    joined = bool(joins)
    columns_map = {base_alias: columns, **join_columns}
    if joined:
        aliases_seen = {base_alias}
        for item in joins:
            if isinstance(item, dict):
                alias = item.get("alias")
                if alias in aliases_seen:
                    raise CompileError("duplicate table alias: %s" % alias)
                aliases_seen.add(alias)

    aliases = set()
    output_names = set()
    select = []
    for item in query.get("select") or []:
        if (isinstance(item, dict) and item.get("column") == "*"
                and not item.get("agg")):
            if joined:
                raise CompileError(
                    "select * is only allowed without joins")
            select.extend({"column": column} for column in columns)
        else:
            select.append(item)
    if not select:
        raise CompileError("select requires at least one column")
    exprs = [_select_expr(x, base_alias, columns_map, joined, aliases,
                          output_names) for x in select]

    binds = {}
    filters = []
    for f in query.get("filters") or []:
        expr = _filter_expr(f, base_alias, columns_map, joined, params, binds)
        if expr:
            filters.append(expr)

    group = query.get("group_by") or []
    plain_refs = set()
    plain_exprs = set()
    for item in select:
        if isinstance(item, dict) and not item.get("agg"):
            ref = item.get("column")
            if isinstance(ref, str):
                plain_refs.add(ref)
                plain_exprs.add(
                    _resolve_ref(ref, base_alias, columns_map, joined)[0])
    group_sql = []
    for ref in group:
        if not isinstance(ref, str):
            raise CompileError("group_by column must be a string")
        resolved, _ = _resolve_ref(ref, base_alias, columns_map, joined)
        if ref not in plain_refs and resolved not in plain_exprs:
            raise CompileError("group_by column must be selected: %s" % ref)
        group_sql.append(resolved)

    order = []
    for item in query.get("order_by") or []:
        if not isinstance(item, dict):
            raise CompileError("order_by item must be an object")
        ref = item.get("column")
        if not isinstance(ref, str) or not ref:
            raise CompileError("order column is required")
        direction = (item.get("dir") or "asc").lower()
        if direction not in ("asc", "desc"):
            raise CompileError("invalid order direction")
        if ref in aliases:
            expr = quote_ident(ref)
        else:
            expr = _resolve_ref(ref, base_alias, columns_map, joined)[0]
        order.append("%s %s" % (expr, direction.upper()))

    if limit_override is None:
        try:
            limit = int(query.get("limit", 1000))
        except (TypeError, ValueError):
            raise CompileError("limit must be a number")
        limit = max(1, min(limit, 10000))
        limit_sql = " LIMIT %d" % limit
    elif limit_override:
        limit = max(1, min(int(limit_override), 10000))
        limit_sql = " LIMIT %d" % limit
    else:
        limit_sql = ""

    if joined:
        sql = "SELECT %s FROM %s AS %s" % (
            ", ".join(exprs), quote_table(query["table"]),
            quote_ident(base_alias))
        join_parts = _joins_sql(query, base_alias, columns_map)
        if join_parts:
            sql += " " + " ".join(join_parts)
    else:
        sql = "SELECT %s FROM %s" % (", ".join(exprs),
                                     quote_table(query["table"]))
    if filters:
        sql += " WHERE " + " AND ".join(filters)
    if group_sql:
        sql += " GROUP BY " + ", ".join(group_sql)
    if order:
        sql += " ORDER BY " + ", ".join(order)
    sql += limit_sql
    return sql, binds


def render_sql(sql, defs, params):
    if not isinstance(sql, str) or not sql.strip():
        raise CompileError("sql is required")
    names = {p["name"] for p in defs}
    used = set()

    def repl(m):
        name = m.group(1)
        if name not in names:
            raise CompileError("undeclared parameter: %s" % name)
        used.add(name)
        return ":" + name

    rendered = re.sub(r"\$\{(\w+)\}", repl, sql)
    return rendered, {k: params[k] for k in used}
