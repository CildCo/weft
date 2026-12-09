import hashlib
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func

from odf.db import SessionLocal
from odf.main import app
from odf.models import AuditLog, EngineJob, User
from odf.services.auth import create_token


@pytest.fixture(autouse=True)
def _clean_jobs():
    with SessionLocal() as s:
        start = s.query(func.max(EngineJob.id)).scalar() or 0
    yield
    with SessionLocal() as s:
        s.query(EngineJob).filter(EngineJob.id > start).delete()
        s.commit()


class FakeEngine:
    def __init__(self):
        self.submitted = []

    def submit(self, spec):
        self.submitted.append(spec)
        return spec.name

    def status(self, name, namespace=None):
        from odf.engine import JobStatus
        return JobStatus.RUNNING

    def cancel(self, name, namespace=None):
        pass

    def result(self, name, namespace=None):
        return {"state": "", "error": ""}

    def delete_code_config(self, job_name, namespace=None):
        pass


def _headers(uid):
    with SessionLocal() as s:
        user = s.get(User, uid)
        if not user:
            user = User(id=uid, username="code_%d" % uid, password_hash="x",
                        role="editor", active=True)
            s.add(user)
            s.commit()
    return {"Authorization": "Bearer " + create_token(uid, 1)}


def _name(prefix="code"):
    return "%s-%s" % (prefix, uuid.uuid4().hex[:8])


def _submit(client, headers, spec):
    return client.post("/api/v1/engine/jobs", headers=headers, json={
        "engine": "spark", "name": _name(), "spec": spec})


def test_sql_code_is_accepted(monkeypatch):
    fake = FakeEngine()
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", lambda: fake)

    response = _submit(TestClient(app), _headers(931), {
        "language": "sql", "code": "SELECT 1"})

    assert response.status_code == 201
    assert fake.submitted[0].code == "SELECT 1"
    assert fake.submitted[0].language == "sql"


def test_python_code_is_accepted(monkeypatch):
    fake = FakeEngine()
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", lambda: fake)

    response = _submit(TestClient(app), _headers(932), {
        "language": "python", "code": "print(1)"})

    assert response.status_code == 201
    assert fake.submitted[0].language == "python"


def test_unknown_language_is_rejected(monkeypatch):
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", FakeEngine)
    response = _submit(TestClient(app), _headers(933), {
        "language": "scala", "code": "object Main"})
    assert response.status_code == 400
    assert "language" in response.json()["detail"]


def test_oversized_code_is_rejected(monkeypatch):
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", FakeEngine)
    response = _submit(TestClient(app), _headers(934), {
        "language": "sql", "code": "SELECT 1" + " " * 100_001})
    assert response.status_code == 400
    assert "large" in response.json()["detail"]


def test_code_language_requires_code(monkeypatch):
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", FakeEngine)
    response = _submit(TestClient(app), _headers(935), {
        "language": "sql", "code": ""})
    assert response.status_code == 400
    assert "code" in response.json()["detail"]


def test_jar_language_requires_a_package_path(monkeypatch):
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", FakeEngine)
    response = _submit(TestClient(app), _headers(936), {
        "language": "jar", "main_application_file": "job.jar"})
    assert response.status_code == 400
    assert "main application" in response.json()["detail"]


def test_jar_language_accepts_a_remote_package(monkeypatch):
    fake = FakeEngine()
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", lambda: fake)
    response = _submit(TestClient(app), _headers(937), {
        "language": "jar",
        "main_application_file": "s3://bucket/app.jar",
        "main_class": "com.acme.Main"})
    assert response.status_code == 201
    assert fake.submitted[0].main_class == "com.acme.Main"


def test_submission_audit_hashes_code(monkeypatch):
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", FakeEngine)
    code = "SELECT 42"
    response = _submit(TestClient(app), _headers(938), {
        "language": "sql", "code": code})
    assert response.status_code == 201

    with SessionLocal() as s:
        row = (s.query(AuditLog)
               .filter_by(actor="938", action="engine_job_submitted")
               .order_by(AuditLog.id.desc()).first())
    detail = row.detail_json
    assert detail["language"] == "sql"
    assert detail["code_sha256"] == hashlib.sha256(
        code.encode("utf-8")).hexdigest()
    assert "code" not in detail
