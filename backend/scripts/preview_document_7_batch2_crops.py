import sys
import math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app.models.student
import app.models.document
import app.models.document_processing_run
import app.models.document_visual_asset
import app.models.document_region
import app.models.extracted_question
import app.models.document_visual_crop
from PIL import Image, ImageDraw, ImageFont, ImageChops
from app.database.connection import SessionLocal
from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "scripts" / "document_7_batch2_crop_previews"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
# Margins are (left, top, right, bottom), in PDF points.
OPTIONS = {
    6: [
        ("A", (5, 5, 10, 10)),
        ("B", (2, 2, 10, 10)),
        ("C", (0, 0, 10, 10)),
    ],
    8: [
        ("A", (10, 10, 10, 5)),
        ("B", (10, 10, 10, 2)),
        ("C", (10, 10, 10, 0)),
    ],
    10: [
        ("A", (10, 5, 10, 5)),
        ("B", (10, 2, 10, 2)),
        ("C", (10, 0, 10, 0)),
    ],
    13: [
        ("A", (10, 5, 10, 5)),
        ("B", (10, 2, 10, 2)),
        ("C", (10, 0, 10, 0)),
    ],
    14: [
        ("A", (10, 5, 10, 10)),
        ("B", (10, 2, 10, 10)),
        ("C", (10, 0, 10, 10)),
    ],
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
    return page.crop(pixel_box)
def same_image(first, second):
    return (
        first.size == second.size
        and ImageChops.difference(first, second).getbbox() is None
    )
def get_font(size, bold=False):
    name = "arialbd.ttf" if bold else "arial.ttf"
    path = Path(r"C:\Windows\Fonts") / name
    if path.is_file():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()
def fit_image(image, max_size):
    image = image.copy()
    image.thumbnail(max_size, Image.Resampling.LANCZOS)
    return image
def main():
    db = SessionLocal()
    prepared = []
    try:
        print("\nDOCUMENT 7 — BATCH 2 CROP OPTIONS")
        print("=" * 60)
        print("Preview only. No database or original-image changes.")
        for crop_id, options in OPTIONS.items():
            crop = db.get(DocumentVisualCrop, crop_id)
            if crop is None or crop.document_id != 7:
                raise RuntimeError(
                    f"Crop {crop_id} missing or belongs to another document."
                )
            region = db.get(
                DocumentRegion, crop.source_region_id
            )
            asset = db.get(
                DocumentVisualAsset, crop.source_visual_asset_id
            )
            if region is None or asset is None:
                raise RuntimeError(
                    f"Missing source region or visual asset for crop {crop_id}."
                )
            if (
                region.document_id != 7
                or asset.document_id != 7
                or region.page_number != crop.page_number
                or asset.page_number != crop.page_number
                or region.visual_asset_id != asset.id
            ):
                raise RuntimeError(
                    f"Source linkage mismatch for crop {crop_id}."
                )
            page_path = resolve_path(asset.file_path)
            current_path = resolve_path(crop.file_path)
            if not page_path.is_file() or not current_path.is_file():
                raise FileNotFoundError(
                    f"Missing source or current crop file for #{crop_id}."
                )
            with Image.open(page_path) as im:
                page = im.convert("RGB")
            with Image.open(current_path) as im:
                current = im.convert("RGB")
            # These crops have not previously been adjusted.
            # Confirm exact reproduction with the original 10pt margins.
            baseline = make_crop(
                page, region, (10, 10, 10, 10)
            )
            if not same_image(baseline, current):
                raise RuntimeError(
                    f"Original crop #{crop_id} does not reproduce "
                    "exactly from the source page. Aborting."
                )
            print(
                f"\nCrop #{crop_id}: source and original image verified "
                f"({current.width}x{current.height})."
            )
            for option_name, margins in options:
                candidate = make_crop(page, region, margins)
                filename = f"crop_{crop_id}_{option_name}.png"
                candidate_path = OUTPUT_DIR / filename
                candidate.save(candidate_path)
                prepared.append({
                    "crop_id": crop_id,
                    "option": option_name,
                    "margins": margins,
                    "image": candidate.copy(),
                    "path": candidate_path,
                })
                print(
                    f"  Option {option_name}: "
                    f"margins={margins}, "
                    f"size={candidate.width}x{candidate.height}"
                )
        # Build one comparison sheet: three alternatives per crop.
        card_w = 470
        card_h = 375
        gap = 14
        margin = 18
        header_h = 75
        columns = 3
        rows = len(OPTIONS) * 1
        sheet_w = margin * 2 + columns * card_w + (columns - 1) * gap
        sheet_h = header_h + margin * 2 + rows * card_h + (rows - 1) * gap
        sheet = Image.new(
            "RGB", (sheet_w, sheet_h), (240, 242, 246)
        )
        draw = ImageDraw.Draw(sheet)
        draw.text(
            (margin, 15),
            "DOCUMENT 7 — BATCH 2 CROP BOUNDARY OPTIONS",
            fill=(25, 32, 45),
            font=get_font(25, True),
        )
        draw.text(
            (margin, 47),
            "Compare A, B and C for each crop. Preview only.",
            fill=(85, 90, 100),
            font=get_font(15),
        )
        for crop_index, crop_id in enumerate(OPTIONS):
            group = [
                item for item in prepared
                if item["crop_id"] == crop_id
            ]
            y = header_h + margin + crop_index * (
                card_h + gap
            )
            for col, item in enumerate(group):
                x = margin + col * (card_w + gap)
                draw.rectangle(
                    (x, y, x + card_w, y + card_h),
                    fill=(255, 255, 255),
                    outline=(195, 202, 214),
                    width=2,
                )
                draw.text(
                    (x + 14, y + 12),
                    f"CROP #{crop_id} — OPTION {item['option']}",
                    fill=(30, 75, 140),
                    font=get_font(19, True),
                )
                draw.text(
                    (x + 14, y + 43),
                    f"L/T/R/B: {item['margins']} pt",
                    fill=(80, 85, 95),
                    font=get_font(14),
                )
                preview = fit_image(
                    item["image"], (card_w - 28, card_h - 85)
                )
                px = x + (card_w - preview.width) // 2
                py = y + 70 + (
                    card_h - 85 - preview.height
                ) // 2
                sheet.paste(preview, (px, py))
                draw.rectangle(
                    (
                        x + 8, y + 68,
                        x + card_w - 8, y + card_h - 8
                    ),
                    outline=(225, 228, 234),
                    width=1,
                )
        sheet_path = OUTPUT_DIR / "batch2_crop_options.png"
        sheet.save(sheet_path)
        print("\nCOMPARISON SHEET CREATED")
        print(sheet_path)
        print("\nIndividual full-resolution previews are also saved.")
        print("No database rows or original crop images were changed.")
    finally:
        db.close()
if __name__ == "__main__":
    main()
