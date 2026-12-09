from fastapi.testclient import TestClient

from odf.assets.service import create_asset
from odf.db import SessionLocal
from odf.main import app
from odf.services.auth import create_token


def _headers(user_id=1):
    return {"Authorization": "Bearer " + create_token(user_id, 1)}


def _user():
    from odf.models import User
    with SessionLocal() as s:
        if not s.get(User, 1):
            s.add(User(id=1, username="v1", password_hash="x",
                       role="admin", active=True))
            s.commit()


def _asset():
    with SessionLocal() as s:
        return create_asset(s, 1, "dashboard", "version target",
                            {"columns": 12, "params": [],
                             "widgets": []}, "admin")


def test_version_detail_returns_content():
    _user()
    asset = _asset()
    client = TestClient(app)
    listing = client.get(f"/api/v1/assets/{asset.id}/versions",
                         headers=_headers())
    assert listing.status_code == 200
    assert listing.json()[0]["version"] == 1
    detail = client.get(f"/api/v1/assets/{asset.id}/versions/1",
                        headers=_headers())
    assert detail.status_code == 200
    assert detail.json()["content"]["columns"] == 12
    missing = client.get(f"/api/v1/assets/{asset.id}/versions/999",
                         headers=_headers())
    assert missing.status_code == 404


def test_impact_returns_empty_for_isolated_asset():
    _user()
    asset = _asset()
    client = TestClient(app)
    response = client.get(f"/api/v1/assets/{asset.id}/impact",
                          headers=_headers())
    assert response.status_code == 200
    body = response.json()
    assert body["ref"] == f"dashboard:{asset.id}"
    assert body["assets"] == []
    assert body["contracts"] == []
