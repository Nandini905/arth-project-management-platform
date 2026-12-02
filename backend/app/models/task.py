from datetime import date
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SQLEnum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.project import Project


class Priority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class Status(str, Enum):
    TODO = "Todo"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


def enum_type(enum, name):
    return SQLEnum(enum, name=name, values_callable=lambda cls: [item.value for item in cls], create_constraint=True, validate_strings=True)


class Task(TimestampMixin, Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(180))
    description: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    priority: Mapped[Priority] = mapped_column(enum_type(Priority, "task_priority"), default=Priority.MEDIUM, index=True)
    status: Mapped[Status] = mapped_column(enum_type(Status, "task_status"), default=Status.TODO, index=True)
    due_date: Mapped[date | None]
    project: Mapped["Project"] = relationship(back_populates="tasks")
