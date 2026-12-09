import sys
from pathlib import Path
# Add backend root to Python import path.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))
from sqlalchemy import text
from app.database.connection import engine
queries = [
    (
        "DOCUMENT 7 ORIGINAL PDF",
        """
        SELECT id, storage_path, page_count
        FROM documents
        WHERE id = 7
        """
    ),
    (
        "SOURCE VISUAL ASSETS",
        """
        SELECT id, page_number, file_path, mime_type, width, height
        FROM document_visual_assets
        WHERE id IN (47, 55)
        ORDER BY id
        """
    ),
    (
        "SOURCE REGION GEOMETRY",
        """
        SELECT id, page_number, page_width, page_height,
               x0, y0, x1, y1
        FROM document_regions
        WHERE id IN (1048, 1231)
        ORDER BY id
        """
    ),
]
print("\nCROP SOURCE GEOMETRY INSPECTION")
print("=" * 65)
with engine.connect() as conn:
    for title, query in queries:
        print(f"\n===== {title} =====")
        results = conn.execute(text(query)).mappings().all()
        for row in results:
            print(dict(row))
print("\nREAD-ONLY INSPECTION COMPLETE.")
