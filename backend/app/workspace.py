"""Project-scoped reads and serialized writes shared by the HTTP routes."""

from fastapi import HTTPException
from sqlalchemy import func, select

from .db import members, projects, tasks, users
from .policy import authorize


def visible_ids(uid):
    return select(members.c.project_id).where(members.c.user_id == uid)


def project_scope(db, uid, pid, action="project.view", lock=False):
    query = select(projects).where(projects.c.id == pid)
    if lock:
        query = query.with_for_update()
    project = db.execute(query).mappings().first()
    if not project:
        raise HTTPException(404, "Project not found.")
    member = (
        db.execute(
            select(members.c.user_id).where(
                members.c.project_id == pid, members.c.user_id == uid
            )
        ).scalar_one_or_none()
        is not None
    )
    authorize(uid, action, project, member)
    return project


def task_scope(db, uid, tid, lock=False):
    pid = db.scalar(select(tasks.c.project_id).where(tasks.c.id == tid))
    if pid is None:
        raise HTTPException(404, "Task not found.")
    project = project_scope(db, uid, pid, lock=lock)
    task = db.execute(select(tasks).where(tasks.c.id == tid)).mappings().first()
    if not task:
        raise HTTPException(404, "Task not found.")
    return project, task


def validate_task(db, uid, project, values):
    assignee = values["assignee_id"]
    if assignee is not None and not db.scalar(
        select(members.c.user_id).where(
            members.c.project_id == project["id"], members.c.user_id == assignee
        )
    ):
        raise HTTPException(422, "Choose an assignee from this project.")
    if values["status"] == "Completed":
        authorize(uid, "task.complete", project, True, values)


def project_cards(db, uid):
    def count_for(table):
        return (
            select(func.count())
            .select_from(table)
            .where(table.c.project_id == projects.c.id)
            .scalar_subquery()
        )

    query = (
        select(
            projects,
            users.c.name.label("owner"),
            count_for(tasks).label("task_count"),
            count_for(members).label("member_count"),
        )
        .join(users, users.c.id == projects.c.owner_id)
        .where(projects.c.id.in_(visible_ids(uid)))
        .order_by(projects.c.id.desc())
    )
    return db.execute(query).mappings().all()
