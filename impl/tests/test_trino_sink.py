from datetime import date, datetime, time

import pytest

from odf.connectors.trino import TrinoSink


class FakeClient:
    def __init__(self):
        self.statements = []

    def execute(self, sql):
        self.statements.append(sql)

    def query(self, sql, max_rows=1000):
        self.statements.append(sql)
        return {"columns": [], "rows": [], "row_count": 0,
                "truncated": False}


@pytest.fixture()
def fake(monkeypatch):
    client = FakeClient()
    monkeypatch.setattr("odf.connectors.trino.client_for_datasource",
                        lambda ds: client)
    return client


def _sink(dag):
    return TrinoSink(object(), dag)


def test_append_writes_a_batched_insert(fake):
    _sink({"sink_table": "demo.events", "mode": "append"}).write([
        {"id": 1, "name": "a"},
        {"id": 2, "name": "b"},
    ])
    assert fake.statements == [
        'INSERT INTO "demo"."events" ("id", "name") '
        "VALUES (1, 'a'), (2, 'b')"]


def test_append_creates_the_target_table(fake):
    _sink({"sink_table": "demo.events", "mode": "append",
           "create": True}).write([
        {"id": 1, "name": "a", "seen_at": datetime(2026, 12, 8, 10, 0),
         "day": date(2026, 12, 8), "ok": True, "ratio": 1.5},
    ])
    assert fake.statements[0] == (
        'CREATE TABLE IF NOT EXISTS "demo"."events" ('
        '"id" bigint, "name" varchar, "seen_at" timestamp(6), '
        '"day" date, "ok" boolean, "ratio" double)')


def test_upsert_merges_on_the_primary_key(fake):
    _sink({"sink_table": "demo.events", "mode": "upsert",
           "pk": ["id"]}).write([{"id": 1, "name": "a"}])
    sql = fake.statements[-1]
    assert sql.startswith('MERGE INTO "demo"."events" t USING (VALUES ')
    assert 'ON (t."id" = s."id")' in sql
    assert 'WHEN MATCHED THEN UPDATE SET "name" = s."name"' in sql
    assert 'WHEN NOT MATCHED THEN INSERT ("id", "name") ' \
           'VALUES (s."id", s."name")' in sql


def test_upsert_needs_a_primary_key(fake):
    with pytest.raises(ValueError):
        _sink({"sink_table": "demo.events", "mode": "upsert"}).write(
            [{"id": 1}])


def test_upsert_needs_key_values(fake):
    with pytest.raises(ValueError):
        _sink({"sink_table": "demo.events", "mode": "upsert",
               "pk": ["id"]}).write([{"id": None, "name": "a"}])


def test_cdc_deletes_before_writing_the_rest(fake):
    _sink({"sink_table": "demo.events", "mode": "cdc",
           "pk": ["id"]}).write([
        {"__odf_op": "delete", "id": 1, "name": "old"},
        {"id": 2, "name": "new"},
    ])
    assert fake.statements[0] == (
        'DELETE FROM "demo"."events" WHERE "id" = 1')
    assert fake.statements[-1].startswith('MERGE INTO "demo"."events"')


def test_cdc_delete_needs_key_values(fake):
    with pytest.raises(ValueError):
        _sink({"sink_table": "demo.events", "mode": "cdc",
               "pk": ["id"]}).write([
            {"__odf_op": "delete", "id": None, "name": "old"},
        ])


def test_cdc_without_keys_is_rejected(fake):
    with pytest.raises(ValueError):
        _sink({"sink_table": "demo.events", "mode": "cdc"}).write(
            [{"id": 1, "name": "new"}])


def test_binary_and_time_values_are_rendered(fake):
    _sink({"sink_table": "demo.events", "mode": "append"}).write([
        {"payload": b"\x0a\xff", "at": time(12, 34, 56)},
    ])
    sql = fake.statements[-1]
    assert "X'0aff'" in sql
    assert "'12:34:56'" in sql


def test_empty_rows_do_not_touch_the_database(fake):
    _sink({"sink_table": "demo.events"}).write([])
    assert fake.statements == []
