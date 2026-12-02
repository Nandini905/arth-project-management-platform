from sqlalchemy import select

from app.models import ProjectMember


def visible_projects(user):
    return select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)


def member(user, project, context):
    return project.id in context["member_project_ids"]


def owner(user, project, context):
    return project.owner_id == user.id


def remove_member(user, project, context):
    return owner(user, project, context) and context["target_user_id"] != project.owner_id
