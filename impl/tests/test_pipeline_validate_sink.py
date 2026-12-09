import uuid

import pytest

from odf.db import SessionLocal
from odf.models import Datasource
from odf.pipeline.validate import validate_pipeline_content
from odf.services.crypto import encrypt_secret


@pytest.fixture()
def session():
    with SessionLocal() as s:
        yield s


def _ds(session, kind, name, dsn):
    ds = Datasource(project_id=1, name="%s-%s" % (name, uuid.uuid4().hex[:6]),
                    kind=kind, dsn_encrypted=encrypt_secret(dsn))
    session.add(ds)
    session.commit()
    session.refresh(ds)
    return ds


def _content(source_id, sink_id, mode="append", pk=None, create=True,
             table="demo.events"):
    sink_config = {"datasource_id": sink_id, "table": table,
                   "mode": mode, "create": create}
    if pk is not None:
        sink_config["pk"] = pk
    return {
        "nodes": [
            {"id": "s", "type": "source",
             "config": {"datasource_id": source_id, "table": "http://x",
                        "pk": "id"}},
            {"id": "d", "type": "sink", "config": sink_config},
        ],
        "edges": [{"from": "s", "to": "d"}],
    }


def test_create_append_sink_does_not_need_an_existing_table_or_pk(session):
    source = _ds(session, "http", "src", "http://example.com")
    sink = _ds(session, "trino", "lake", "trino://odf@trino:8080/iceberg/demo")
    errors = validate_pipeline_content(session, _content(source.id, sink.id),
                                       project_id=1)
    assert errors == []


def test_create_upsert_sink_still_needs_a_primary_key(session):
    source = _ds(session, "http", "src", "http://example.com")
    sink = _ds(session, "trino", "lake", "trino://odf@trino:8080/iceberg/demo")
    errors = validate_pipeline_content(
        session, _content(source.id, sink.id, mode="upsert"), project_id=1)
    assert any(error["field"] == "pk" for error in errors)


def test_http_sink_does_not_need_a_primary_key(session):
    source = _ds(session, "http", "src", "http://example.com")
    sink = _ds(session, "http", "out", "http://example.com/out")
    errors = validate_pipeline_content(
        session, _content(source.id, sink.id, mode="upsert", create=False),
        project_id=1)
    assert errors == []


def test_sink_in_another_project_schema_is_rejected(session):
    source = _ds(session, "http", "src", "http://example.com")
    sink = _ds(session, "trino", "lake", "trino://odf@trino:8080/iceberg/demo")
    errors = validate_pipeline_content(
        session, _content(source.id, sink.id, table="odf_p2.events"),
        project_id=1)
    assert any(error["field"] == "table" for error in errors)
