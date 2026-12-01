"""Initial workspace schema."""

from alembic import op
from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    func,
)

metadata = MetaData()


def identity():
    return Column("id", Integer, primary_key=True)


def timestamps():
    return [
        Column(name, DateTime(timezone=True), nullable=False, server_default=func.now())
        for name in ("created_at", "updated_at")
    ]


users = Table(
    "users",
    metadata,
    identity(),
    Column("name", String(100), nullable=False),
    Column("email", String(254), nullable=False, unique=True),
    Column("password_hash", Text, nullable=False),
    *timestamps(),
)
projects = Table(
    "projects",
    metadata,
    identity(),
    Column("name", String(120), nullable=False),
    Column("description", Text, nullable=False),
    Column("owner_id", ForeignKey("users.id"), nullable=False),
    *timestamps(),
)
members = Table(
    "project_members",
    metadata,
    Column(
        "project_id", ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    ),
    Column("user_id", ForeignKey("users.id"), primary_key=True),
    Column(
        "joined_at", DateTime(timezone=True), nullable=False, server_default=func.now()
    ),
)
tasks = Table(
    "tasks",
    metadata,
    identity(),
    Column("project_id", ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
    Column("creator_id", ForeignKey("users.id"), nullable=False),
    Column("assignee_id", ForeignKey("users.id")),
    Column("title", String(180), nullable=False),
    Column("description", Text, nullable=False),
    Column("priority", String(10), nullable=False),
    Column("status", String(15), nullable=False),
    Column("due_date", Date),
    *timestamps(),
    CheckConstraint("priority IN ('Low','Medium','High')"),
    CheckConstraint("status IN ('Todo','In Progress','Completed')"),
    CheckConstraint(
        "status <> 'Completed' OR (assignee_id IS NOT NULL AND length(trim(description)) > 0 AND length(trim(title)) > 0)"
    ),
)
sessions = Table(
    "login_sessions",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("user_id", ForeignKey("users.id"), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
)
Index("ix_members_user_project", members.c.user_id, members.c.project_id)
Index(
    "ix_tasks_project_status_priority",
    tasks.c.project_id,
    tasks.c.status,
    tasks.c.priority,
)
Index("ix_tasks_assignee", tasks.c.assignee_id)
Index("ix_sessions_expiry", sessions.c.expires_at)


revision = "0001"
down_revision = None


def upgrade():
    metadata.create_all(op.get_bind(), checkfirst=False)


def downgrade():
    metadata.drop_all(op.get_bind(), checkfirst=False)
