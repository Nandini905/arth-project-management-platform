from fastapi import APIRouter, Depends
from sqlalchemy import func, select

from app.authorization.project_policies import visible_projects
from app.core.responses import success
from app.database.connection import get_db
from app.models import Project, Status, Task
from app.routers.auth import get_current_user
from app.schemas.projects import ProjectView
from app.schemas.tasks import TaskView

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats")
def stats(db=Depends(get_db), user=Depends(get_current_user)):
    scope = visible_projects(user)
    projects = db.scalar(select(func.count(Project.id)).where(Project.id.in_(scope)))
    total, completed, active = db.execute(select(
        func.count(Task.id),
        func.count(Task.id).filter(Task.status == Status.COMPLETED),
        func.count(func.distinct(Task.project_id)).filter(Task.status != Status.COMPLETED),
    ).where(Task.project_id.in_(scope))).one()
    recent_projects = db.scalars(select(Project).where(Project.id.in_(scope)).order_by(Project.id.desc()).limit(5))
    recent_tasks = db.scalars(select(Task).where(Task.project_id.in_(scope)).order_by(Task.updated_at.desc(), Task.id.desc()).limit(5))
    return success({
        "total_projects": projects, "active_projects": active, "total_tasks": total,
        "completed_tasks": completed, "pending_tasks": total - completed,
        "recent_projects": [ProjectView.model_validate(p) for p in recent_projects],
        "recent_tasks": [TaskView.model_validate(t) for t in recent_tasks],
    })
