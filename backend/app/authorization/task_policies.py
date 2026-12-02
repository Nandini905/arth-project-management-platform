from app.models import Status
from app.authorization.project_policies import member


def view(user, task, context):
    return member(user, task.project, context)


def creator(user, task, context):
    return user.id == task.created_by


def assignee(user, task, context):
    return user.id == task.assignee_id


def owner(user, task, context):
    return task.project.owner_id == user.id


def todo(user, task, context):
    return task.status == Status.TODO
