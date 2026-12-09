import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import inspect, text
from app.database.connection import engine
inspector = inspect(engine)
print("\n===== ALEMBIC REVISION =====")
with engine.connect() as conn:
    print(conn.execute(text(
        "SELECT version_num FROM alembic_version"
    )).scalar())
checks = {
    "students": ["role"],
    "learning_examples": [
        "solution_prepared_by_student_id",
        "solution_prepared_at",
        "reviewed_by_student_id",
        "reviewed_at",
        "review_note",
    ],
    "practice_questions": [
        "solution_prepared_by_student_id",
        "solution_prepared_at",
        "reviewed_by_student_id",
        "reviewed_at",
        "review_note",
        "grading_mode",
    ],
}
for table, expected in checks.items():
    actual = {
        column["name"]: column
        for column in inspector.get_columns(table)
    }
    print(f"\n===== {table} =====")
    for name in expected:
        column = actual.get(name)
        if column is None:
            print(f"MISSING: {name}")
        else:
            print(
                f"{name}: {column['type']} "
                f"| nullable={column['nullable']} "
                f"| default={column.get('default')}"
            )
with engine.connect() as conn:
    print("\n===== ACCOUNT ROLES =====")
    rows = conn.execute(text("""
        SELECT role, COUNT(*) AS account_count
        FROM students
        GROUP BY role
        ORDER BY role
    """)).all()
    for row in rows:
        print(row)
    print("\n===== TEST QUESTION 337 =====")
    row = conn.execute(text("""
        SELECT id, topic_id, solution_status, review_status,
               grading_mode, solution_prepared_by_student_id,
               reviewed_by_student_id
        FROM practice_questions
        WHERE id = 337
    """)).first()
    print(row)
print("\nREVIEW WORKFLOW SCHEMA CHECK COMPLETE")
