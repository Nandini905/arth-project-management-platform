from app.authorization import project_policies as project
from app.authorization import task_policies as task
from app.authorization.authorization_errors import AuthorizationError
import json
from pathlib import Path


PREDICATES = {
    "project_member": project.member,
    "project_owner": project.owner,
    "target_not_owner": project.target_not_owner,
    "task_member": task.view,
    "task_creator": task.creator,
    "task_assignee": task.assignee,
    "task_project_owner": task.owner,
    "task_todo": task.todo,
    "has_assignee": lambda user, task, context: task.assignee_id is not None,
    "has_title": lambda user, task, context: bool(task.title and task.title.strip()),
    "has_description": lambda user, task, context: bool(task.description and task.description.strip()),
    "has_due_date": lambda user, task, context: task.due_date is not None,
}
POLICIES = json.loads(Path(__file__).with_name("policies.json").read_text())
for action, policy in POLICIES.items():
    groups = policy.get("allow")
    if (not isinstance(groups, list) or not groups or not isinstance(policy.get("reason"), str)
            or any(not isinstance(group, list) or not group or any(key not in PREDICATES for key in group) for group in groups)):
        raise ValueError(f"Invalid policy configuration for {action}")


def authorize(user, action, resource, context=None):
    policy = POLICIES.get(action)
    if policy is None:
        raise AuthorizationError("Action unavailable.")
    if not any(all(PREDICATES[condition](user, resource, context or {}) for condition in group)
               for group in policy["allow"]):
        raise AuthorizationError(policy["reason"])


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
