import sys
import math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# Register model dependencies.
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
OUTPUT = ROOT / "scripts" / "document_7_crop_rebuild_previews"
OUTPUT.mkdir(parents=True, exist_ok=True)
CANDIDATES = {
    1: [
        ("A_bottom20", (10, 10, 10, 20)),
        ("B_bottom25", (10, 10, 10, 25)),
        ("C_bottom30", (10, 10, 10, 30)),
    ],
    9: [
        ("D_inset2", (10, -2, 10, 10)),
        ("E_inset4", (10, -4, 10, 10)),
        ("F_inset6", (10, -6, 10, 10)),
    ],
}
FONT_PATH = Path(r"C:\Windows\Fonts\arial.ttf")
BOLD_PATH = Path(r"C:\Windows\Fonts\arialbd.ttf")
def font(size, bold=False):
    path = BOLD_PATH if bold else FONT_PATH
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()
TITLE_FONT = font(25, True)
BODY_FONT = font(18)
SMALL_FONT = font(15)
def make_crop(image, region, margins):
    left_pad, top_pad, right_pad, bottom_pad = margins
    x0 = max(0, region.x0 - left_pad)
    y0 = max(0, region.y0 - top_pad)
    x1 = min(region.page_width, region.x1 + right_pad)
    y1 = min(region.page_height, region.y1 + bottom_pad)
    scale_x = image.width / region.page_width
    scale_y = image.height / region.page_height
    # Match the original document-7 crop algorithm.
    left = max(0, math.floor(x0 * scale_x))
    top = max(0, math.floor(y0 * scale_y))
    right = min(image.width, math.ceil(x1 * scale_x))
    bottom = min(image.height, math.ceil(y1 * scale_y))
    crop = image.crop((left, top, right, bottom))
    actual_bbox = [x0, y0, x1, y1]
    return crop, actual_bbox, (left, top, right, bottom)
def contain(image, size):
    image = image.copy()
    image.thumbnail(size, Image.Resampling.LANCZOS)
    return image
def make_comparison_sheet(crop_id, page_image, region, options, page_number):
    width = 1280
    row_height = 430
    header_height = 85
    sheet = Image.new(
        "RGB",
        (width, header_height + len(options) * row_height),
        (242, 244, 247),
    )
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (22, 20),
        f"Crop #{crop_id} — Page {page_number}",
        fill=(25, 30, 40),
        font=TITLE_FONT,
    )
    draw.text(
        (22, 53),
        "Original page with candidate boundary | Corrected crop",
        fill=(90, 98, 110),
        font=SMALL_FONT,
    )
    colors = [
        (30, 110, 190),
        (20, 135, 95),
        (190, 110, 25),
    ]
    for index, option in enumerate(options):
        name = option["name"]
        margins = option["margins"]
        crop = option["image"]
        bbox = option["bbox"]
        pixel_box = option["pixel_box"]
        y = header_height + index * row_height
        color = colors[index]
        draw.rectangle(
            (10, y + 8, width - 10, y + row_height - 8),
            fill=(255, 255, 255),
            outline=(210, 215, 223),
            width=2,
        )
        draw.text(
            (25, y + 18),
            f"OPTION {name}",
            fill=color,
            font=TITLE_FONT,
        )
        draw.text(
            (25, y + 52),
            (
                f"Margins L/T/R/B: {margins[0]}/"
                f"{margins[1]}/{margins[2]}/{margins[3]} pt"
            ),
            fill=(65, 72, 83),
            font=SMALL_FONT,
        )
        draw.text(
            (25, y + 82),
            f"PDF bbox: {[round(v, 2) for v in bbox]}",
            fill=(65, 72, 83),
            font=SMALL_FONT,
        )
        # Original page thumbnail with candidate boundary.
        page_thumb = contain(page_image, (270, 285))
        page_x = 30 + (270 - page_thumb.width) // 2
        page_y = y + 125
        sheet.paste(page_thumb, (page_x, page_y))
        sx = page_thumb.width / page_image.width
        sy = page_thumb.height / page_image.height
        l, t, r, b = pixel_box
        rect = (
            page_x + l * sx,
            page_y + t * sy,
            page_x + r * sx,
            page_y + b * sy,
        )
        draw.rectangle(rect, outline=color, width=4)
        # Candidate crop preview.
        crop_view = contain(crop, (850, 320))
        crop_x = 390 + (850 - crop_view.width) // 2
        crop_y = y + 100 + (335 - crop_view.height) // 2
        draw.rectangle(
            (385, y + 90, 1240, y + 415),
            fill=(237, 239, 243),
            outline=(210, 215, 223),
        )
        sheet.paste(crop_view, (crop_x, crop_y))
        draw.text(
            (395, y + 385),
            f"Preview size: {crop.width} x {crop.height} pixels",
            fill=(70, 78, 90),
            font=SMALL_FONT,
        )
    return sheet
