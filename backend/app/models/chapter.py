
from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Chapter(Base):
    __tablename__ = "chapters"

    __table_args__ = (
        UniqueConstraint(
            "syllabus_version_id",
            "chapter_number",
            name="uq_chapter_syllabus_number"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    syllabus_version_id: Mapped[int] = mapped_column(
        ForeignKey(
            "syllabus_versions.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    chapter_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )
