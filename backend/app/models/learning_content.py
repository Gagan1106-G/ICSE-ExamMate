
from sqlalchemy import String, Integer, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class LearningContent(Base):
    __tablename__ = "learning_contents"

    __table_args__ = (
        UniqueConstraint(
            "topic_id",
            "subtopic_id",
            "content_type",
            name="uq_learning_content_topic_subtopic_type"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    subtopic_id: Mapped[int | None] = mapped_column(
        ForeignKey("subtopics.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    title: Mapped[str] = mapped_column(String(250), nullable=False)

    content_type: Mapped[str] = mapped_column(
        String(30),
        default="explanation",
        nullable=False
    )

    content: Mapped[str] = mapped_column(Text, nullable=False)

    display_order: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )
