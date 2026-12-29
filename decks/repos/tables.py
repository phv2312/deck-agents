from datetime import datetime
from typing import Any

from sqlalchemy import JSON, ForeignKey, Index, Text
from sqlalchemy.orm import Mapped, mapped_column

from decks.db.base import Base
from decks.db.column_types import Document


class ProjectRow(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    owner_id: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]


Index(
    "ix_projects_owner_id_updated_at",
    ProjectRow.owner_id,
    ProjectRow.updated_at.desc(),
    ProjectRow.id.desc(),
)


class ProjectDocumentRow(Base):
    """One document of a project: at most one row for each project."""

    __abstract__ = True

    project_id: Mapped[str] = mapped_column(
        Text, ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    data: Mapped[Any] = mapped_column(Document)


class PlanRow(ProjectDocumentRow):
    __tablename__ = "plans"


class DeckRow(ProjectDocumentRow):
    __tablename__ = "decks"


class MemoryRow(ProjectDocumentRow):
    __tablename__ = "memories"


class UsageRow(ProjectDocumentRow):
    __tablename__ = "usages"


class ConversationRow(Base):
    """The record of the conversation of a project."""

    __tablename__ = "conversations"

    project_id: Mapped[str] = mapped_column(
        Text, ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    revision: Mapped[str] = mapped_column(Text)
    # `json`, not `jsonb`: a tool output can hold a NUL character, and it must stay as it is.
    record: Mapped[Any] = mapped_column(JSON)


class ConversationEntryRow(Base):
    __tablename__ = "conversation_entries"

    project_id: Mapped[str] = mapped_column(
        Text, ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    id: Mapped[str] = mapped_column(Text, primary_key=True)
    parent_id: Mapped[str | None] = mapped_column(Text)
    entry: Mapped[Any] = mapped_column(JSON)
