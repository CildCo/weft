import pytest

from odf.apistudio.compiler import CompileError, compile_visual


def _join_query(**extra):
    query = {
        "table": "sales.orders",
        "alias": "o",
        "joins": [{"type": "inner", "table": "sales.customers",
                   "alias": "c", "left": "o.customer_id", "right": "c.id"}],
        "select": [{"column": "o.id"}, {"column": "c.name", "as": "customer"}],
        "filters": [{"column": "c.country", "op": "=", "value": "CN"}],
        "limit": 10,
    }
    query.update(extra)
    return query


JOIN_COLUMNS = {"c": ["id", "name", "country"]}


def test_join_compiles_with_qualified_columns():
    sql, binds = compile_visual(
        _join_query(), ["id", "customer_id"], {},
        join_columns=JOIN_COLUMNS)
    assert ('FROM "sales"."orders" AS "o" INNER JOIN "sales"."customers" '
            'AS "c" ON "o"."customer_id" = "c"."id"') in sql
    assert 'SELECT "o"."id", "c"."name" AS "customer"' in sql
    assert 'WHERE "c"."country" = :country' in sql
    assert binds == {"country": "CN"}
    assert sql.endswith("LIMIT 10")


def test_join_supports_group_and_order():
    sql, _ = compile_visual(
        _join_query(
            select=[{"column": "c.country"},
                    {"column": "o.amount", "agg": "sum", "as": "total"}],
            group_by=["c.country"],
            order_by=[{"column": "total", "dir": "desc"}],
            filters=[]),
        ["id", "customer_id", "amount"], {}, join_columns=JOIN_COLUMNS)
    assert 'GROUP BY "c"."country"' in sql
    assert 'ORDER BY "total" DESC' in sql


def test_join_rejects_unknown_alias_and_column():
    with pytest.raises(CompileError):
        compile_visual(_join_query(select=[{"column": "x.id"}]),
                       ["id"], {}, join_columns=JOIN_COLUMNS)
    with pytest.raises(CompileError):
        compile_visual(_join_query(select=[{"column": "c.missing"}]),
                       ["id"], {}, join_columns=JOIN_COLUMNS)


def test_join_rejects_bad_type_and_duplicate_output():
    bad = _join_query()
    bad["joins"][0]["type"] = "cross"
    with pytest.raises(CompileError):
        compile_visual(bad, ["id"], {}, join_columns=JOIN_COLUMNS)
    dup = _join_query(select=[{"column": "o.id"}, {"column": "c.id"}])
    with pytest.raises(CompileError):
        compile_visual(dup, ["id"], {}, join_columns=JOIN_COLUMNS)


def test_single_table_output_is_unchanged():
    sql, binds = compile_visual(
        {"table": "orders",
         "select": [{"column": "id"}, {"column": "amount"}],
         "filters": [{"column": "amount", "op": ">", "value": 10}],
         "limit": 5},
        ["id", "amount"], {})
    assert sql == ('SELECT "id", "amount" FROM "orders" '
                   'WHERE "amount" > :amount LIMIT 5')
    assert binds == {"amount": 10}


def test_output_source_map_uses_joined_table():
    from odf.services.masking import output_source_map

    content = {"query": {
        "table": "sales.orders",
        "joins": [{"table": "sales.customers", "alias": "c"}],
        "select": [{"column": "t.id"},
                   {"column": "c.name", "as": "customer"}],
    }}
    assert output_source_map(content) == {
        "id": ("sales.orders", "id"),
        "customer": ("sales.customers", "name"),
    }


def test_star_select_expands_base_columns():
    sql, _ = compile_visual(
        {"table": "demo_src", "select": [{"column": "*"}], "limit": 10},
        ["id", "v"], {})
    assert 'SELECT "id", "v"' in sql


def test_star_select_rejects_joined_tables():
    with pytest.raises(CompileError):
        compile_visual(_join_query(select=[{"column": "*"}]),
                       ["id"], {}, join_columns=JOIN_COLUMNS)
