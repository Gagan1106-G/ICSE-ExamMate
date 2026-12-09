import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import inspect
from app.database.connection import engine
inspector = inspect(engine)
for table in ["document_processing_runs", "documents"]:
    print(f"\n===== {table} =====")
    for column in inspector.get_columns(table):
        print(
            f"{column['name']}: "
            f"{column['type']}, "
            f"nullable={column['nullable']}, "
            f"default={column.get('default')}"
        )
    print("Foreign keys:")
    for fk in inspector.get_foreign_keys(table):
        print(fk)
