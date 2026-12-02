from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import joinedload

from app.models import ProjectMember, Task, User
from app.schemas.tasks import TaskView
from app.services.projects import find_project
from app.services.events import record, queue_email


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


def save(db, task, actor, action, previous_assignee=None, previous_status=None):
    validate_assignee(db, task.project_id, task.assignee_id)
    db.add(task)
    db.flush()
    record(db, actor, action, task.project_id, task.id, title=task.title, status=task.status.value)
    if task.assignee_id and task.assignee_id != previous_assignee:
        assignee = db.get(User, task.assignee_id)
        queue_email(db, assignee.email, "Task assigned", f"You have been assigned: {task.title}")
    if previous_status is not None and task.status != previous_status and task.assignee_id:
        assignee = db.get(User, task.assignee_id)
        queue_email(db, assignee.email, "Task status changed", f"{task.title} is now {task.status.value}.")
    db.commit()
    return task


def delete(db, task, actor):
    record(db, actor, "task.deleted", task.project_id, task.id, title=task.title)
    db.delete(task)
    db.commit()


def list_tasks(db, scope, search, status, priority, project_id, page, limit, user, context):
    from app.authorization.policy_engine import capabilities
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
    items = db.execute(select(Task, User.name).options(joinedload(Task.project)).outerjoin(User, User.id == Task.assignee_id)
                       .where(*filters).order_by(Task.id.desc()).offset((page-1)*limit).limit(limit))
    return {"items": [dict(TaskView.model_validate(task).model_dump(), assignee=name,
                           permissions=capabilities(user, task, ["task:update"], context)) for task, name in items],
            "page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit}
