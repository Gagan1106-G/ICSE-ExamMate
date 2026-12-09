import sys
import shutil
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app.models.student
import app.models.document
import app.models.document_processing_run
import app.models.document_visual_asset
import app.models.document_region
import app.models.extracted_question
import app.models.document_question_visual
from PIL import Image
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
from app.models.document_question_visual import DocumentQuestionVisual
ROOT = Path(__file__).resolve().parents[1]
CROP_ID = 1
CANDIDATE = (
    ROOT / "scripts" / "document_7_crop_rebuild_previews"
    / "crop_1_B_bottom25.png"
)
NEW_BBOX = [
    207.5,
    145.69650268554688,
    395.4389953613281,
    257.14599609375,
]
EXPECTED_OLD_BBOX = [
    217.5,
    155.69650268554688,
    385.4389953613281,
    232.14599609375,
]
session = SessionLocal()
backup = None
target = None
temp = None
try:
    print("\nCOMMIT DOCUMENT 7 CROP #1 — OPTION B")
    print("=" * 60)
    document = session.get(Document, 7)
    crop = session.get(DocumentVisualCrop, CROP_ID)
    if document is None or crop is None:
        raise RuntimeError("Document or crop record missing.")
    if (
        document.active_processing_run_id != 7
        or document.active_question_run_id != 10
    ):
        raise RuntimeError("Active document run pointers changed.")
    if (
        crop.document_id != 7
        or crop.processing_run_id != 7
        or crop.source_region_id != 1048
        or crop.source_visual_asset_id != 47
        or crop.page_number != 4
    ):
        raise RuntimeError("Crop source identity mismatch.")
    if crop.crop_bbox_json != EXPECTED_OLD_BBOX:
        raise RuntimeError("Original crop bounding box has changed.")
    if (
        crop.review_status != "approved"
        or crop.reviewed_by_student_id != 4
        or crop.reviewed_at is None
    ):
        raise RuntimeError("Existing approval state changed.")
    association = session.query(DocumentQuestionVisual).filter_by(
        document_id=7,
        processing_run_id=10,
        extracted_question_id=552,
        source_region_id=1048,
        visual_crop_id=1,
    ).one_or_none()
    if association is None or association.review_status != "proposed":
        raise RuntimeError("Expected question association not found.")
    region = session.get(DocumentRegion, 1048)
    asset = session.get(DocumentVisualAsset, 47)
    if (
        region is None
        or asset is None
        or region.visual_asset_id != 47
        or asset.page_number != 4
    ):
        raise RuntimeError("Source page or region validation failed.")
    if not CANDIDATE.is_file():
        raise RuntimeError(f"Candidate image missing: {CANDIDATE}")
    with Image.open(CANDIDATE) as image:
        if image.size != (283, 168):
            raise RuntimeError(
                f"Unexpected candidate dimensions: {image.size}"
            )
    target = Path(crop.file_path)
    if target.name != "page_04_region_1048.png":
        raise RuntimeError("Unexpected original crop path.")
    if not target.is_file():
        raise RuntimeError("Original crop file is missing.")
    backup = target.with_name(
        "page_04_region_1048.pre_option_b.png"
    )
    temp = target.with_name(
        "page_04_region_1048.option_b.tmp.png"
    )
    if backup.exists():
        raise RuntimeError(
            f"Backup already exists; inspect manually: {backup}"
        )
    # Preserve the original file before replacing it.
    shutil.copy2(target, backup)
    shutil.copy2(CANDIDATE, temp)
    os.replace(temp, target)
    try:
        crop.crop_bbox_json = NEW_BBOX
        crop.width = 283
        crop.height = 168
        # New image requires a new review.
        crop.review_status = "proposed"
        crop.reviewed_by_student_id = None
        crop.reviewed_at = None
        crop.review_note = None
        session.commit()
    except Exception:
        session.rollback()
        shutil.copy2(backup, target)
        raise
    print("Crop ID:", crop.id)
    print("Source region:", crop.source_region_id)
    print("Question association: preserved")
    print("New bounding box:", crop.crop_bbox_json)
    print("New dimensions:", crop.width, "x", crop.height)
    print("New review status:", crop.review_status)
    print("Previous approval metadata: cleared")
    print("Original image backup:", backup)
    print("\nCROP 1 OPTION B COMMITTED SUCCESSFULLY.")
except Exception:
    session.rollback()
    if backup and backup.exists() and target:
        shutil.copy2(backup, target)
    raise
finally:
    if temp and temp.exists():
        temp.unlink()
    session.close()
