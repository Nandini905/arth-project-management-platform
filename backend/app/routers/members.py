from fastapi import APIRouter, Depends

from app.authorization.policy_engine import authorize, policy_context
from app.core.responses import success
from app.database.connection import get_db
from app.routers.auth import get_current_user
from app.schemas.auth import UserView
from app.schemas.projects import MemberInput
from app.services import projects as service

router = APIRouter(prefix="/api/projects/{pid}/members", tags=["Members"])


@router.get("")
def members(pid: int, db=Depends(get_db), user=Depends(get_current_user)):
    project = service.find_project(db, pid)
    authorize(user, "project:view", project, policy_context(db, user))
    return success([UserView.model_validate(member) for member in service.list_members(db, project)])


@router.post("", status_code=201)
def add(pid: int, data: MemberInput, db=Depends(get_db), user=Depends(get_current_user)):
    project = service.find_project(db, pid, lock=True)
    authorize(user, "project:manage_members", project, policy_context(db, user))
    return success(UserView.model_validate(service.add_member(db, project, data, user)), "Member added.")


@router.delete("/{uid}", status_code=204)
def remove(pid: int, uid: int, db=Depends(get_db), user=Depends(get_current_user)):
    project = service.find_project(db, pid, lock=True)
    context = policy_context(db, user)
    authorize(user, "project:manage_members", project, context)
    authorize(user, "project:remove_member", project, dict(context, target_user_id=uid))
    service.remove_member(db, project, service.find_membership(db, project, uid), user)
