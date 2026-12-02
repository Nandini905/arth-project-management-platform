from fastapi import APIRouter, Depends, Query, HTTPException

from app.authorization.policy_engine import authorize, capabilities, policy_context
from app.authorization.project_policies import visible_projects
from app.core.responses import success
from app.database.connection import get_db
from app.models import Priority, Status, Task, User
from app.routers.auth import get_current_user
from app.schemas.tasks import TaskInput, TaskPatch, TaskView
from app.services import tasks as service
from app.services.projects import find_project

router = APIRouter(prefix="/api", tags=["Tasks"])


@router.post("/projects/{pid}/tasks", status_code=201)
def create(pid: int, data: TaskInput, db=Depends(get_db), user=Depends(get_current_user)):
    project = find_project(db, pid, lock=True)
    context = policy_context(db, user)
    authorize(user, "task:create", project, context)
    task = Task(**data.model_dump(), project_id=pid, created_by=user.id)
    if task.status == Status.COMPLETED:
        authorize(user, "task:complete", task, context)
    return success(TaskView.model_validate(service.save(db, task, user, "task.created")), "Task created.")


@router.get("/tasks")
def list_all(search: str = Query("", max_length=180), status: Status | None = None, priority: Priority | None = None,
             project_id: int | None = None, page: int = Query(1, ge=1), limit: int = Query(10, ge=1, le=100),
             db=Depends(get_db), user=Depends(get_current_user)):
    if project_id is not None:
        authorize(user, "project:view", find_project(db, project_id), policy_context(db, user))
    return success(service.list_tasks(db, visible_projects(user), search, status, priority, project_id, page, limit, user, policy_context(db, user)))


@router.get("/projects/{pid}/tasks")
def list_project(pid: int, search: str = Query("", max_length=180), status: Status | None = None,
                 priority: Priority | None = None, page: int = Query(1, ge=1), limit: int = Query(10, ge=1, le=100),
                 db=Depends(get_db), user=Depends(get_current_user)):
    return list_all(search, status, priority, pid, page, limit, db, user)


@router.get("/tasks/{tid}")
def detail(tid: int, db=Depends(get_db), user=Depends(get_current_user)):
    project, task = service.find_task(db, tid)
    context = policy_context(db, user)
    authorize(user, "task:view", task, context)
    return success(dict(TaskView.model_validate(task).model_dump(), creator=db.get(User, task.created_by).name,
                        permissions=capabilities(user, task, ["task:update", "task:delete", "attachment:manage"], context)))


def edit(tid, changes, db, user):
    project, task = service.find_task(db, tid, lock=True)
    context = policy_context(db, user)
    authorize(user, "task:update", task, context)
    previous_assignee, previous_status = task.assignee_id, task.status
    if any(changes.get(field, "") is None for field in ("title", "description", "status", "priority")):
        raise HTTPException(422, "Required fields cannot be null.")
    for field, value in changes.items():
        setattr(task, field, value)
    if task.status == Status.COMPLETED:
        authorize(user, "task:complete", task, context)
    return success(TaskView.model_validate(service.save(db, task, user, "task.updated", previous_assignee, previous_status)), "Task updated.")


@router.put("/tasks/{tid}")
def replace(tid: int, data: TaskInput, db=Depends(get_db), user=Depends(get_current_user)):
    return edit(tid, data.model_dump(), db, user)


@router.patch("/tasks/{tid}")
def patch(tid: int, data: TaskPatch, db=Depends(get_db), user=Depends(get_current_user)):
    return edit(tid, data.model_dump(exclude_unset=True), db, user)


@router.delete("/tasks/{tid}", status_code=204)
def delete(tid: int, db=Depends(get_db), user=Depends(get_current_user)):
    project, task = service.find_task(db, tid, lock=True)
    authorize(user, "task:delete", task, policy_context(db, user))
    service.delete(db, task, user)
