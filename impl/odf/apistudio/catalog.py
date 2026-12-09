from sqlalchemy import create_engine, inspect

from odf.models import Column, Dataset
from odf.services.datasource import connect_args_for, get_dsn


def _split(table):
    if "." in table:
        return table.split(".", 1)
    return None, table


def table_column_info(session, datasource, table):
    if not isinstance(table, str) or not table:
        raise ValueError("table is required")
    schema, name = _split(table)
    q = session.query(Dataset).filter_by(datasource_id=datasource.id,
                                         table_name=name)
    if schema:
        q = q.filter_by(schema_name=schema)
    d = q.first()
    if d:
        return [{"name": c.name, "type": c.data_type}
                for c in session.query(Column).filter_by(dataset_id=d.id)
                .order_by(Column.id).all()]
    if datasource.kind == "file":
        from odf import filesource
        path = filesource.path_for(datasource)
        if schema not in (None, filesource.SCHEMA) or \
                name != filesource.table_name_for(path):
            raise ValueError("table not found: %s" % table)
        return filesource.describe(path)
    if datasource.kind == "clickhouse":
        from odf import clickhouse
        return clickhouse.columns(datasource, table)
    if datasource.kind == "trino":
        from odf.lakehouse.service import table_columns as trino_columns
        from odf.trino.client import client_for_datasource
        client = client_for_datasource(datasource)
        target = schema or getattr(client, "schema", "")
        if not target:
            raise ValueError("trino datasource needs a schema")
        try:
            return trino_columns(client, target, name)
        except Exception:
            raise ValueError("table not found: %s" % table)
    dsn = get_dsn(datasource)
    args = connect_args_for(datasource.kind, dsn)
    engine = create_engine(dsn, connect_args=args)
    try:
        insp = inspect(engine)
        try:
            cols = insp.get_columns(name, schema=schema) if schema \
                else insp.get_columns(name)
        except Exception:
            raise ValueError("table not found: %s" % table)
    finally:
        engine.dispose()
    if not cols:
        raise ValueError("table not found: %s" % table)
    return [{"name": c["name"], "type": str(c["type"])} for c in cols]


def table_columns(session, datasource, table):
    return [c["name"] for c in table_column_info(session, datasource, table)]


def visual_columns(session, datasource, query):
    base = table_columns(session, datasource, query.get("table"))
    joined = {}
    for item in query.get("joins") or []:
        if not isinstance(item, dict):
            continue
        alias = item.get("alias")
        table = item.get("table")
        if not alias or not table:
            continue
        joined[alias] = table_columns(session, datasource, table)
    return base, joined
