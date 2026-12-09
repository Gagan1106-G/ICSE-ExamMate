import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.database.connection import SessionLocal
from app.models.document_region import DocumentRegion
db = SessionLocal()
region = db.query(DocumentRegion).filter(
    DocumentRegion.id == 691
).first()
if region:
    print("REGION 691")
    print("Document:", region.document_id)
    print("Page:", region.page_number)
    print("Type:", region.region_type)
    print("Bounding box:", region.bbox)
    print("Source:", region.source_type)
else:
    print("Region not found")
db.close()
