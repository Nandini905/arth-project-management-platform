"""Create users, projects, memberships and tasks."""

from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def timestamps():
    return [sa.Column(name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()) for name in ("created_at", "updated_at")]


def upgrade():
    op.create_table("users", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(100), nullable=False), sa.Column("email", sa.String(254), nullable=False), sa.Column("password_hash", sa.Text(), nullable=False), *timestamps())
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table("projects", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(120), nullable=False), sa.Column("description", sa.Text(), nullable=False), sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False), *timestamps())
    op.create_index("ix_projects_owner_id", "projects", ["owner_id"])
    op.create_table("project_members", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False), sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False), sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()), sa.UniqueConstraint("project_id", "user_id", name="uq_project_members_project_user"))
    op.create_index("ix_project_members_project_id", "project_members", ["project_id"])
    op.create_index("ix_project_members_user_id", "project_members", ["user_id"])
    op.create_table("tasks", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False), sa.Column("title", sa.String(180), nullable=False), sa.Column("description", sa.Text(), nullable=False), sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False), sa.Column("assignee_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")), sa.Column("priority", sa.Enum("Low", "Medium", "High", name="task_priority", create_constraint=True), nullable=False), sa.Column("status", sa.Enum("Todo", "In Progress", "Completed", name="task_status", create_constraint=True), nullable=False), sa.Column("due_date", sa.Date()), *timestamps())
    for column in ("project_id", "assignee_id", "priority", "status"):
        op.create_index(f"ix_tasks_{column}", "tasks", [column])


def downgrade():
    op.drop_table("tasks")
    if op.get_bind().dialect.name == "postgresql":
        sa.Enum(name="task_status").drop(op.get_bind(), checkfirst=True)
        sa.Enum(name="task_priority").drop(op.get_bind(), checkfirst=True)
    op.drop_table("project_members")
    op.drop_table("projects")
    op.drop_table("users")
