import uuid

from fastapi.testclient import TestClient

from odf.db import SessionLocal
from odf.main import app
from odf.models import User
from odf.services.auth import create_token


def _admin():
    uid = 2400 + (uuid.uuid4().int % 500)
    with SessionLocal() as session:
        user = session.get(User, uid)
        if not user:
            session.add(User(id=uid, username="page_%d" % uid,
                             password_hash="x", role="admin", active=True))
        else:
            user.role = "admin"
            user.active = True
        session.commit()
    return {"Authorization": "Bearer " + create_token(uid, 1)}


def _assert_envelope(response):
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) >= {"items", "total", "page", "page_size"}
    assert isinstance(body["items"], list)
    assert body["total"] >= len(body["items"])
    return body


def test_collection_endpoints_return_envelopes():
    headers = _admin()
    client = TestClient(app)
    paths = [
        "/api/v1/users?page=1&page_size=1",
        "/api/v1/projects/page?page=1&page_size=1",
        "/api/v1/audit?page=1&page_size=1",
        "/api/v1/changes?page=1&page_size=1",
        "/api/v1/files?page=1&page_size=1",
        "/api/v1/webhooks?page=1&page_size=1",
        "/api/v1/engine/jobs?page=1&page_size=1",
        "/api/v1/ops/jobs?page=1&page_size=1",
        "/api/v1/ops/alerts?page=1&page_size=1",
        "/api/v1/ops/dead-letters?page=1&page_size=1",
        "/api/v1/ops/audit?page=1&page_size=1",
        "/api/v1/dependencies?page=1&page_size=1",
        "/api/v1/cdc/sources?page=1&page_size=1",
        "/api/v1/governance/terms?page=1&page_size=1",
        "/api/v1/catalog/datasets/page?page=1&page_size=1",
        "/api/v1/asset-catalog?page=1&page_size=1",
        "/api/v1/shared-assets?page=1&page_size=1",
        "/api/v1/asset-requests?page=1&page_size=1",
        "/api/v1/asset-grants?page=1&page_size=1",
    ]
    for path in paths:
        _assert_envelope(client.get(path, headers=headers))


def test_users_pagination_carries_lock_flags():
    headers = _admin()
    body = _assert_envelope(
        TestClient(app).get("/api/v1/users?page=1&page_size=1",
                            headers=headers))
    item = body["items"][0]
    assert "self" in item and "last_admin" in item
    assert "last_platform_admin" in item


def test_members_pagination_returns_an_envelope():
    headers = _admin()
    client = TestClient(app)
    projects = client.get("/api/v1/projects", headers=headers).json()
    assert projects
    body = _assert_envelope(client.get(
        "/api/v1/projects/%d/members?page=1&page_size=1" % projects[0]["id"],
        headers=headers))
    assert body["page"] == 1
