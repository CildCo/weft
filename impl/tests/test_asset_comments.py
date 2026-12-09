from odf.assets.service import create_asset
from odf.db import SessionLocal
from odf.services import asset_comments as service


def _asset(session):
    return create_asset(session, 1, "dashboard", "comments target",
                        {"columns": 12, "widgets": [], "params": []},
                        "admin")


def test_comment_lifecycle_and_activity():
    with SessionLocal() as s:
        asset = _asset(s)
        created = service.add_comment(s, 1, asset.id, "alice",
                                      "please review the SLA")
        assert created["status"] == "open"
        rows = service.list_comments(s, 1, asset.id)
        assert [row["body"] for row in rows] == ["please review the SLA"]

        resolved = service.resolve_comment(s, 1, created["id"], "bob")
        assert resolved["status"] == "resolved"
        assert resolved["resolved_by"] == "bob"

        events = service.activity(s, 1, asset.id)
        kinds = {event["kind"] for event in events}
        assert "comment" in kinds
        assert any(event["action"].startswith("comment")
                   for event in events)


def test_comment_is_project_scoped():
    with SessionLocal() as s:
        asset = _asset(s)
        try:
            service.list_comments(s, 999, asset.id)
            assert False, "expected ValueError"
        except ValueError as error:
            assert "not found" in str(error)
        s.rollback()


def test_comment_validation():
    with SessionLocal() as s:
        asset = _asset(s)
        try:
            service.add_comment(s, 1, asset.id, "alice", "   ")
            assert False, "expected ValueError"
        except ValueError as error:
            assert "1 and 2000" in str(error)
        s.rollback()
