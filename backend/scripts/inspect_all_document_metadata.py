import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.database.connection import SessionLocal
from app.models.document import Document
db = SessionLocal()
try:
    for doc in db.query(Document).order_by(Document.id).all():
        print("\n" + "=" * 65)
        print("DOCUMENT ID:", doc.id)
        print("Original filename:", doc.original_filename)
        print("Stored filename:", doc.stored_filename)
        print("Storage path:", doc.storage_path)
        print("File size:", doc.file_size)
        print("Page count:", doc.page_count)
        print("Created:", doc.created_at)
finally:
    db.close()
print("\nDOCUMENT METADATA AUDIT COMPLETE")
