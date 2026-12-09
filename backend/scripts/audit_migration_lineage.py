import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import inspect, text
from app.database.connection import SessionLocal
db = SessionLocal()
try:
    connection = db.connection()
    url = connection.engine.url
    inspector = inspect(connection)
    tables = set(inspector.get_table_names())
    print("\nDATABASE IDENTITY")
    print("Database:", url.database)
    print("Host:", url.host)
    print("Driver:", url.drivername)
    print("\nALEMBIC VERSION TABLE")
    if "alembic_version" in tables:
        versions = connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalars().all()
        print(versions)
    else:
        print("MISSING")
    print("\nREQUIRED TABLES")
    for name in (
        "documents",
        "document_pages",
        "document_processing_runs",
        "document_regions",
        "document_visual_assets",
        "extracted_questions",
    ):
        print(f"{name}: {'EXISTS' if name in tables else 'MISSING'}")
    if "document_processing_runs" in tables:
        print("\nPROCESSING RUN TABLE COLUMNS")
        for column in inspector.get_columns("document_processing_runs"):
            print(f"{column['name']}: {column['type']}")
finally:
    db.close()
print("\nREAD-ONLY AUDIT COMPLETE")
