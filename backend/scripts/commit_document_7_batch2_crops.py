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
PREVIEW_DIR = ROOT / "scripts" / "document_7_batch2_crop_previews"
# Crop ID: (preview filename, margins L/T/R/B in PDF points, expected region ID)
SELECTIONS = {
    6:  ("crop_6_B.png",  (2, 2, 10, 10), 1162),
    8:  ("crop_8_B.png",  (10, 10, 10, 2), 1206),
    10: ("crop_10_B.png", (10, 2, 10, 2), 1232),
    13: ("crop_13_B.png", (10, 2, 10, 2), 1301),
    14: ("crop_14_B.png", (10, 2, 10, 10), 1300),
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
    # Store actual pixel-aligned crop boundaries in PDF-point coordinates.
    aligned_bbox = [
        pixel_box[0] / sx,
        pixel_box[1] / sy,
        pixel_box[2] / sx,
        pixel_box[3] / sy,
    ]
    return page.crop(pixel_box), aligned_bbox
def same_image(first, second):
    return (
        first.size == second.size
        and ImageChops.difference(first, second).getbbox() is None
    )
def same_bbox(first, second, tolerance=1e-6):
    return (
        isinstance(first, list)
        and len(first) == 4
        and all(
            abs(float(a) - float(b)) <= tolerance
            for a, b in zip(first, second)
        )
    )
def main():
    db = SessionLocal()
    prepared = []
    replaced = []
    try:
        print("\nDOCUMENT 7 — BATCH 2 CROP COMMIT")
        print("=" * 65)
        print("Selected crop IDs:", list(SELECTIONS))
        print("Preview directory:", PREVIEW_DIR)
        print("Mode: validated commit")
        # Validate every crop before creating backups or replacing files.
        for crop_id, (preview_name, margins, expected_region_id) in SELECTIONS.items():
            crop = db.get(DocumentVisualCrop, crop_id)
            if crop is None or crop.document_id != 7:
                raise RuntimeError(
                    f"Crop #{crop_id} is missing or belongs to another document."
                )
            if crop.source_region_id != expected_region_id:
                raise RuntimeError(
                    f"Crop #{crop_id} has unexpected source region "
                    f"{crop.source_region_id}; expected {expected_region_id}."
                )
            if crop.review_status != "proposed":
                raise RuntimeError(
                    f"Crop #{crop_id} is not proposed "
                    f"(current status: {crop.review_status}). "
                    "Aborting to protect its review state."
                )
            region = db.get(
                DocumentRegion, crop.source_region_id
            )
            asset = db.get(
                DocumentVisualAsset, crop.source_visual_asset_id
            )
            if region is None or asset is None:
                raise RuntimeError(
                    f"Missing source region or asset for crop #{crop_id}."
                )
            if (
                region.document_id != 7
                or asset.document_id != 7
                or region.page_number != crop.page_number
                or asset.page_number != crop.page_number
                or region.visual_asset_id != asset.id
            ):
                raise RuntimeError(
                    f"Source linkage validation failed for crop #{crop_id}."
                )
            if (
                not isinstance(crop.crop_bbox_json, list)
                or len(crop.crop_bbox_json) != 4
            ):
                raise RuntimeError(
                    f"Invalid crop_bbox_json for crop #{crop_id}."
                )
            page_path = resolve_path(asset.file_path)
            crop_path = resolve_path(crop.file_path)
            preview_path = PREVIEW_DIR / preview_name
            for path in (page_path, crop_path, preview_path):
                if not path.is_file():
                    raise FileNotFoundError(path)
            with Image.open(page_path) as im:
                page = im.convert("RGB")
            with Image.open(crop_path) as im:
                existing = im.convert("RGB")
            # All five crops are expected to retain their original
            # 10-point baseline before this batch correction.
            original, _ = make_crop(
                page, region, (10, 10, 10, 10)
            )
            if not same_image(original, existing):
                raise RuntimeError(
                    f"Existing crop #{crop_id} does not match "
                    "the original source reconstruction."
                )
            candidate, new_bbox = make_crop(
                page, region, margins
            )
            with Image.open(preview_path) as im:
                preview = im.convert("RGB")
            if not same_image(candidate, preview):
                raise RuntimeError(
                    f"Selected preview mismatch for crop #{crop_id}."
                )
            backup_path = crop_path.with_name(
                crop_path.stem
                + ".pre_batch2_commit"
                + crop_path.suffix
            )
            temp_path = crop_path.with_name(
                crop_path.stem
                + ".batch2_tmp"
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
                f"[VALIDATED] Crop #{crop_id}: "
                f"{candidate.width}x{candidate.height}, "
                f"margins={margins}, region={expected_region_id}"
            )
        print("\nAll five original crops and selected previews passed.")
        # Preserve originals and prepare replacement files.
        for item in prepared:
            shutil.copy2(
                item["crop_path"], item["backup_path"]
            )
            item["candidate"].save(
                item["temp_path"], format="PNG"
            )
        # Replace image files and update matching database records.
        try:
            for item in prepared:
                item["temp_path"].replace(item["crop_path"])
                replaced.append(item)
                crop = item["crop"]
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
            # Restore any image already replaced if the DB update fails.
            for item in reversed(replaced):
                shutil.copy2(
                    item["backup_path"], item["crop_path"]
                )
            raise
        print("\nCOMMIT SUCCESSFUL")
        print("=" * 65)
        for item in prepared:
            crop = item["crop"]
            print(f"\nCrop #{crop.id}")
            print("  New bbox:", crop.crop_bbox_json)
            print("  Dimensions:", f"{crop.width} x {crop.height}")
            print("  Review status:", crop.review_status)
            print("  Backup:", item["backup_path"])
        print("\nExactly five crop records were updated.")
        print("Question extraction runs and associations were not changed.")
        print("No crop was approved automatically.")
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
