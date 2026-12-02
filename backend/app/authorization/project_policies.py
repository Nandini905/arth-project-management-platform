from sqlalchemy import select

from app.models import ProjectMember


def visible_projects(user):
    return select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)


def member(user, project, context):
    return project.id in context["member_project_ids"]


def owner(user, project, context):
    return project.owner_id == user.id


def target_not_owner(user, project, context):
    return context.get("target_user_id") != project.owner_id and "target_user_id" in context
