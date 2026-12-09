import uuid

import pytest
from sqlalchemy import func

from odf.engine import JobStatus
from odf.models import EngineJob
from odf.services.engine_jobs import (cancel_job, spark_spec_from, submit_job,
                                      sync_job)


@pytest.fixture(autouse=True)
def _clean_jobs():
    from odf.db import SessionLocal
    with SessionLocal() as s:
        start = s.query(func.max(EngineJob.id)).scalar() or 0
    yield
    with SessionLocal() as s:
        s.query(EngineJob).filter(EngineJob.id > start).delete()
        s.commit()


def _name(prefix="code"):
    return "%s-%s" % (prefix, uuid.uuid4().hex[:10])


class CodeSpark:
    def __init__(self, status=JobStatus.RUNNING, fail=False):
        self.submitted = []
        self.deleted = []
        self._status = status
        self._fail = fail

    def submit(self, spec):
        self.submitted.append(spec)
        if self._fail:
            raise RuntimeError("api unavailable")
        return spec.name

    def status(self, name, namespace=None):
        return self._status

    def result(self, name, namespace=None):
        return {"state": "", "error": ""}

    def cancel(self, name, namespace=None):
        pass

    def delete_code_config(self, job_name, namespace=None):
        self.deleted.append((job_name, namespace))


@pytest.fixture()
def session():
    from odf.db import SessionLocal
    with SessionLocal() as s:
        yield s


def test_spark_spec_carries_code_and_language():
    spec = spark_spec_from("demo", {"language": "sql", "code": "SELECT 1",
                                    "main_class": "com.acme.Main"})
    assert spec.language == "sql"
    assert spec.code == "SELECT 1"
    assert spec.main_class == "com.acme.Main"


def test_submit_keeps_code_for_the_dispatcher(session, monkeypatch):
    fake = CodeSpark()
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", lambda: fake)
    job = submit_job(session, 1, "spark", _name(), {
        "language": "sql", "code": "SELECT 1"}, "tester")
    assert fake.submitted[0].code == "SELECT 1"
    assert job.spec_json["language"] == "sql"


def test_terminal_job_removes_its_configmap(session, monkeypatch):
    fake = CodeSpark(status=JobStatus.SUCCEEDED)
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", lambda: fake)
    job = submit_job(session, 1, "spark", _name(), {
        "language": "sql", "code": "SELECT 1"}, "tester")

    sync_job(session, job)

    assert fake.deleted == [(job.name, None)]


def test_cancelled_job_removes_its_configmap(session, monkeypatch):
    fake = CodeSpark()
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", lambda: fake)
    job = submit_job(session, 1, "spark", _name(), {
        "language": "python", "code": "print(1)"}, "tester")

    cancel_job(session, job, "tester")

    assert fake.deleted == [(job.name, None)]


def test_failed_submission_removes_its_configmap(session, monkeypatch):
    fake = CodeSpark(fail=True)
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", lambda: fake)
    actor = "fail-" + uuid.uuid4().hex[:8]
    with pytest.raises(ValueError):
        submit_job(session, 1, "spark", _name(), {
            "language": "sql", "code": "SELECT 1"}, actor)

    job = session.query(EngineJob).filter_by(submitted_by=actor).one()
    assert fake.deleted == [(job.name, None)]


def test_job_without_code_skips_cleanup(session, monkeypatch):
    fake = CodeSpark(status=JobStatus.SUCCEEDED)
    monkeypatch.setattr("odf.services.engine_jobs._spark_engine", lambda: fake)
    job = submit_job(session, 1, "spark", _name(), {
        "main_application_file": "local:///opt/spark/app.py"}, "tester")

    sync_job(session, job)

    assert fake.deleted == []
