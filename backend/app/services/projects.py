from fastapi import HTTPException
from sqlalchemy import select

from app.models import Project, ProjectMember, Status, Task, User
from app.services.events import record, queue_email


def find_project(db, pid, lock=False):
    query = select(Project).where(Project.id == pid)
    if lock:
        query = query.with_for_update()
    project = db.scalar(query)
    if project is None:
        raise HTTPException(404, "Project not found.")
    return project


def create_project(db, user, data):
    project = Project(**data.model_dump(), owner_id=user.id)
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id))
    record(db, user, "project.created", project.id, name=project.name)
    db.commit()
    return project


def update_project(db, project, data, actor):
    for key, value in data.model_dump().items():
        setattr(project, key, value)
    record(db, actor, "project.updated", project.id, name=project.name)
    db.commit()
    return project


def delete_project(db, project, actor):
    record(db, actor, "project.deleted", project.id, name=project.name)
    db.delete(project)
    db.commit()


def list_members(db, project):
    return db.scalars(select(User).join(ProjectMember, User.id == ProjectMember.user_id)
                      .where(ProjectMember.project_id == project.id).order_by(User.name)).all()


def add_member(db, project, data, actor):
    user = db.get(User, data.user_id) if data.user_id else db.scalar(select(User).where(User.email == str(data.email).lower()))
    if user is None:
        raise HTTPException(404, "Registered user not found.")
    db.add(ProjectMember(project_id=project.id, user_id=user.id))
    record(db, actor, "member.added", project.id, member_id=user.id, member_name=user.name)
    queue_email(db, user.email, "Added to a project", f"You have been added to {project.name}.")
    db.commit()
    return user


def remove_member(db, project, membership, actor):
    for task in db.scalars(select(Task).where(Task.project_id == project.id, Task.assignee_id == membership.user_id)):
        previous_status = task.status.value
        task.assignee_id = None
        if task.status == Status.COMPLETED:
            task.status = Status.TODO
        record(db, actor, "task.unassigned", project.id, task.id, title=task.title, previous_status=previous_status, status=task.status.value)
    record(db, actor, "member.removed", project.id, member_id=membership.user_id)
    db.delete(membership)
    db.commit()


def find_membership(db, project, uid):
    membership = db.scalar(select(ProjectMember).where(ProjectMember.project_id == project.id, ProjectMember.user_id == uid))
    if membership is None:
        raise HTTPException(404, "Member not found.")
    return membership
