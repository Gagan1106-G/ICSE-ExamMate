import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
with engine.connect() as conn:
    rows = conn.execute(text("""
        SELECT id, original_filename, content_hash
        FROM documents
        ORDER BY id
    """)).mappings().all()
    print("\nDOCUMENT HASH VERIFICATION")
    print("=" * 65)
    for row in rows:
        print(
            f"ID: {row['id']} | "
            f"Hash: {row['content_hash']}"
        )
    null_count = sum(
        1 for row in rows if row["content_hash"] is None
    )
    print("\nDocuments:", len(rows))
    print("Missing hashes:", null_count)
