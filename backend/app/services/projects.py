from fastapi import HTTPException
from sqlalchemy import select

from app.models import Project, ProjectMember, Task, User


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
    db.commit()
    return project


def update_project(db, project, data):
    for key, value in data.model_dump().items():
        setattr(project, key, value)
    db.commit()
    return project


def delete_project(db, project):
    db.delete(project)
    db.commit()


def list_members(db, project):
    return db.scalars(select(User).join(ProjectMember, User.id == ProjectMember.user_id)
                      .where(ProjectMember.project_id == project.id).order_by(User.name)).all()


def add_member(db, project, data):
    user = db.get(User, data.user_id) if data.user_id else db.scalar(select(User).where(User.email == str(data.email).lower()))
    if user is None:
        raise HTTPException(404, "Registered user not found.")
    db.add(ProjectMember(project_id=project.id, user_id=user.id))
    db.commit()
    return user


def remove_member(db, project, membership):
    for task in db.scalars(select(Task).where(Task.project_id == project.id, Task.assignee_id == membership.user_id)):
        task.assignee_id = None
    db.delete(membership)
    db.commit()


def find_membership(db, project, uid):
    membership = db.scalar(select(ProjectMember).where(ProjectMember.project_id == project.id, ProjectMember.user_id == uid))
    if membership is None:
        raise HTTPException(404, "Member not found.")
    return membership
