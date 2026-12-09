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
OUTPUT = ROOT / "scripts" / "document_7_batch1_crop_previews"
OUTPUT.mkdir(parents=True, exist_ok=True)
OPTIONS = {
    4: [
        ("A_top5", (10, 5, 10, 10)),
        ("B_top2", (10, 2, 10, 10)),
        ("C_top0", (10, 0, 10, 10)),
    ],
    5: [
        ("A_left5_top5", (5, 5, 10, 10)),
        ("B_left2_top2", (2, 2, 10, 10)),
        ("C_left0_top0", (0, 0, 10, 10)),
    ],
}
def crop_image(page, region, margins):
    left_pad, top_pad, right_pad, bottom_pad = margins
    x0 = max(0, region.x0 - left_pad)
    y0 = max(0, region.y0 - top_pad)
    x1 = min(region.page_width, region.x1 + right_pad)
    y1 = min(region.page_height, region.y1 + bottom_pad)
    sx = page.width / region.page_width
    sy = page.height / region.page_height
    pixel_box = (
        max(0, math.floor(x0 * sx)),
        max(0, math.floor(y0 * sy)),
        min(page.width, math.ceil(x1 * sx)),
        min(page.height, math.ceil(y1 * sy)),
    )
    return page.crop(pixel_box), pixel_box
def font(size, bold=False):
    name = "arialbd.ttf" if bold else "arial.ttf"
    path = Path(r"C:\Windows\Fonts") / name
    if path.is_file():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()
def contain(image, size):
    image = image.copy()
    image.thumbnail(size, Image.Resampling.LANCZOS)
    return image
def main():
    db = SessionLocal()
    try:
        sheet_width = 1500
        card_height = 390
        header_height = 70
        sheet = Image.new(
            "RGB",
            (sheet_width, header_height + 6 * card_height),
            (242, 244, 247),
        )
        draw = ImageDraw.Draw(sheet)
        draw.text(
            (20, 15),
            "Document 7 — Batch 1 Crop Corrections",
            fill=(30, 35, 45),
            font=font(25, True),
        )
        print("\nBATCH 1 CROP PREVIEW GENERATION")
        print("=" * 60)
        print("Mode: PREVIEW ONLY")
        for crop_id, options in OPTIONS.items():
            crop_record = db.get(DocumentVisualCrop, crop_id)
            if crop_record is None:
                raise RuntimeError(f"Missing crop {crop_id}")
            region = db.get(
                DocumentRegion,
                crop_record.source_region_id,
            )
            asset = db.get(
                DocumentVisualAsset,
                crop_record.source_visual_asset_id,
            )
            if region is None or asset is None:
                raise RuntimeError(f"Missing source for crop {crop_id}")
            if (
                region.document_id != 7
                or asset.document_id != 7
                or region.page_number != crop_record.page_number
                or asset.page_number != crop_record.page_number
                or region.visual_asset_id != asset.id
            ):
                raise RuntimeError(f"Source mismatch for crop {crop_id}")
            with Image.open(asset.file_path) as opened:
                page = opened.convert("RGB")
            # Verify the current crop is reproduced exactly.
            baseline, _ = crop_image(
                page, region, (10, 10, 10, 10)
            )
            with Image.open(crop_record.file_path) as opened:
                existing = opened.convert("RGB")
            if (
                baseline.size != existing.size
                or ImageChops.difference(
                    baseline, existing
                ).getbbox() is not None
            ):
                raise RuntimeError(
                    f"Original crop reproduction failed for #{crop_id}"
                )
            print(
                f"\nCrop #{crop_id}: original reproduced exactly."
            )
            for option_name, margins in options:
                candidate, pixel_box = crop_image(
                    page, region, margins
                )
                preview_path = OUTPUT / (
                    f"crop_{crop_id}_{option_name}.png"
                )
                candidate.save(preview_path)
                card_y = (
                    header_height
                    + (crop_id - 1) * card_height
                    + (0 if crop_id == 4 else -2 * card_height)
                )
                # Three options for crop 4 occupy rows 1–3;
                # three options for crop 5 occupy rows 4–6.
                option_index = options.index(
                    (option_name, margins)
                )
                global_row = (
                    option_index if crop_id == 4
                    else 3 + option_index
                )
                card_y = header_height + global_row * card_height
                draw.rectangle(
                    (10, card_y + 5, sheet_width - 10,
                     card_y + card_height - 5),
                    fill=(255, 255, 255),
                    outline=(205, 210, 220),
                    width=2,
                )
                draw.text(
                    (25, card_y + 15),
                    f"CROP #{crop_id} — OPTION {option_name}",
                    fill=(30, 90, 160),
                    font=font(21, True),
                )
                draw.text(
                    (25, card_y + 48),
                    f"Margins L/T/R/B: {margins} pt",
                    fill=(80, 85, 95),
                    font=font(15),
                )
                page_thumb = contain(page, (210, 300))
                px = 25 + (210 - page_thumb.width) // 2
                py = card_y + 78
                sheet.paste(page_thumb, (px, py))
                sx = page_thumb.width / page.width
                sy = page_thumb.height / page.height
                l, t, r, b = pixel_box
                draw.rectangle(
                    (
                        px + l * sx,
                        py + t * sy,
                        px + r * sx,
                        py + b * sy,
                    ),
                    outline=(220, 45, 45),
                    width=3,
                )
                preview = contain(candidate, (1120, 300))
                cx = 280 + (1120 - preview.width) // 2
                cy = card_y + 78 + (300 - preview.height) // 2
                draw.rectangle(
                    (275, card_y + 75, 1435, card_y + 385),
                    fill=(237, 239, 243),
                    outline=(215, 220, 225),
                )
                sheet.paste(preview, (cx, cy))
                print(
                    f"  {option_name}: {candidate.width}x"
                    f"{candidate.height}"
                )
        sheet_path = OUTPUT / "batch1_crop_corrections.png"
        sheet.save(sheet_path)
        print("\nComparison sheet:", sheet_path)
        print("No database records or original images modified.")
    finally:
        db.close()
if __name__ == "__main__":
    main()