def main():
    session = SessionLocal()
    try:
        print("\nDOCUMENT 7 FLAGGED CROP REGENERATION")
        print("=" * 65)
        print("Mode: PREVIEW ONLY")
        print("Database writes: NONE")
        for crop_id, candidates in CANDIDATES.items():
            crop_record = session.get(DocumentVisualCrop, crop_id)
            if (
                crop_record is None
                or crop_record.document_id != 7
                or crop_record.processing_run_id != 7
            ):
                raise RuntimeError(
                    f"Unexpected crop record: {crop_id}"
                )
            region = session.get(
                DocumentRegion,
                crop_record.source_region_id,
            )
            asset = session.get(
                DocumentVisualAsset,
                crop_record.source_visual_asset_id,
            )
            if region is None or asset is None:
                raise RuntimeError(
                    f"Missing region or asset for crop {crop_id}"
                )
            if (
                region.document_id != 7
                or asset.document_id != 7
                or region.page_number != crop_record.page_number
                or asset.page_number != crop_record.page_number
                or region.visual_asset_id != asset.id
            ):
                raise RuntimeError(
                    f"Source metadata mismatch for crop {crop_id}"
                )
            with Image.open(asset.file_path) as opened:
                page_image = opened.convert("RGB")
            if (
                page_image.width != asset.width
                or page_image.height != asset.height
            ):
                raise RuntimeError(
                    f"Page image dimensions mismatch: page "
                    f"{crop_record.page_number}"
                )
            # Verify the original 10-point padding reproduces
            # the current crop exactly before creating alternatives.
            baseline, _, _ = make_crop(
                page_image,
                region,
                (10, 10, 10, 10),
            )
            with Image.open(crop_record.file_path) as opened:
                existing = opened.convert("RGB")
            if baseline.size != existing.size:
                raise RuntimeError(
                    f"Baseline dimensions differ for crop {crop_id}: "
                    f"generated={baseline.size}, "
                    f"existing={existing.size}"
                )
            difference = ImageChops.difference(baseline, existing)
            if difference.getbbox() is not None:
                raise RuntimeError(
                    f"Original crop reproduction failed for crop {crop_id}. "
                    "No candidate previews created for this crop."
                )
            print(
                f"\nCrop {crop_id}: original algorithm reproduced exactly."
            )
            option_data = []
            for name, margins in candidates:
                candidate, bbox, pixel_box = make_crop(
                    page_image,
                    region,
                    margins,
                )
                preview_path = OUTPUT / (
                    f"crop_{crop_id}_{name}.png"
                )
                candidate.save(preview_path, format="PNG")
                option_data.append({
                    "name": name,
                    "margins": margins,
                    "image": candidate,
                    "bbox": bbox,
                    "pixel_box": pixel_box,
                    "preview_path": str(preview_path),
                })
                print(
                    f"  Option {name}: "
                    f"{candidate.width} x {candidate.height} | "
                    f"{preview_path.name}"
                )
            sheet = make_comparison_sheet(
                crop_id,
                page_image,
                region,
                option_data,
                crop_record.page_number,
            )
            sheet_path = OUTPUT / f"crop_{crop_id}_comparison.png"
            sheet.save(sheet_path, format="PNG")
            print(f"  Comparison sheet: {sheet_path.name}")
        print("\n" + "=" * 65)
        print("PREVIEW GENERATION COMPLETE")
        print("Output directory:", OUTPUT)
        print("\nNo database records or original crop files were modified.")
    finally:
        session.close()
if __name__ == "__main__":
    main()

