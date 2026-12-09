import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select, or_
from app.database.connection import SessionLocal
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
db = SessionLocal()
try:
    print("\n===== NON-TEXT VISUAL REGIONS =====")
    print("=" * 90)
    regions = db.scalars(
        select(DocumentRegion)
        .where(
            DocumentRegion.document_id == 7,
            DocumentRegion.processing_run_id == 7,
            DocumentRegion.region_type.in_([
                "embedded_image",
                "vector_drawing_region",
            ]),
        )
        .order_by(DocumentRegion.page_number, DocumentRegion.id)
    ).all()
    for region in regions:
        asset = db.get(
            DocumentVisualAsset,
            region.visual_asset_id,
        )
        print({
            "region_id": region.id,
            "page": region.page_number,
            "region_type": region.region_type,
            "source_type": region.source_type,
            "asset_id": region.visual_asset_id,
            "bbox": (
                region.x0,
                region.y0,
                region.x1,
                region.y1,
            ),
            "asset_type": asset.asset_type if asset else None,
            "asset_path": asset.file_path if asset else None,
            "asset_dimensions": (
                (asset.width, asset.height) if asset else None
            ),
        })
    print("\n===== TABLE AND GRAPH TEXT REGIONS =====")
    print("=" * 90)
    terms = [
        "class interval",
        "frequency",
        "weight (in kg)",
        "number of girl child",
        "number of families",
        "number of students",
        "frequency distribution",
        "histogram",
        "ogive",
    ]
    conditions = [
        DocumentRegion.extracted_text.ilike(f"%{term}%")
        for term in terms
    ]
    table_regions = db.scalars(
        select(DocumentRegion)
        .where(
            DocumentRegion.document_id == 7,
            DocumentRegion.processing_run_id == 7,
            DocumentRegion.region_type == "text_block",
            or_(*conditions),
        )
        .order_by(DocumentRegion.page_number, DocumentRegion.id)
    ).all()
    for region in table_regions:
        print({
            "region_id": region.id,
            "page": region.page_number,
            "asset_id": region.visual_asset_id,
            "bbox": (
                region.x0,
                region.y0,
                region.x1,
                region.y1,
            ),
            "text": region.extracted_text,
        })
finally:
    db.close()
print("\nVISUAL AND TABLE CANDIDATE INSPECTION COMPLETE")
print("Database unchanged.")
