from datetime import datetime, timezone

from odf.models import ChangeRequest
from odf.services.approval import verify_token
from odf.services.audit import write_audit


def actor_name(session, actor: str) -> str:
    from odf.models import User
    try:
        user_id = int(actor)
    except (TypeError, ValueError):
        return str(actor)
    user = session.get(User, user_id)
    return user.username if user else str(actor)


def propose(session, project_id: int, actor: str, action: str, target: int,
            payload: dict | None = None) -> ChangeRequest:
    c = ChangeRequest(project_id=project_id, actor=actor, action=action,
                      target=str(target), payload_json=payload or {},
                      status="proposed")
    session.add(c)
    session.commit()
    session.refresh(c)
    from odf.services.notifications import notify
    notify(session, project_id, "approval", "新的变更申请：%s" % action,
           "申请人：%s" % actor_name(session, actor), "/changes")
    return c


def list_changes(session, status: str | None = None,
                 project_id: int | None = None, page: int | None = None,
                 page_size: int = 20, q: str | None = None):
    from sqlalchemy import or_
    from odf.services.pagination import envelope, limits
    query = session.query(ChangeRequest)
    if status:
        query = query.filter_by(status=status)
    if project_id is not None:
        query = query.filter_by(project_id=project_id)
    if q:
        like = "%%%s%%" % q
        query = query.filter(or_(ChangeRequest.action.ilike(like),
                                 ChangeRequest.target.ilike(like)))
    ordered = query.order_by(ChangeRequest.id.desc())
    if page is None:
        return ordered.limit(200).all()
    page, page_size = limits(page, page_size)
    total = query.order_by(None).count()
    rows = ordered.offset((page - 1) * page_size).limit(page_size).all()
    return envelope(rows, total, page, page_size)


def apply(session, change_id: int, approval_token: str) -> ChangeRequest:
    c = session.get(ChangeRequest, change_id)
    if not c:
        raise ValueError("change not found")
    if not verify_token(int(c.target), c.action, approval_token):
        raise PermissionError("approval required")

    if c.action in ("publish_pipeline", "pause_pipeline",
                      "resume_pipeline", "rollback_pipeline"):
        from odf.assets.service import publish_asset, rollback_asset
        from odf.models import Asset
        a = session.get(Asset, int(c.target))
        if not a or a.type != "pipeline" or a.project_id != c.project_id:
            raise ValueError("pipeline not found")
        if c.action == "publish_pipeline":
            publish_asset(session, a.id, c.actor)
        elif c.action == "pause_pipeline":
            a.enabled = False
            session.commit()
        elif c.action == "resume_pipeline":
            a.enabled = True
            session.commit()
        else:
            rollback_asset(session, a.id,
                           int(c.payload_json["version"]), c.actor)
    elif c.action in ("publish_api", "rollback_api", "enable_api",
                      "revoke_api"):
        from odf.assets.service import publish_asset, rollback_asset
        from odf.models import Asset
        a = session.get(Asset, int(c.target))
        if not a or a.type != "api" or a.project_id != c.project_id:
            raise ValueError("API not found")
        if c.action == "publish_api":
            publish_asset(session, a.id, c.actor)
            a.enabled = True
            session.commit()
        elif c.action == "rollback_api":
            rollback_asset(session, a.id,
                           int(c.payload_json["version"]), c.actor)
            a.enabled = True
            session.commit()
        elif c.action == "enable_api":
            if not a.published_version_id:
                raise ValueError("API is not published")
            a.enabled = True
            session.commit()
        else:
            a.enabled = False
            session.commit()
    elif c.action in ("publish_model", "rollback_model"):
        from odf.assets.service import publish_asset, rollback_asset
        from odf.models import Asset
        a = session.get(Asset, int(c.target))
        if not a or a.type != "model" or a.project_id != c.project_id:
            raise ValueError("model not found")
        if c.action == "publish_model":
            publish_asset(session, a.id, c.actor)
        else:
            rollback_asset(session, a.id,
                           int(c.payload_json["version"]), c.actor)
    elif c.action in ("publish_dataset", "rollback_dataset",
                      "publish_metric", "rollback_metric"):
        from odf.assets.service import publish_asset, rollback_asset
        from odf.models import Asset
        a = session.get(Asset, int(c.target))
        expected = "dataset" if c.action.endswith("dataset") else "metric"
        if not a or a.type != expected or a.project_id != c.project_id:
            raise ValueError("%s not found" % expected)
        if c.action.startswith("publish"):
            publish_asset(session, a.id, c.actor)
        else:
            rollback_asset(session, a.id,
                           int(c.payload_json["version"]), c.actor)
    elif c.action in ("publish_dashboard", "rollback_dashboard"):
        from odf.assets.service import publish_asset, rollback_asset
        from odf.models import Asset
        a = session.get(Asset, int(c.target))
        if not a or a.type != "dashboard" or \
                a.project_id != c.project_id:
            raise ValueError("dashboard not found")
        if c.action == "publish_dashboard":
            publish_asset(session, a.id, c.actor)
        else:
            rollback_asset(session, a.id,
                           int(c.payload_json["version"]), c.actor)
    elif c.action in ("publish_app", "rollback_app"):
        from odf.assets.service import publish_asset, rollback_asset
        from odf.models import Asset
        a = session.get(Asset, int(c.target))
        if not a or a.type != "app" or a.project_id != c.project_id:
            raise ValueError("app not found")
        if c.action == "publish_app":
            publish_asset(session, a.id, c.actor)
        else:
            rollback_asset(session, a.id,
                           int(c.payload_json["version"]), c.actor)
    else:
        raise ValueError("unsupported action: %s" % c.action)

    write_audit(session, c.actor, c.action, c.target, c.payload_json)
    c.status = "applied"
    c.applied_at = datetime.now(timezone.utc)
    session.commit()
    return c


def withdraw(session, change_id: int, actor: str,
             project_id: int | None = None) -> ChangeRequest:
    c = session.get(ChangeRequest, change_id)
    if not c or (project_id is not None and c.project_id != project_id):
        raise ValueError("change not found")
    if c.status != "proposed":
        raise ValueError("only proposed changes can be withdrawn")
    c.status = "withdrawn"
    session.commit()
    write_audit(session, actor, "withdraw_change", str(c.id),
                {"action": c.action})
    return c
