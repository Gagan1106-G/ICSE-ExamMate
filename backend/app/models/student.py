
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, Boolean, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint(
            "role IN ('student', 'reviewer', 'admin')",
            name="ck_students_role",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    full_name: Mapped[str] = mapped_column(
        String(120),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    class_name: Mapped[str] = mapped_column(
        String(20),
        default="Class 10"
    )

    board: Mapped[str] = mapped_column(
        String(20),
        default="ICSE"
    )

    role: Mapped[str] = mapped_column(
        String(20),
        default="student",
        server_default="student",
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
