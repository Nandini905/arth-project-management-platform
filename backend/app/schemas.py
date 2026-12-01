from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)
]
Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=10000)]
Status = Literal["Todo", "In Progress", "Completed"]
Priority = Literal["Low", "Medium", "High"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class Register(Login):
    name: Name
    password: str = Field(min_length=10, max_length=256)


class Project(Input):
    name: Name
    description: Description = ""


class Member(Input):
    email: EmailStr


class Task(Input):
    title: Title
    description: Description = ""
    assignee_id: int | None = Field(default=None, gt=0)
    priority: Priority = "Medium"
    status: Status = "Todo"
    due_date: date | None = None


class TaskPatch(Input):
    title: Title | None = None
    description: Description | None = None
    assignee_id: int | None = Field(default=None, gt=0)
    priority: Priority | None = None
    status: Status | None = None
    due_date: date | None = None




class UserView(BaseModel):
    id: int
    name: str
    email: EmailStr


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"]


class ProjectView(Project):
    id: int
    owner_id: int
    created_at: datetime
    updated_at: datetime


class ProjectCard(ProjectView):
    owner: str
    task_count: int
    member_count: int


class ProjectDetail(ProjectView):
    can_manage: bool


class TaskView(Task):
    id: int
    project_id: int
    creator_id: int
    created_at: datetime
    updated_at: datetime


class TaskCard(TaskView):
    assignee: str | None


class TaskDetail(TaskView):
    creator: str
    can_edit: bool
    can_delete: bool


class TaskPage(BaseModel):
    items: list[TaskCard]
    page: int
    limit: int
    total: int
    pages: int


class Membership(BaseModel):
    project_id: int
    user_id: int


class Dashboard(BaseModel):
    total_projects: int
    active_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
