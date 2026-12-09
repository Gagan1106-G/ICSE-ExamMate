from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base
class ExtractedQuestion(Base):
    __tablename__ = "extracted_questions"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    processing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_processing_runs.id", ondelete="SET NULL", name="fk_eq_run_id"),
        nullable=True,
        index=True,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    question_number: Mapped[str] = mapped_column(String(30), nullable=False)
    parent_question_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    subpart: Mapped[str | None] = mapped_column(String(20), nullable=True)
    question_type: Mapped[str] = mapped_column(String(40), nullable=False)
    marks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
