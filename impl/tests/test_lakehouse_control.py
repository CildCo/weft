import uuid

import pytest
from fastapi.testclient import TestClient

from odf.apistudio.catalog import table_column_info
from odf.db import SessionLocal
from odf.lakehouse.service import (list_schemas, page_tables, preview,
                                   rollback, snapshot_diff)
from odf.main import app
from odf.models import Dataset, Datasource, User
from odf.pipeline.runner import _check_datasources
from odf.services.auth import create_token
from odf.services.crypto import encrypt_secret


class ScriptedClient:
    catalog = "iceberg"
    schema = ""

    def __init__(self, rows=None, columns=None):
        self.statements = []
        self.rows = rows or []
        self.columns = columns or ["table_name", "column_name", "data_type"]

    def query(self, sql, max_rows=1000):
        self.statements.append(sql)
        return {"columns": self.columns, "rows": self.rows,
                "row_count": len(self.rows), "truncated": False}

    def execute(self, sql):
        self.statements.append(sql)


@pytest.fixture()
def session():
    with SessionLocal() as s:
        yield s


def _user(uid, role, project_id=1):
    with SessionLocal() as s:
        user = s.get(User, uid)
        if not user:
            user = User(id=uid, username="lhc_%d" % uid, password_hash="x",
                        role=role, active=True)
            s.add(user)
        else:
            user.role = role
            user.active = True
        s.commit()
    return {"Authorization": "Bearer " + create_token(uid, project_id)}


def _ds(session, project_id=1, kind="trino"):
    ds = Datasource(project_id=project_id,
                    name="lhc-%s" % uuid.uuid4().hex[:6], kind=kind,
                    dsn_encrypted=encrypt_secret(
                        "trino://odf@trino:8080/iceberg/demo"))
    session.add(ds)
    session.commit()
    session.refresh(ds)
    return ds


def test_runner_rejects_another_project_schema(session):
    ds = _ds(session)
    content = {"nodes": [{
        "id": "sink", "type": "sink",
        "config": {"datasource_id": ds.id, "table": "odf_p2.events"},
    }]}
    with pytest.raises(ValueError):
        _check_datasources(session, content, project_id=1)


def test_trino_table_column_info_uses_the_lakehouse_catalog(monkeypatch, session):
    ds = _ds(session)
    fake = ScriptedClient([
        {"table_name": "events", "column_name": "id",
         "data_type": "bigint"},
    ])
    monkeypatch.setattr("odf.trino.client.client_for_datasource",
                        lambda d: fake)
    assert table_column_info(session, ds, "demo.events") == [
        {"name": "id", "type": "bigint"}]


def test_page_tables_only_fetches_columns_for_the_page():
    class PagedClient(ScriptedClient):
        def query(self, sql, max_rows=1000):
            self.statements.append(sql)
            if "information_schema.tables" in sql:
                rows = [{"table_name": "t%02d" % i} for i in range(30)]
            else:
                rows = [{"table_name": "t10", "column_name": "id",
                         "data_type": "bigint"}]
            return {"columns": [], "rows": rows, "row_count": len(rows),
                    "truncated": False}

    client = PagedClient()
    result = page_tables(client, "demo", page=2, page_size=10)
    assert result["total"] == 30
    assert [table["table"] for table in result["tables"]] == [
        "t%02d" % i for i in range(10, 20)]
    assert result["tables"][0]["columns"] == [
        {"name": "id", "type": "bigint"}]
    assert "'t10'" in client.statements[1]
    assert "'t20'" not in client.statements[1]


def test_list_schemas_reads_the_catalog():
    client = ScriptedClient([{"schema_name": "demo"},
                             {"schema_name": "odf_p1"}])
    assert list_schemas(client) == ["demo", "odf_p1"]
    assert client.statements == [
        'SELECT schema_name FROM "iceberg".information_schema.schemata '
        'ORDER BY schema_name']


def test_preview_quotes_names_and_clamps_the_limit():
    client = ScriptedClient(
        [{"id": 1}], columns=["id"])
    result = preview(client, "demo", "events", 5000)
    assert result["rows"] == [{"id": 1}]
    assert client.statements == [
        'SELECT * FROM "iceberg"."demo"."events" LIMIT 1000']


def test_preview_rejects_an_unsafe_table_name():
    with pytest.raises(ValueError):
        preview(ScriptedClient(), "demo", "events; drop table x", 10)


def test_rollback_uses_the_iceberg_procedure():
    client = ScriptedClient()
    rollback(client, "demo", "events", 1234567890)
    assert client.statements == [
        'ALTER TABLE "iceberg"."demo"."events" EXECUTE '
        'rollback_to_snapshot(snapshot_id => 1234567890)']


def test_rollback_rejects_a_non_positive_snapshot():
    with pytest.raises(ValueError):
        rollback(ScriptedClient(), "demo", "events", 0)


def test_snapshot_diff_reports_numeric_changes():
    client = ScriptedClient([
        {"snapshot_id": "2", "committed_at": "2026-12-08T10:00:00Z",
         "operation": "append",
         "summary": "added-records=10, deleted-records=2, total-records=110"},
        {"snapshot_id": "1", "committed_at": "2026-12-07T10:00:00Z",
         "operation": "append",
         "summary": {"added-records": "100", "deleted-records": "0",
                     "total-records": "102"}},
    ])
    out = snapshot_diff(client, "demo", "events", 1, 2)
    assert out["from"]["snapshot_id"] == "1"
    assert out["to"]["snapshot_id"] == "2"
    changes = {c["key"]: c for c in out["changes"]}
    assert changes["added-records"]["delta"] == -90
    assert changes["total-records"]["delta"] == 8
    assert changes["deleted-records"]["delta"] == 2


def test_tables_route_paginates(monkeypatch, session):
    class PagedClient(ScriptedClient):
        def query(self, sql, max_rows=1000):
            self.statements.append(sql)
            if "information_schema.tables" in sql:
                rows = [{"table_name": "t%02d" % i} for i in range(30)]
            else:
                rows = [{"table_name": "t10", "column_name": "id",
                         "data_type": "bigint"}]
            return {"columns": [], "rows": rows, "row_count": len(rows),
                    "truncated": False}

    ds = _ds(session)
    fake = PagedClient()
    fake.schema = "demo"
    monkeypatch.setattr("odf.lakehouse.api.client_for_datasource",
                        lambda d: fake)
    response = TestClient(app).get(
        "/api/v1/lakehouse/tables?datasource_id=%d&page=2&page_size=10"
        % ds.id, headers=_user(1206, "viewer"))
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 30
    assert body["page"] == 2
    assert len(body["tables"]) == 10
    assert body["tables"][0]["table"] == "t10"


def test_tables_route_attaches_the_catalog_dataset(monkeypatch, session):
    ds = _ds(session)
    dataset = Dataset(datasource_id=ds.id, schema_name="demo",
                      table_name="events", description="", owner="")
    session.add(dataset)
    session.commit()
    session.refresh(dataset)
    fake = ScriptedClient([{"table_name": "events", "column_name": "id",
                            "data_type": "bigint"}])
    fake.schema = "demo"
    monkeypatch.setattr("odf.lakehouse.api.client_for_datasource",
                        lambda d: fake)
    response = TestClient(app).get(
        "/api/v1/lakehouse/tables?datasource_id=%d" % ds.id,
        headers=_user(1200, "viewer"))
    assert response.status_code == 200
    assert response.json()["tables"][0]["dataset_id"] == dataset.id


def test_preview_rejects_another_project_schema(monkeypatch, session):
    ds = _ds(session)
    fake = ScriptedClient([{"id": 1}], columns=["id"])
    monkeypatch.setattr("odf.lakehouse.api.client_for_datasource",
                        lambda d: fake)
    response = TestClient(app).get(
        "/api/v1/lakehouse/tables/events/preview"
        "?datasource_id=%d&schema=odf_p2" % ds.id,
        headers=_user(1207, "viewer"))
    assert response.status_code == 403


def test_schemas_route_hides_other_project_schemas(monkeypatch, session):
    ds = _ds(session)
    fake = ScriptedClient([{"schema_name": "odf_p1"},
                           {"schema_name": "odf_p2"},
                           {"schema_name": "tpch"}])
    monkeypatch.setattr("odf.lakehouse.api.client_for_datasource",
                        lambda d: fake)
    response = TestClient(app).get(
        "/api/v1/lakehouse/schemas?datasource_id=%d" % ds.id,
        headers=_user(1208, "viewer"))
    assert response.status_code == 200
    assert response.json() == {"schemas": ["odf_p1", "tpch"]}


def test_schemas_route_returns_names(monkeypatch, session):
    ds = _ds(session)
    fake = ScriptedClient([{"schema_name": "demo"}])
    monkeypatch.setattr("odf.lakehouse.api.client_for_datasource",
                        lambda d: fake)
    response = TestClient(app).get(
        "/api/v1/lakehouse/schemas?datasource_id=%d" % ds.id,
        headers=_user(1201, "viewer"))
    assert response.status_code == 200
    assert response.json() == {"schemas": ["demo"]}


def test_preview_route_returns_rows(monkeypatch, session):
    ds = _ds(session)
    fake = ScriptedClient([{"id": 1}], columns=["id"])
    monkeypatch.setattr("odf.lakehouse.api.client_for_datasource",
                        lambda d: fake)
    response = TestClient(app).get(
        "/api/v1/lakehouse/tables/events/preview?datasource_id=%d&limit=10"
        % ds.id, headers=_user(1202, "viewer"))
    assert response.status_code == 200
    assert response.json()["rows"] == [{"id": 1}]


def test_rollback_route_requires_editor(monkeypatch, session):
    ds = _ds(session)
    fake = ScriptedClient()
    monkeypatch.setattr("odf.lakehouse.api.client_for_datasource",
                        lambda d: fake)
    response = TestClient(app).post(
        "/api/v1/lakehouse/tables/events/rollback",
        json={"datasource_id": ds.id, "snapshot_id": 7},
        headers=_user(1203, "viewer"))
    assert response.status_code == 403


def test_rollback_route_executes(monkeypatch, session):
    ds = _ds(session)
    fake = ScriptedClient()
    monkeypatch.setattr("odf.lakehouse.api.client_for_datasource",
                        lambda d: fake)
    response = TestClient(app).post(
        "/api/v1/lakehouse/tables/events/rollback",
        json={"datasource_id": ds.id, "snapshot_id": 7},
        headers=_user(1204, "editor"))
    assert response.status_code == 200
    assert "rollback_to_snapshot" in fake.statements[-1]


def test_snapshot_diff_route_returns_changes(monkeypatch, session):
    ds = _ds(session)
    fake = ScriptedClient([
        {"snapshot_id": "2", "committed_at": "2026-12-08T10:00:00Z",
         "operation": "append", "summary": "total-records=20"},
        {"snapshot_id": "1", "committed_at": "2026-12-07T10:00:00Z",
         "operation": "append", "summary": "total-records=10"},
    ])
    monkeypatch.setattr("odf.lakehouse.api.client_for_datasource",
                        lambda d: fake)
    response = TestClient(app).get(
        "/api/v1/lakehouse/tables/events/snapshot-diff"
        "?datasource_id=%d&from_id=1&to_id=2" % ds.id,
        headers=_user(1205, "viewer"))
    assert response.status_code == 200
    assert response.json()["changes"] == [
        {"key": "total-records", "from": 10, "to": 20, "delta": 10}]
