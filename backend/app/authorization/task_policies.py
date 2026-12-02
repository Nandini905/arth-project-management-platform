from app.models import Status
from app.authorization.project_policies import member


def view(user, task, context):
    return member(user, task.project, context)


def update(user, task, context):
    return view(user, task, context) and user.id in (task.created_by, task.assignee_id)


def delete(user, task, context):
    return view(user, task, context) and task.project.owner_id == user.id and task.status == Status.TODO


def complete(user, task, context):
    return bool(task.assignee_id and task.title.strip() and task.description.strip() and task.due_date)
