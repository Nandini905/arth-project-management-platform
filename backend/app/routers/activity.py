from fastapi import APIRouter, Depends, Query
from sqlalchemy import select

from app.authorization.policy_engine import authorize, policy_context
from app.core.responses import success
from app.database.connection import get_db
from app.models import AuditEvent
from app.routers.auth import get_current_user
from app.services.projects import find_project

router = APIRouter(prefix="/api/projects/{pid}", tags=["Activity"])
audit_router = APIRouter(prefix="/api/audit", tags=["Audit"])


@audit_router.get("/me")
def my_audit(before: int | None = Query(None, gt=0), limit: int = Query(30, ge=1, le=100),
             db=Depends(get_db), user=Depends(get_current_user)):
    query = select(AuditEvent).where(AuditEvent.actor_id == user.id)
    if before is not None:
        query = query.where(AuditEvent.id < before)
    rows = db.scalars(query.order_by(AuditEvent.id.desc()).limit(limit + 1)).all()
    items = [{"id": event.id, "action": event.action, "project_id": event.project_id,
              "task_id": event.task_id, "created_at": event.created_at} for event in rows[:limit]]
    return success({"items": items, "next_before": items[-1]["id"] if len(rows) > limit else None})


@router.get("/activity")
def activity(pid: int, before: int | None = Query(None, gt=0), limit: int = Query(30, ge=1, le=100), task_id: int | None = Query(None, gt=0),
             db=Depends(get_db), user=Depends(get_current_user)):
    project = find_project(db, pid)
    authorize(user, "project:view", project, policy_context(db, user))
    query = select(AuditEvent).where(AuditEvent.project_id == pid)
    if before is not None:
        query = query.where(AuditEvent.id < before)
    if task_id is not None:
        query = query.where(AuditEvent.task_id == task_id)
    rows = db.scalars(query.order_by(AuditEvent.id.desc()).limit(limit + 1)).all()
    items = [{"id": e.id, "actor_name": e.actor_name, "action": e.action,
              "task_id": e.task_id, "details": e.details, "created_at": e.created_at} for e in rows[:limit]]
    return success({"items": items, "next_before": items[-1]["id"] if len(rows) > limit else None})
