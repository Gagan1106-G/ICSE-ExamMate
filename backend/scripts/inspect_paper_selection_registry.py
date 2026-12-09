import sys
from pathlib import Path
# Make the backend directory importable.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import inspect, text
from app.database.connection import engine
inspector = inspect(engine)
table = "paper_learning_selections"
print("\n===== ALEMBIC REVISION =====")
with engine.connect() as conn:
    print(conn.execute(
        text("SELECT version_num FROM alembic_version")
    ).scalar())
print("\n===== TABLE EXISTENCE =====")
exists = inspector.has_table(table)
print(f"{table}: {'EXISTS' if exists else 'MISSING'}")
if exists:
    print("\n===== COLUMNS =====")
    for column in inspector.get_columns(table):
        print(
            column["name"],
            "| type:", column["type"],
            "| nullable:", column["nullable"],
            "| default:", column.get("default"),
        )
    print("\n===== PRIMARY KEY =====")
    print(inspector.get_pk_constraint(table))
    print("\n===== UNIQUE CONSTRAINTS =====")
    for item in inspector.get_unique_constraints(table):
        print(item)
    print("\n===== CHECK CONSTRAINTS =====")
    for item in inspector.get_check_constraints(table):
        print(item)
    print("\n===== FOREIGN KEYS =====")
    for item in inspector.get_foreign_keys(table):
        print(
            item["constrained_columns"],
            "->",
            item["referred_table"],
            item["referred_columns"],
            "| ondelete:",
            item.get("options", {}).get("ondelete"),
        )
    print("\n===== INDEXES =====")
    for item in inspector.get_indexes(table):
        print(item)
    print("\n===== ROW COUNT =====")
    with engine.connect() as conn:
        print(conn.execute(
            text("SELECT COUNT(*) FROM paper_learning_selections")
        ).scalar())
print("\nREGISTRY INSPECTION COMPLETE")
