import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app.models.document
import app.models.document_processing_run
import app.models.document_visual_asset
import app.models.document_region
from app.database.connection import SessionLocal
from app.models.document_visual_crop import DocumentVisualCrop
db = SessionLocal()
try:
    for crop_id in (1, 9):
        crop = db.get(DocumentVisualCrop, crop_id)
        print(f"\nCROP {crop_id}")
        if crop is None:
            print("NOT FOUND")
            continue
        for field in (
            "id", "document_id", "processing_run_id",
            "source_region_id", "source_visual_asset_id",
            "page_number", "crop_bbox_json", "file_path",
            "mime_type", "width", "height", "review_status",
            "reviewed_by_student_id", "reviewed_at", "review_note",
        ):
            print(f"{field}: {getattr(crop, field)}")
finally:
    db.close()
