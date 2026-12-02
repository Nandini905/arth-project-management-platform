from datetime import date
from types import SimpleNamespace as Obj

import pytest

from app.authorization.policy_engine import authorize
from app.authorization.authorization_errors import AuthorizationError
from app.models import Status


@pytest.mark.parametrize("action,allow,deny", [
    ("project:view", 2, 4),
    ("project:update", 1, 2),
    ("project:delete", 1, 2),
    ("task:create", 2, 4),
    ("task:update", 2, 1),
    ("task:delete", 1, 2),
])
def test_policy_pairs(action, allow, deny):
    project = Obj(id=10, owner_id=1)
    task = Obj(project=project, created_by=2, assignee_id=3, status=Status.TODO)
    resource = task if action in ("task:update", "task:delete") else project
    for uid, permitted in [(allow, True), (deny, False)]:
        context = {"member_project_ids": {10} if uid in (1, 2, 3) else set()}
        if permitted:
            authorize(Obj(id=uid), action, resource, context)
        else:
            with pytest.raises(AuthorizationError):
                authorize(Obj(id=uid), action, resource, context)


@pytest.mark.parametrize("missing", ["assignee_id", "title", "description", "due_date"])
def test_completion(missing):
    task = Obj(assignee_id=2, title="Review", description="Check copy", due_date=date.today())
    authorize(Obj(id=2), "task:complete", task)
    setattr(task, missing, "" if missing in ("title", "description") else None)
    with pytest.raises(AuthorizationError):
        authorize(Obj(id=2), "task:complete", task)
