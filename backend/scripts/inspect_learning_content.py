import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import inspect, text
from app.database.connection import engine
inspector = inspect(engine)
keywords = (
    "learning",
    "example",
    "practice",
    "subtopic",
)
with engine.connect() as connection:
    for table in sorted(inspector.get_table_names()):
        if not any(word in table.lower() for word in keywords):
            continue
        count = connection.execute(
            text(f'SELECT COUNT(*) FROM "{table}"')
        ).scalar_one()
        print(f"\nTABLE: {table}")
        print(f"RECORD COUNT: {count}")
        print("COLUMNS:")
        for column in inspector.get_columns(table):
            print(
                f"  {column['name']}: {column['type']}"
            )
        print("FOREIGN KEYS:")
        for fk in inspector.get_foreign_keys(table):
            print(
                f"  {fk['constrained_columns']} -> "
                f"{fk['referred_table']}.{fk['referred_columns']}"
            )
print("\nREAD-ONLY AUDIT COMPLETE.")
