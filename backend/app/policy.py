"""Each action allows any listed conjunction. Unknown actions deny access."""

import json
from pathlib import Path

from fastapi import HTTPException

RULES = json.loads(Path(__file__).with_name("policies.json").read_text())


def allowed(user, action, project, member, task=None):
    task = task or {}
    facts = {
        "member": member,
        "owner": user == project["owner_id"],
        "creator": user == task.get("creator_id"),
        "assignee": user == task.get("assignee_id"),
        "todo": task.get("status") == "Todo",
        "assigned": task.get("assignee_id") is not None,
        "filled": bool(
            task.get("title", "").strip() and task.get("description", "").strip()
        ),
    }
    return any(all(facts[key] for key in group) for group in RULES.get(action, []))


def authorize(*args):
    if not allowed(*args):
        if args[1] == "task.complete":
            raise HTTPException(
                422, "A completed task needs a title, description and assignee."
            )
        raise HTTPException(403, "This action is unavailable for your account.")
