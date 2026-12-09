import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.database.connection import SessionLocal
from app.models.document_region import DocumentRegion
db = SessionLocal()
regions = (
    db.query(DocumentRegion)
    .filter(
        DocumentRegion.document_id == 5,
        DocumentRegion.page_number == 9
    )
    .order_by(DocumentRegion.y0, DocumentRegion.x0)
    .all()
)
print("REGIONS ON PDF PAGE 9")
print("=" * 90)
for r in regions:
    print(
        f"ID={r.id} | Type={r.region_type} | "
        f"Box=({r.x0:.1f}, {r.y0:.1f}, {r.x1:.1f}, {r.y1:.1f}) | "
        f"Text={str(r.extracted_text or '')[:180]!r}"
    )
db.close()
