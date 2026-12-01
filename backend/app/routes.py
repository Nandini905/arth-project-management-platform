from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, func, insert, or_, select, update

from .auth import current
from .db import database, members, projects, tasks, users
from .policy import allowed, authorize
from .schemas import (
    Dashboard,
    Member,
    Membership,
    Priority,
    Project,
    ProjectCard,
    ProjectDetail,
    ProjectView,
    Status,
    Task,
    TaskDetail,
    TaskPage,
    TaskPatch,
    TaskView,
    UserView,
)
from .workspace import (
    project_cards,
    project_scope,
    task_scope,
    validate_task,
    visible_ids,
)

router = APIRouter(prefix="/api", tags=["Workspace"])


@router.get("/projects", response_model=list[ProjectCard])
def list_projects(db=Depends(database), user=Depends(current)):
    return project_cards(db, user["id"])


@router.post("/projects", status_code=201, response_model=ProjectView)
def create_project(data: Project, db=Depends(database), user=Depends(current)):
    project = (
        db.execute(
            insert(projects)
            .values(**data.model_dump(), owner_id=user["id"])
            .returning(projects)
        )
        .mappings()
        .one()
    )
    db.execute(insert(members).values(project_id=project["id"], user_id=user["id"]))
    db.commit()
    return project


@router.get("/projects/{pid}", response_model=ProjectDetail)
def detail(pid: int, db=Depends(database), user=Depends(current)):
    project = project_scope(db, user["id"], pid)
    return dict(
        project, can_manage=allowed(user["id"], "project.update", project, True)
    )


@router.put("/projects/{pid}", response_model=ProjectView)
def edit_project(pid: int, data: Project, db=Depends(database), user=Depends(current)):
    project_scope(db, user["id"], pid, "project.update", lock=True)
    project = (
        db.execute(
            update(projects)
            .where(projects.c.id == pid)
            .values(**data.model_dump(), updated_at=func.now())
            .returning(projects)
        )
        .mappings()
        .one()
    )
    db.commit()
    return project


@router.delete("/projects/{pid}", status_code=204)
def delete_project(pid: int, db=Depends(database), user=Depends(current)):
    project_scope(db, user["id"], pid, "project.delete", lock=True)
    db.execute(delete(projects).where(projects.c.id == pid))
    db.commit()


@router.get("/projects/{pid}/members", response_model=list[UserView])
def roster(pid: int, db=Depends(database), user=Depends(current)):
    project_scope(db, user["id"], pid)
    return (
        db.execute(
            select(users.c.id, users.c.name, users.c.email)
            .join(members)
            .where(members.c.project_id == pid)
            .order_by(users.c.name, users.c.id)
        )
        .mappings()
        .all()
    )


@router.post("/projects/{pid}/members", status_code=201, response_model=Membership)
def add_member(pid: int, data: Member, db=Depends(database), user=Depends(current)):
    project_scope(db, user["id"], pid, "membership.manage", lock=True)
    uid = db.scalar(select(users.c.id).where(users.c.email == str(data.email).lower()))
    if uid is None:
        raise HTTPException(404, "No registered user has that email.")
    db.execute(insert(members).values(project_id=pid, user_id=uid))
    db.commit()
    return {"user_id": uid, "project_id": pid}


@router.delete("/projects/{pid}/members/{uid}", status_code=204)
def remove_member(pid: int, uid: int, db=Depends(database), user=Depends(current)):
    project = project_scope(db, user["id"], pid, "membership.manage", lock=True)
    if uid == project["owner_id"]:
        raise HTTPException(409, "The project owner must remain a member.")
    if db.scalar(
        select(tasks.c.id)
        .where(tasks.c.project_id == pid, tasks.c.assignee_id == uid)
        .limit(1)
    ):
        raise HTTPException(409, "Reassign this member's tasks before removing them.")
    result = db.execute(
        delete(members).where(members.c.project_id == pid, members.c.user_id == uid)
    )
    if not result.rowcount:
        raise HTTPException(404, "Member not found.")
    db.commit()


@router.post("/projects/{pid}/tasks", status_code=201, response_model=TaskView)
def create_task(pid: int, data: Task, db=Depends(database), user=Depends(current)):
    project = project_scope(db, user["id"], pid, "task.create", lock=True)
    values = data.model_dump()
    validate_task(db, user["id"], project, values)
    task = (
        db.execute(
            insert(tasks)
            .values(**values, project_id=pid, creator_id=user["id"])
            .returning(tasks)
        )
        .mappings()
        .one()
    )
    db.commit()
    return task


