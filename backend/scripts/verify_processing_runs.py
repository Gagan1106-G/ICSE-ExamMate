import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
TABLES = [
    "documents",
    "document_processing_runs",
    "document_pages",
    "document_visual_assets",
    "document_regions",
    "extracted_questions",
]
with engine.connect() as conn:
    print("\nPROCESSING RUN MIGRATION VERIFICATION")
    print("=" * 65)
    for table in TABLES:
        count = conn.execute(
            text(f'SELECT COUNT(*) FROM "{table}"')
        ).scalar_one()
        print(f"{table:32} {count}")
    print("\nOUTPUT RECORDS WITHOUT PROCESSING RUN")
    print("-" * 65)
    for table in [
        "document_pages",
        "document_visual_assets",
        "document_regions",
        "extracted_questions",
    ]:
        count = conn.execute(
            text(
                f'SELECT COUNT(*) FROM "{table}" '
                'WHERE processing_run_id IS NULL'
            )
        ).scalar_one()
        print(f"{table:32} {count}")
    print("\nPROCESSED DOCUMENTS WITHOUT ACTIVE RUN")
    print("-" * 65)
    missing = conn.execute(text("""
        SELECT COUNT(*)
        FROM documents
        WHERE status = 'processed'
          AND active_processing_run_id IS NULL
    """)).scalar_one()
    print(f"Count: {missing}")
    print("\nPER-DOCUMENT PROCESSING RUNS")
    print("-" * 65)
    rows = conn.execute(text("""
        SELECT
            d.id,
            d.original_filename,
            d.status AS document_status,
            d.active_processing_run_id,
            r.id AS run_id,
            r.pipeline_version,
            r.trigger,
            r.status AS run_status
        FROM documents d
        LEFT JOIN document_processing_runs r
            ON r.document_id = d.id
        ORDER BY d.id, r.id
    """)).mappings().all()
    for row in rows:
        print(dict(row))
    print("\nVERIFICATION COMPLETE")
