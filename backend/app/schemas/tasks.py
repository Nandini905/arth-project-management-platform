from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models import Priority, Status

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)]
Description = Annotated[str, StringConstraints(max_length=10000, strip_whitespace=True)]


class TaskInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    description: Description = ""
    assignee_id: int | None = Field(default=None, gt=0)
    priority: Priority = Priority.MEDIUM
    status: Status = Status.TODO
    due_date: date | None = None


class TaskPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title | None = None
    description: Description | None = None
    assignee_id: int | None = Field(default=None, gt=0)
    priority: Priority | None = None
    status: Status | None = None
    due_date: date | None = None


class TaskView(TaskInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    created_by: int
    created_at: datetime
    updated_at: datetime
