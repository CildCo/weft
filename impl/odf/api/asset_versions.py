from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from odf.assets.service import get_asset, get_version, list_versions
from odf.db import get_session
from odf.services.auth import require_user
from odf.services.catalog import impact as catalog_impact

router = APIRouter()


def _asset(session, project_id, asset_id):
    asset = get_asset(session, asset_id)
    if not asset or asset.project_id != project_id:
        raise HTTPException(404, "asset not found")
    return asset


@router.get("/assets/{asset_id}/versions")
def versions(asset_id: int, s: Session = Depends(get_session),
             claims: dict = Depends(require_user)):
    asset = _asset(s, claims["project_id"], asset_id)
    rows = list_versions(s, asset.id)
    return [{
        "version": row.version,
        "status": row.status,
        "current": row.id in (asset.draft_version_id,
                              asset.published_version_id),
        "note": row.note,
        "created_by": row.created_by,
        "created_at": row.created_at,
    } for row in rows]


@router.get("/assets/{asset_id}/versions/{version}")
def version_detail(asset_id: int, version: int,
                   s: Session = Depends(get_session),
                   claims: dict = Depends(require_user)):
    asset = _asset(s, claims["project_id"], asset_id)
    row = get_version(s, asset.id, version)
    if not row:
        raise HTTPException(404, "version not found")
    return {
        "version": row.version,
        "status": row.status,
        "note": row.note,
        "created_by": row.created_by,
        "created_at": row.created_at,
        "content": row.content_json or {},
    }


@router.get("/assets/{asset_id}/impact")
def impact(asset_id: int, depth: int = 5,
           s: Session = Depends(get_session),
           claims: dict = Depends(require_user)):
    asset = _asset(s, claims["project_id"], asset_id)
    ref = "%s:%d" % (asset.type, asset.id)
    graph = catalog_impact(s, claims["project_id"], ref, depth)
    ids = {edge.get("to_id") for edge in graph["edges"]
           if isinstance(edge.get("to_id"), int)}
    assets = []
    if ids:
        from odf.models import Asset
        rows = (s.query(Asset)
                .filter(Asset.id.in_(ids),
                        Asset.project_id == claims["project_id"]).all())
        assets = [{
            "id": row.id,
            "name": row.name,
            "type": row.type,
            "published": bool(row.published_version_id),
            "has_contract": bool(row.contract_json),
            "contract_schedule": (row.contract_json or {}).get("schedule", ""),
        } for row in rows]
    contracts = [{
        "asset_id": item["id"],
        "name": item["name"],
        "type": item["type"],
        "schedule": item["contract_schedule"],
    } for item in assets if item["has_contract"]]
    return {"ref": ref, "assets": assets, "contracts": contracts,
            "nodes": graph["nodes"], "edges": graph["edges"]}
