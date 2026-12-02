from fastapi import HTTPException
from sqlalchemy import func, or_, select

from app.models import ProjectMember, Task, User
from app.schemas.tasks import TaskView
from app.services.projects import find_project


def find_task(db, tid, lock=False):
    pid = db.scalar(select(Task.project_id).where(Task.id == tid))
    if pid is None:
        raise HTTPException(404, "Task not found.")
    project = find_project(db, pid, lock=lock)
    task = db.get(Task, tid, populate_existing=True)
    if task is None:
        raise HTTPException(404, "Task not found.")
    return project, task


def validate_assignee(db, pid, uid):
    if uid is not None and db.scalar(select(ProjectMember.id).where(
        ProjectMember.project_id == pid, ProjectMember.user_id == uid
    )) is None:
        raise HTTPException(422, "Assignee must be a project member.")


def save(db, task):
    validate_assignee(db, task.project_id, task.assignee_id)
    db.add(task)
    db.commit()
    return task


def delete(db, task):
    db.delete(task)
    db.commit()


def list_tasks(db, scope, search, status, priority, project_id, page, limit):
    filters = [Task.project_id.in_(scope)]
    if project_id is not None:
        filters.append(Task.project_id == project_id)
    if search:
        filters.append(or_(Task.title.icontains(search, autoescape=True), Task.description.icontains(search, autoescape=True)))
    if status:
        filters.append(Task.status == status)
    if priority:
        filters.append(Task.priority == priority)
    total = db.scalar(select(func.count(Task.id)).where(*filters))
    items = db.execute(select(Task, User.name).outerjoin(User, User.id == Task.assignee_id)
                       .where(*filters).order_by(Task.id.desc()).offset((page-1)*limit).limit(limit))
    return {"items": [dict(TaskView.model_validate(task).model_dump(), assignee=name) for task, name in items],
            "page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit}
