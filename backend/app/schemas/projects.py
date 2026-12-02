from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator
from typing import Annotated


class ProjectInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    description: str = Field(default="", max_length=10000)


class ProjectView(ProjectInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    owner_id: int
    created_at: datetime
    updated_at: datetime


class MemberInput(BaseModel):
    email: EmailStr | None = None
    user_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def one_identifier(self):
        if (self.email is None) == (self.user_id is None):
            raise ValueError("Provide either email or user ID.")
        return self
