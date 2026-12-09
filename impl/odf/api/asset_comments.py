from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from odf.db import get_session
from odf.services import asset_comments as service
from odf.services.auth import require_editor, require_user

router = APIRouter()


class CommentIn(BaseModel):
    body: str


class CommentPatch(BaseModel):
    status: str = "resolved"


def _value_error(error):
    message = str(error)
    raise HTTPException(404 if "not found" in message else 400, message)


@router.get("/assets/{asset_id}/comments")
def list_comments(asset_id: int, s: Session = Depends(get_session),
                  claims: dict = Depends(require_user)):
    try:
        return service.list_comments(s, claims["project_id"], asset_id)
    except ValueError as error:
        _value_error(error)


@router.post("/assets/{asset_id}/comments")
def add_comment(asset_id: int, body: CommentIn,
                s: Session = Depends(get_session),
                claims: dict = Depends(require_editor)):
    try:
        return service.add_comment(s, claims["project_id"], asset_id,
                                   claims["sub"], body.body)
    except ValueError as error:
        _value_error(error)


@router.patch("/assets/comments/{comment_id}")
def patch_comment(comment_id: int, body: CommentPatch,
                  s: Session = Depends(get_session),
                  claims: dict = Depends(require_editor)):
    try:
        return service.resolve_comment(s, claims["project_id"], comment_id,
                                       claims["sub"], body.status)
    except ValueError as error:
        _value_error(error)


@router.get("/assets/{asset_id}/activity")
def activity(asset_id: int, limit: int = 50,
             s: Session = Depends(get_session),
             claims: dict = Depends(require_user)):
    try:
        return service.activity(s, claims["project_id"], asset_id, limit)
    except ValueError as error:
        _value_error(error)
