import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import inspect, text
from app.database.connection import engine
inspector = inspect(engine)
print("\n===== ALEMBIC REVISION =====")
with engine.connect() as conn:
    rows = conn.execute(
        text("SELECT version_num FROM alembic_version")
    ).all()
    print(rows)
for table in ["learning_examples", "practice_questions"]:
    print(f"\n===== {table} =====")
    if not inspector.has_table(table):
        print("TABLE MISSING")
        continue
    print("COLUMNS:")
    for column in inspector.get_columns(table):
        print(
            column["name"],
            "type=", column["type"],
            "nullable=", column["nullable"],
            "default=", column.get("default")
        )
    print("FOREIGN KEYS:")
    for fk in inspector.get_foreign_keys(table):
        print(fk)
    print("INDEXES:")
    for index in inspector.get_indexes(table):
        print(index)
with engine.connect() as conn:
    for table in ["learning_examples", "practice_questions"]:
        count = conn.execute(
            text(f"SELECT COUNT(*) FROM {table}")
        ).scalar_one()
        print(f"\n{table} rows: {count}")
