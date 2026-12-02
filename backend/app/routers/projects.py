from fastapi import APIRouter, Depends
from sqlalchemy import func, select

from app.authorization.policy_engine import authorize, capabilities, policy_context
from app.authorization.project_policies import visible_projects
from app.core.responses import success
from app.database.connection import get_db
from app.models import Project, ProjectMember, Task, User
from app.routers.auth import get_current_user
from app.schemas.projects import ProjectInput, ProjectView
from app.services import projects as service

router = APIRouter(prefix="/api/projects", tags=["Projects"])


@router.get("")
def list_projects(db=Depends(get_db), user=Depends(get_current_user)):
    members = select(func.count(ProjectMember.id)).where(ProjectMember.project_id == Project.id).scalar_subquery()
    tasks = select(func.count(Task.id)).where(Task.project_id == Project.id).scalar_subquery()
    rows = db.execute(select(Project, User.name, members, tasks).join(User, Project.owner_id == User.id)
                      .where(Project.id.in_(visible_projects(user))).order_by(Project.id.desc()))
    return success([dict(ProjectView.model_validate(p).model_dump(), owner=name, member_count=m, task_count=t) for p, name, m, t in rows])


@router.post("", status_code=201)
def create(data: ProjectInput, db=Depends(get_db), user=Depends(get_current_user)):
    project = service.create_project(db, user, data)
    return success(ProjectView.model_validate(project), "Project created.")


@router.get("/{pid}")
def detail(pid: int, db=Depends(get_db), user=Depends(get_current_user)):
    project = service.find_project(db, pid)
    context = policy_context(db, user)
    authorize(user, "project:view", project, context)
    return success(dict(ProjectView.model_validate(project).model_dump(),
                        permissions=capabilities(user, project, ["project:update", "project:delete", "project:manage_members"], context)))


@router.put("/{pid}")
def update(pid: int, data: ProjectInput, db=Depends(get_db), user=Depends(get_current_user)):
    project = service.find_project(db, pid, lock=True)
    authorize(user, "project:update", project, policy_context(db, user))
    return success(ProjectView.model_validate(service.update_project(db, project, data, user)), "Project updated.")


@router.delete("/{pid}", status_code=204)
def delete(pid: int, db=Depends(get_db), user=Depends(get_current_user)):
    project = service.find_project(db, pid, lock=True)
    authorize(user, "project:delete", project, policy_context(db, user))
    service.delete_project(db, project, user)
