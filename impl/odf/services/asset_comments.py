from datetime import datetime, timezone

from odf.models import Asset, AssetComment, AssetVersion, AuditLog


def _asset(session, project_id, asset_id):
    asset = session.get(Asset, asset_id)
    if not asset or asset.project_id != project_id:
        raise ValueError("asset not found")
    return asset


def _comment(comment):
    return {
        "id": comment.id,
        "asset_id": comment.asset_id,
        "actor": comment.actor,
        "body": comment.body,
        "status": comment.status,
        "created_at": comment.created_at.isoformat()
        if comment.created_at else None,
        "resolved_at": comment.resolved_at.isoformat()
        if comment.resolved_at else None,
        "resolved_by": comment.resolved_by,
    }


def list_comments(session, project_id, asset_id):
    _asset(session, project_id, asset_id)
    rows = (session.query(AssetComment)
            .filter_by(project_id=project_id, asset_id=asset_id)
            .order_by(AssetComment.created_at.desc()).all())
    return [_comment(row) for row in rows]


def add_comment(session, project_id, asset_id, actor, body):
    _asset(session, project_id, asset_id)
    text = str(body or "").strip()
    if not 1 <= len(text) <= 2000:
        raise ValueError("comment must be between 1 and 2000 characters")
    row = AssetComment(project_id=project_id, asset_id=asset_id,
                       actor=actor, body=text)
    session.add(row)
    session.commit()
    session.refresh(row)
    return _comment(row)


def resolve_comment(session, project_id, comment_id, actor, status="resolved"):
    row = session.get(AssetComment, comment_id)
    if not row or row.project_id != project_id:
        raise ValueError("comment not found")
    if status not in ("open", "resolved"):
        raise ValueError("invalid status")
    row.status = status
    if status == "resolved":
        row.resolved_at = datetime.now(timezone.utc)
        row.resolved_by = actor
    else:
        row.resolved_at = None
        row.resolved_by = None
    session.commit()
    session.refresh(row)
    return _comment(row)


def activity(session, project_id, asset_id, limit=50):
    _asset(session, project_id, asset_id)
    entries = []
    for row in (session.query(AuditLog)
                .filter_by(target=str(asset_id))
                .order_by(AuditLog.at.desc()).limit(limit).all()):
        entries.append({
            "kind": "audit",
            "at": row.at.isoformat() if row.at else None,
            "actor": row.actor,
            "action": row.action,
            "detail": row.detail_json or {},
        })
    for row in (session.query(AssetVersion)
                .filter_by(asset_id=asset_id)
                .order_by(AssetVersion.created_at.desc()).limit(limit).all()):
        entries.append({
            "kind": "version",
            "at": row.created_at.isoformat() if row.created_at else None,
            "actor": row.created_by,
            "action": f"version {row.version} ({row.status})",
            "detail": {"version": row.version, "status": row.status,
                       "note": row.note},
        })
    for row in (session.query(AssetComment)
                .filter_by(project_id=project_id, asset_id=asset_id)
                .order_by(AssetComment.created_at.desc()).limit(limit).all()):
        entries.append({
            "kind": "comment",
            "at": row.created_at.isoformat() if row.created_at else None,
            "actor": row.actor,
            "action": "comment",
            "detail": {"body": row.body, "status": row.status},
        })
        if row.resolved_at:
            entries.append({
                "kind": "comment",
                "at": row.resolved_at.isoformat(),
                "actor": row.resolved_by,
                "action": f"comment {row.status}",
                "detail": {"body": row.body},
            })
    entries.sort(key=lambda item: item["at"] or "", reverse=True)
    return entries[:limit]
