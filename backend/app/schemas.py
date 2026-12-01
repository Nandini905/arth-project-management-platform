from datetime import date
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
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
