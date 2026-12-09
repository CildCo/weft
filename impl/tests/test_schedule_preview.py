from datetime import datetime, timezone

from fastapi.testclient import TestClient

from odf.db import SessionLocal
from odf.main import app
from odf.models import Project, User
from odf.services.auth import create_token
from odf.services.scheduler import next_run_times


def test_next_run_times_daily_sequence():
    runs = next_run_times(
        "0 0 8 * * *", count=3, timezone=timezone.utc,
        now=datetime(2026, 1, 1, 7, 0, tzinfo=timezone.utc))
    assert [run.hour for run in runs] == [8, 8, 8]
    assert runs[0] == datetime(2026, 1, 1, 8, 0, tzinfo=timezone.utc)
    assert runs[1] == datetime(2026, 1, 2, 8, 0, tzinfo=timezone.utc)


def test_schedule_preview_route_lists_runs():
    with SessionLocal() as s:
        if not s.get(Project, 971):
            s.add(Project(id=971, code="sched971", name="sched971"))
        if not s.get(User, 971):
            s.add(User(id=971, username="sched_u971", password_hash="x",
                       role="editor", active=True))
        s.commit()
    client = TestClient(app)
    headers = {"Authorization": "Bearer " + create_token(971, 971)}
    response = client.post("/api/v1/ops/schedule-preview",
                           json={"cron": "0 */15 * * * *", "count": 3},
                           headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is True
    assert len(body["runs"]) == 3


def test_schedule_preview_rejects_invalid_cron():
    with SessionLocal() as s:
        if not s.get(User, 972):
            s.add(User(id=972, username="sched_u972", password_hash="x",
                       role="editor", active=True))
            s.commit()
    client = TestClient(app)
    headers = {"Authorization": "Bearer " + create_token(972, 1)}
    response = client.post("/api/v1/ops/schedule-preview",
                           json={"cron": "not a cron", "count": 3},
                           headers=headers)
    assert response.status_code == 400
