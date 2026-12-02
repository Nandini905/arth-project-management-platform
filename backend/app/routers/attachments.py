from pathlib import PurePath
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy import func, select

from app.authorization.policy_engine import authorize, policy_context
from app.core.responses import success
from app.database.connection import get_db
from app.models import Attachment
from app.routers.auth import get_current_user
from app.services.events import record
from app.services.tasks import find_task

router = APIRouter(prefix="/api/tasks/{tid}/attachments", tags=["Attachments"])
MAX_BYTES = 5 * 1024 * 1024
MAX_ATTACHMENTS = 10


def metadata(item):
    return {"id": item.id, "filename": item.filename, "content_type": item.content_type,
            "size": item.size, "uploader_id": item.uploader_id, "created_at": item.created_at}


def get_attachment(db, tid, aid):
    item = db.scalar(select(Attachment).where(Attachment.task_id == tid, Attachment.id == aid))
    if item is None:
        raise HTTPException(404, "Attachment not found.")
    return item


@router.get("")
def listing(tid: int, db=Depends(get_db), user=Depends(get_current_user)):
    _, task = find_task(db, tid)
    authorize(user, "attachment:view", task, policy_context(db, user))
    items = db.scalars(select(Attachment).where(Attachment.task_id == tid).order_by(Attachment.id.desc()))
    return success([metadata(item) for item in items])


@router.post("", status_code=201)
def upload(tid: int, file: UploadFile = File(...), db=Depends(get_db), user=Depends(get_current_user)):
    project, task = find_task(db, tid, lock=True)
    authorize(user, "attachment:manage", task, policy_context(db, user))
    content = file.file.read(MAX_BYTES + 1)
    if not content or len(content) > MAX_BYTES:
        raise HTTPException(422, "Files must be between 1 byte and 5 MiB.")
    count = db.scalar(select(func.count(Attachment.id)).where(Attachment.task_id == tid))
    if count >= MAX_ATTACHMENTS:
        raise HTTPException(409, "A task can contain up to 10 attachments.")
    filename = PurePath((file.filename or "attachment").replace("\\", "/")).name[:255]
    item = Attachment(task_id=tid, uploader_id=user.id, filename=filename or "attachment",
                      content_type="application/octet-stream", size=len(content), content=content)
    db.add(item)
    record(db, user, "attachment.added", project.id, tid, filename=item.filename)
    db.commit()
    return success(metadata(item), "Attachment uploaded.")


@router.get("/{aid}/download")
def download(tid: int, aid: int, db=Depends(get_db), user=Depends(get_current_user)):
    _, task = find_task(db, tid)
    authorize(user, "attachment:view", task, policy_context(db, user))
    item = get_attachment(db, tid, aid)
    return Response(item.content, media_type="application/octet-stream",
                    headers={"Content-Disposition": "attachment; filename*=UTF-8''" + quote(item.filename, safe=""),
                             "X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})


@router.delete("/{aid}", status_code=204)
def remove(tid: int, aid: int, db=Depends(get_db), user=Depends(get_current_user)):
    project, task = find_task(db, tid, lock=True)
    authorize(user, "attachment:manage", task, policy_context(db, user))
    item = get_attachment(db, tid, aid)
    record(db, user, "attachment.deleted", project.id, tid, filename=item.filename)
    db.delete(item)
    db.commit()
