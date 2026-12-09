import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import inspect, text
from app.database.connection import engine
inspector = inspect(engine)
print("\n===== ALEMBIC REVISION =====")
with engine.connect() as conn:
    print(conn.execute(text("SELECT version_num FROM alembic_version")).scalar())
source_columns = [
    "source_document_id",
    "source_processing_run_id",
    "source_extracted_question_id",
    "source_mapping_id",
    "source_syllabus_version_id",
    "source_question_number",
    "source_page_number",
    "solution_status",
    "review_status",
    "selected_by_student_id",
]
for table in ["learning_examples", "practice_questions"]:
    print(f"\n===== {table} =====")
    columns = {c["name"]: c for c in inspector.get_columns(table)}
    for name in source_columns:
        column = columns.get(name)
        if column:
            print(
                f"{name}: type={column['type']}, "
                f"nullable={column['nullable']}, "
                f"default={column.get('default')}, "
                f"server_default={column.get('server_default')}"
            )
        else:
            print(f"MISSING: {name}")
    print("\nFOREIGN KEYS:")
    for fk in inspector.get_foreign_keys(table):
        if fk["constrained_columns"] and fk["constrained_columns"][0] in source_columns:
            print(
                f"{fk['constrained_columns']} -> "
                f"{fk['referred_table']}.{fk['referred_columns']}"
            )
    print("\nSOURCE INDEXES:")
    for index in inspector.get_indexes(table):
        if any(col in source_columns for col in index["column_names"]):
            print(index["name"], index["column_names"])
    with engine.connect() as conn:
        print("Row count:", conn.execute(
            text(f"SELECT COUNT(*) FROM {table}")
        ).scalar())
print("\nSCHEMA VERIFICATION COMPLETE")
