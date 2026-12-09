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
from PIL import Image, ImageDraw, ImageFont
from app.database.connection import SessionLocal
from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "scripts" / "document_7_crop9_targeted_masks"
OUTPUT.mkdir(parents=True, exist_ok=True)
# Two isolated text areas, in crop pixel coordinates.
OPTIONS = {
    "M4": [
        [(110, 12), (166, 12), (166, 27), (145, 35), (110, 35)],
        [(40, 49), (102, 49), (102, 73), (40, 73)],
    ],
    "M5": [
        [(104, 8), (171, 8), (171, 30), (148, 39), (104, 39)],
        [(32, 43), (112, 43), (112, 79), (32, 79)],
    ],
    "M6": [
        [(98, 4), (175, 4), (175, 35), (145, 43), (98, 43)],
        [(25, 37), (120, 37), (120, 85), (25, 85)],
    ],
}
def make_font(size, bold=False):
    name = "arialbd.ttf" if bold else "arial.ttf"
    path = Path(r"C:\Windows\Fonts") / name
    if path.is_file():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()
def main():
    db = SessionLocal()
    try:
        crop_record = db.get(DocumentVisualCrop, 9)
        if (
            crop_record is None
            or crop_record.document_id != 7
            or crop_record.source_region_id != 1231
        ):
            raise RuntimeError("Unexpected crop 9 record.")
        region = db.get(DocumentRegion, 1231)
        asset = db.get(DocumentVisualAsset, 55)
        if region is None or asset is None:
            raise RuntimeError("Source region or page asset missing.")
        if (
            asset.page_number != 12
            or region.page_number != 12
            or region.visual_asset_id != asset.id
        ):
            raise RuntimeError("Source page/region mismatch.")
        with Image.open(asset.file_path) as opened:
            page = opened.convert("RGB")
        # Use the diagram-preserving A_top5 crop.
        margins = (10, 5, 10, 10)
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
        base = page.crop(pixel_box)
        if base.size != (273, 253):
            raise RuntimeError(
                f"Unexpected base crop size: {base.size}"
            )
        print("\nCROP 9 TARGETED MASK PREVIEWS")
        print("=" * 60)
        print("Base crop:", base.size)
        print("Source page:", page.size)
        candidates = []
        for name, polygons in OPTIONS.items():
            candidate = base.copy()
            draw = ImageDraw.Draw(candidate)
            for polygon in polygons:
                draw.polygon(
                    polygon,
                    fill=(255, 255, 255),
                )
            path = OUTPUT / f"crop9_{name}.png"
            candidate.save(path)
            candidates.append((name, candidate))
            print(f"{name}: {candidate.size} | {path.name}")
        # Build review sheet.
        width = 1150
        row_height = 300
        header_height = 70
        sheet = Image.new(
            "RGB",
            (width, header_height + len(candidates) * row_height),
            (242, 244, 247),
        )
        draw = ImageDraw.Draw(sheet)
        draw.text(
            (20, 17),
            "Crop #9 — Targeted Mask Review",
            fill=(30, 35, 45),
            font=make_font(25, True),
        )
        for index, (name, candidate) in enumerate(candidates):
            y = header_height + index * row_height
            draw.rectangle(
                (10, y + 5, width - 10, y + row_height - 5),
                fill=(255, 255, 255),
                outline=(205, 210, 220),
                width=2,
            )
            draw.text(
                (25, y + 15),
                f"OPTION {name}",
                fill=(30, 100, 160),
                font=make_font(21, True),
            )
            draw.text(
                (25, y + 47),
                "Two localized white masks; original diagram retained",
                fill=(85, 90, 100),
                font=make_font(15),
            )
            preview = candidate.copy()
            preview.thumbnail((850, 225), Image.Resampling.LANCZOS)
            px = 285 + (850 - preview.width) // 2
            py = y + 70 + (225 - preview.height) // 2
            sheet.paste(preview, (px, py))
        sheet_path = OUTPUT / "crop9_targeted_mask_comparison.png"
        sheet.save(sheet_path)
        print("\nComparison sheet:", sheet_path)
        print("No database records or original crop files changed.")
    finally:
        db.close()
if __name__ == "__main__":
    main()
