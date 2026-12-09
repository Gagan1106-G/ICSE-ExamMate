import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import inspect, text
from app.database.connection import engine
inspector = inspect(engine)
tables = [
    "document_visual_crops",
    "document_question_visuals",
    "document_extracted_tables",
    "document_table_cells",
]
with engine.connect() as conn:
    print("\n===== NEW TABLE STRUCTURES =====")
    for table in tables:
        print(f"\n--- {table} ---")
        for column in inspector.get_columns(table):
            print(
                f"{column['name']}: "
                f"{column['type']} "
                f"nullable={column['nullable']}"
            )
        print("FOREIGN KEYS:")
        for fk in inspector.get_foreign_keys(table):
            print(
                f"{fk['constrained_columns']} -> "
                f"{fk['referred_table']}.{fk['referred_columns']}"
            )
    print("\n===== DOCUMENT 7 ACTIVE RUNS =====")
    result = conn.execute(text("""
        SELECT
            id,
            active_processing_run_id,
            active_question_run_id
        FROM documents
        WHERE id = 7
    """))
    for row in result:
        print(dict(row._mapping))
    print("\n===== QUESTION RUN 10 =====")
    result = conn.execute(text("""
        SELECT
            id,
            pipeline_version,
            status,
            config_json
        FROM document_processing_runs
        WHERE id = 10
    """))
    for row in result:
        print(dict(row._mapping))
    print("\n===== V7 QUESTION COUNT =====")
    result = conn.execute(text("""
        SELECT COUNT(*)
        FROM extracted_questions
        WHERE processing_run_id = 10
    """))
    print("Run 10 questions:", result.scalar())
print("\nREAD-ONLY VERIFICATION COMPLETE")
