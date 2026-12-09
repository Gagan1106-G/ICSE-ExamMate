"""add solution preparation and reviewer workflow"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
revision: str = "b33d1608529d"
down_revision: Union[str, Sequence[str], None] = "abb3d358555c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
def _columns(table):
    return {
        item["name"]
        for item in sa.inspect(op.get_bind()).get_columns(table)
    }
def _add_column_if_missing(table, column):
    if column.name not in _columns(table):
        op.add_column(table, column)
        print(f"Added {table}.{column.name}")
def _add_check_if_missing(table, name, condition):
    existing = {
        item["name"]
        for item in sa.inspect(op.get_bind()).get_check_constraints(table)
    }
    if name not in existing:
        op.create_check_constraint(name, table, condition)
        print(f"Added constraint {name}")
def _add_solution_audit_columns(table):
    # Store FK definitions as plain strings, not reusable ForeignKey
    # objects. A fresh ForeignKey is created for every table/column.
    specifications = [
        ("solution_prepared_by_student_id", "students.id",
         "fk_solution_prepared_by"),
        ("solution_prepared_at", None, None),
        ("reviewed_by_student_id", "students.id",
         "fk_solution_reviewed_by"),
        ("reviewed_at", None, None),
        ("review_note", None, None),
    ]
    for name, target, constraint_name in specifications:
        if name in _columns(table):
            continue
        if name.endswith("_at"):
            column_type = sa.DateTime(timezone=True)
        elif name == "review_note":
            column_type = sa.Text()
        else:
            column_type = sa.Integer()
        args = [name, column_type]
        if target is not None:
            # A new ForeignKey object is created on each iteration.
            args.append(
                sa.ForeignKey(
                    target,
                    ondelete="SET NULL",
                    name=constraint_name,
                )
            )
        op.add_column(
            table,
            sa.Column(*args, nullable=True),
        )
        print(f"Added {table}.{name}")
def upgrade() -> None:
    _add_column_if_missing(
        "students",
        sa.Column(
            "role",
            sa.String(20),
            nullable=False,
            server_default=sa.text("'student'"),
        ),
    )
    _add_check_if_missing(
        "students",
        "ck_students_role",
        "role IN ('student', 'reviewer', 'admin')",
    )
    for table in ("learning_examples", "practice_questions"):
        _add_solution_audit_columns(table)
    _add_column_if_missing(
        "practice_questions",
        sa.Column(
            "grading_mode",
            sa.String(24),
            nullable=False,
            server_default=sa.text("'manual_review'"),
        ),
    )
    _add_check_if_missing(
        "practice_questions",
        "ck_practice_grading_mode",
        "grading_mode IN ('manual_review', 'exact')",
    )
def downgrade() -> None:
    op.drop_constraint(
        "ck_practice_grading_mode",
        "practice_questions",
        type_="check",
    )
    op.drop_constraint(
        "ck_students_role",
        "students",
        type_="check",
    )
    audit_columns = [
        "solution_prepared_by_student_id",
        "solution_prepared_at",
        "reviewed_by_student_id",
        "reviewed_at",
        "review_note",
    ]
    for table in ("learning_examples", "practice_questions"):
        for column in reversed(audit_columns):
            if column in _columns(table):
                op.drop_column(table, column)
    if "grading_mode" in _columns("practice_questions"):
        op.drop_column("practice_questions", "grading_mode")
    if "role" in _columns("students"):
        op.drop_column("students", "role")
