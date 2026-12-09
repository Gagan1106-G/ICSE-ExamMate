import sys
import math
import shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app.models.student
import app.models.document
import app.models.document_processing_run
import app.models.document_visual_asset
import app.models.document_region
import app.models.extracted_question
import app.models.document_visual_crop
from PIL import Image, ImageChops
from app.database.connection import SessionLocal
from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
ROOT = Path(__file__).resolve().parents[1]
PREVIEW_DIR = ROOT / "scripts" / "document_7_batch1_crop_previews"
SELECTIONS = {
    4: ("crop_4_B_top2.png", (10, 2, 10, 10)),
    5: ("crop_5_A_left5_top5.png", (5, 5, 10, 10)),
}
def resolve_path(value):
    path = Path(value)
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()
def make_crop(page, region, margins):
    left, top, right, bottom = margins
    x0 = max(0, region.x0 - left)
    y0 = max(0, region.y0 - top)
    x1 = min(region.page_width, region.x1 + right)
    y1 = min(region.page_height, region.y1 + bottom)
    sx = page.width / region.page_width
    sy = page.height / region.page_height
    pixel_box = (
        max(0, math.floor(x0 * sx)),
        max(0, math.floor(y0 * sy)),
        min(page.width, math.ceil(x1 * sx)),
        min(page.height, math.ceil(y1 * sy)),
    )
    return page.crop(pixel_box), [x0, y0, x1, y1]
def same_image(first, second):
    return (
        first.size == second.size
        and ImageChops.difference(first, second).getbbox() is None
    )
def main():
    db = SessionLocal()
    prepared = []
    replaced = []
    try:
        print("\nDOCUMENT 7 — BATCH 1 CROP COMMIT")
        print("=" * 60)
        print("Selected: Crop #4 Option B; Crop #5 Option A")
        print("Bounding-box storage: crop_bbox_json")
        # Validate both records completely before changing anything.
        for crop_id, (preview_name, margins) in SELECTIONS.items():
            crop = db.get(DocumentVisualCrop, crop_id)
            if crop is None or crop.document_id != 7:
                raise RuntimeError(
                    f"Crop {crop_id} is missing or belongs to another document."
                )
            region = db.get(
                DocumentRegion, crop.source_region_id
            )
            asset = db.get(
                DocumentVisualAsset, crop.source_visual_asset_id
            )
            if region is None or asset is None:
                raise RuntimeError(
                    f"Missing source region or asset for crop {crop_id}."
                )
            if (
                region.document_id != 7
                or asset.document_id != 7
                or region.page_number != crop.page_number
                or asset.page_number != crop.page_number
                or region.visual_asset_id != asset.id
            ):
                raise RuntimeError(
                    f"Source linkage validation failed for crop {crop_id}."
                )
            if not isinstance(crop.crop_bbox_json, list) or len(crop.crop_bbox_json) != 4:
                raise RuntimeError(
                    f"Invalid crop_bbox_json for crop {crop_id}: "
                    f"{crop.crop_bbox_json}"
                )
            page_path = resolve_path(asset.file_path)
            crop_path = resolve_path(crop.file_path)
            preview_path = PREVIEW_DIR / preview_name
            if not page_path.is_file():
                raise FileNotFoundError(page_path)
            if not crop_path.is_file():
                raise FileNotFoundError(crop_path)
            if not preview_path.is_file():
                raise FileNotFoundError(preview_path)
            with Image.open(page_path) as im:
                page = im.convert("RGB")
            # Verify the existing crop against the original 10-point crop.
            original, _ = make_crop(
                page, region, (10, 10, 10, 10)
            )
            with Image.open(crop_path) as im:
                existing = im.convert("RGB")
            if not same_image(original, existing):
                raise RuntimeError(
                    f"Existing crop {crop_id} does not match its "
                    "original source reconstruction. Aborting."
                )
            # Reconstruct the exact selected preview.
            candidate, new_bbox = make_crop(
                page, region, margins
            )
            with Image.open(preview_path) as im:
                preview = im.convert("RGB")
            if not same_image(candidate, preview):
                raise RuntimeError(
                    f"Selected preview does not match crop {crop_id}. "
                    "Regenerate previews before committing."
                )
            backup_path = crop_path.with_name(
                crop_path.stem
                + ".pre_batch1_commit"
                + crop_path.suffix
            )
            temp_path = crop_path.with_name(
                crop_path.stem
                + ".batch1_tmp"
                + crop_path.suffix
            )
            if backup_path.exists():
                raise FileExistsError(
                    f"Backup already exists: {backup_path}"
                )
            if temp_path.exists():
                raise FileExistsError(
                    f"Temporary file already exists: {temp_path}"
                )
            prepared.append({
                "id": crop_id,
                "crop": crop,
                "candidate": candidate.copy(),
                "bbox": new_bbox,
                "crop_path": crop_path,
                "backup_path": backup_path,
                "temp_path": temp_path,
                "margins": margins,
            })
            print(
                f"Validated crop #{crop_id}: "
                f"{candidate.width}x{candidate.height}, "
                f"margins={margins}, "
                f"old_bbox={crop.crop_bbox_json}"
            )
        print("\nAll source, image and preview checks passed.")
        # Create backups and temporary replacement images.
        for item in prepared:
            shutil.copy2(
                item["crop_path"], item["backup_path"]
            )
            item["candidate"].save(
                item["temp_path"], format="PNG"
            )
        # Replace images and update the database in one transaction.
        try:
            for item in prepared:
                item["temp_path"].replace(item["crop_path"])
                replaced.append(item)
                crop = item["crop"]
                # Actual model field: JSON [x0, y0, x1, y1].
                crop.crop_bbox_json = item["bbox"]
                crop.width = item["candidate"].width
                crop.height = item["candidate"].height
                crop.review_status = "proposed"
                crop.reviewed_by_student_id = None
                crop.reviewed_at = None
                crop.review_note = None
            db.commit()
        except Exception:
            db.rollback()
            # Restore original images if the database transaction fails.
            for item in reversed(replaced):
                shutil.copy2(
                    item["backup_path"], item["crop_path"]
                )
            raise
        print("\nCOMMIT SUCCESSFUL")
        print("=" * 60)
        for item in prepared:
            crop = item["crop"]
            print(f"\nCrop #{crop.id}")
            print("  New bbox:", crop.crop_bbox_json)
            print("  Dimensions:", crop.width, "x", crop.height)
            print("  Review status:", crop.review_status)
            print("  Backup:", item["backup_path"])
        print("\nOnly crop IDs 4 and 5 were modified.")
        print("Question extraction run and associations were not changed.")
    except Exception as exc:
        db.rollback()
        for item in prepared:
            if item["temp_path"].exists():
                item["temp_path"].unlink()
        print("\nCOMMIT ABORTED:", str(exc))
        raise
    finally:
        db.close()
if __name__ == "__main__":
    main()
