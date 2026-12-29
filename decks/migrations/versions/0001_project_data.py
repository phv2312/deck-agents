import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None

DOCUMENT_TABLES = ("plans", "decks", "memories", "usages")


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("owner_id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_projects"),
    )
    op.create_index(
        "ix_projects_owner_id_updated_at",
        "projects",
        ["owner_id", sa.literal_column("updated_at DESC"), sa.literal_column("id DESC")],
    )
    for table in DOCUMENT_TABLES:
        op.create_table(
            table,
            sa.Column("project_id", sa.Text(), nullable=False),
            sa.Column("data", postgresql.JSONB(), nullable=False),
            sa.ForeignKeyConstraint(
                ["project_id"],
                ["projects.id"],
                name=f"fk_{table}_project_id_projects",
                ondelete="CASCADE",
            ),
            sa.PrimaryKeyConstraint("project_id", name=f"pk_{table}"),
        )
    op.create_table(
        "conversations",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("revision", sa.Text(), nullable=False),
        sa.Column("record", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_conversations_project_id_projects",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("project_id", name="pk_conversations"),
    )
    op.create_table(
        "conversation_entries",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("parent_id", sa.Text(), nullable=True),
        sa.Column("entry", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_conversation_entries_project_id_projects",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("project_id", "id", name="pk_conversation_entries"),
    )


def downgrade() -> None:
    for table in ("conversation_entries", "conversations", *DOCUMENT_TABLES, "projects"):
        op.drop_table(table)
