from app.authorization import project_policies as project
from app.authorization import task_policies as task
from app.authorization.authorization_errors import AuthorizationError


POLICIES = {
    "project:view": (project.member, "Project membership is required."),
    "project:update": (project.owner, "Only the project owner can update it."),
    "project:delete": (project.owner, "Only the project owner can delete it."),
    "project:manage_members": (project.owner, "Only the project owner can manage members."),
    "project:remove_member": (project.remove_member, "The owner must remain a project member."),
    "task:create": (project.member, "Project membership is required to create tasks."),
    "task:view": (task.view, "Project membership is required."),
    "task:update": (task.update, "Only the task creator or assignee can edit it."),
    "task:delete": (task.delete, "Only the project owner can delete Todo tasks."),
    "task:complete": (task.complete, "Completion requires an assignee, title, description and due date."),
}


def authorize(user, action, resource, context=None):
    policy = POLICIES.get(action)
    if policy is None:
        raise AuthorizationError("Action unavailable.")
    check, reason = policy
    if not check(user, resource, context or {}):
        raise AuthorizationError(reason)


def policy_context(db, user):
    return {"member_project_ids": set(db.scalars(project.visible_projects(user)))}


def capabilities(user, resource, actions, context):
    result = {}
    for action in actions:
        try:
            authorize(user, action, resource, context)
            result[action] = True
        except AuthorizationError:
            result[action] = False
    return result
