import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sqlalchemy import inspect
from app.database.connection import SessionLocal
from app.models.document_region import DocumentRegion
from app.models.document_visual_asset import DocumentVisualAsset
db = SessionLocal()
try:
    print("VECTOR TABLE REGION DETAILS")
    print("=" * 70)
    for region_id in [764, 765, 766, 767]:
        row = db.get(DocumentRegion, region_id)
        if row is None:
            print(f"\nRegion {region_id}: NOT FOUND")
            continue
        print(f"\nREGION ID: {region_id}")
        for column in inspect(DocumentRegion).columns:
            name = column.key
            print(f"{name}: {getattr(row, name, None)}")
    print("\nDOCUMENT 5 VISUAL ASSETS")
    print("=" * 70)
    assets = (
        db.query(DocumentVisualAsset)
        .filter(DocumentVisualAsset.document_id == 5)
        .all()
    )
    for asset in assets:
        print("\nASSET")
        for column in inspect(DocumentVisualAsset).columns:
            name = column.key
            print(f"{name}: {getattr(asset, name, None)}")
finally:
    db.close()