@router.get("/tasks", response_model=TaskPage)
def list_tasks(
    search: str = Query("", max_length=180),
    status: Status | None = None,
    priority: Priority | None = None,
    project_id: int | None = None,
    mine: bool = False,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db=Depends(database),
    user=Depends(current),
):
    criteria = [tasks.c.project_id.in_(visible_ids(user["id"]))]
    if project_id is not None:
        project_scope(db, user["id"], project_id)
        criteria.append(tasks.c.project_id == project_id)
    if status:
        criteria.append(tasks.c.status == status)
    if priority:
        criteria.append(tasks.c.priority == priority)
    if mine:
        criteria.append(tasks.c.assignee_id == user["id"])
    if search:
        criteria.append(
            or_(
                tasks.c.title.icontains(search, autoescape=True),
                tasks.c.description.icontains(search, autoescape=True),
            )
        )
    total = db.scalar(select(func.count()).select_from(tasks).where(*criteria))
    query = (
        select(tasks, users.c.name.label("assignee"))
        .outerjoin(users, tasks.c.assignee_id == users.c.id)
        .where(*criteria)
        .order_by(tasks.c.id.desc())
        .limit(limit)
        .offset((page - 1) * limit)
    )
    return {
        "items": db.execute(query).mappings().all(),
        "page": page,
        "limit": limit,
        "total": total,
        "pages": (total + limit - 1) // limit,
    }


@router.get("/tasks/{tid}", response_model=TaskDetail)
def task_detail(tid: int, db=Depends(database), user=Depends(current)):
    project, task = task_scope(db, user["id"], tid)
    creator = db.scalar(select(users.c.name).where(users.c.id == task["creator_id"]))
    return dict(
        task,
        creator=creator,
        can_edit=allowed(user["id"], "task.update", project, True, task),
        can_delete=allowed(user["id"], "task.delete", project, True, task),
    )


def save_task(tid, changes, db, uid):
    project, original = task_scope(db, uid, tid, lock=True)
    authorize(uid, "task.update", project, True, original)
    if any(
        changes.get(key, "") is None
        for key in ("title", "description", "priority", "status")
    ):
        raise HTTPException(
            422, "Title, description, priority and status cannot be null."
        )
    validate_task(db, uid, project, {**original, **changes})
    result = (
        db.execute(
            update(tasks)
            .where(tasks.c.id == tid)
            .values(**changes, updated_at=func.now())
            .returning(tasks)
        )
        .mappings()
        .one()
    )
    db.commit()
    return result


@router.put("/tasks/{tid}", response_model=TaskView)
def replace_task(tid: int, data: Task, db=Depends(database), user=Depends(current)):
    return save_task(tid, data.model_dump(), db, user["id"])


@router.patch("/tasks/{tid}", response_model=TaskView)
def patch_task(tid: int, data: TaskPatch, db=Depends(database), user=Depends(current)):
    return save_task(tid, data.model_dump(exclude_unset=True), db, user["id"])


@router.delete("/tasks/{tid}", status_code=204)
def delete_task(tid: int, db=Depends(database), user=Depends(current)):
    project, task = task_scope(db, user["id"], tid, lock=True)
    authorize(user["id"], "task.delete", project, True, task)
    db.execute(delete(tasks).where(tasks.c.id == tid))
    db.commit()


@router.get("/dashboard/stats", response_model=Dashboard)
def statistics(db=Depends(database), user=Depends(current)):
    scope = visible_ids(user["id"])
    total_projects = db.scalar(
        select(func.count()).select_from(members).where(members.c.user_id == user["id"])
    )
    total, completed, active = db.execute(
        select(
            func.count(),
            func.count().filter(tasks.c.status == "Completed"),
            func.count(func.distinct(tasks.c.project_id)).filter(
                tasks.c.status != "Completed"
            ),
        )
        .select_from(tasks)
        .where(tasks.c.project_id.in_(scope))
    ).one()
    return dict(
        total_projects=total_projects,
        active_projects=active,
        total_tasks=total,
        completed_tasks=completed,
        pending_tasks=total - completed,
    )
