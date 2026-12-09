import sys
from pathlib import Path
from textwrap import wrap
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app.models.student
import app.models.document
import app.models.document_processing_run
import app.models.document_visual_asset
import app.models.document_region
import app.models.extracted_question
import app.models.document_visual_crop
import app.models.document_question_visual
from PIL import Image, ImageDraw, ImageFont
from app.database.connection import SessionLocal
from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
from app.models.document_question_visual import DocumentQuestionVisual
from app.models.extracted_question import ExtractedQuestion
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "scripts" / "document_7_review_batch_2.png"
# Previously verified question associations.
EXPECTED = {
    6:  {"region": 1162, "qid": 581, "label": "4(iii)", "role": "diagram"},
    7:  {"region": 1172, "qid": 585, "label": "5(i)", "role": "graph"},
    8:  {"region": 1206, "qid": 597, "label": "6(ii)", "role": "table_grid_component"},
    10: {"region": 1232, "qid": 600, "label": "7(ii)", "role": "table_grid_component"},
    11: {"region": 1267, "qid": 615, "label": "9(ii)", "role": "graph"},
    12: {"region": 1286, "qid": 618, "label": "9(iii)", "role": "diagram"},
    13: {"region": 1301, "qid": 624, "label": "10(ii)", "role": "table_grid_component"},
    14: {"region": 1300, "qid": 628, "label": "10(iii)", "role": "diagram"},
}
CARD_W = 1060
CARD_H = 570
COLS = 2
GAP = 18
MARGIN = 20
HEADER_H = 75
def get_font(size, bold=False):
    filename = "arialbd.ttf" if bold else "arial.ttf"
    font_path = Path(r"C:\Windows\Fonts") / filename
    if font_path.exists():
        return ImageFont.truetype(str(font_path), size)
    return ImageFont.load_default()
def resolve_path(value):
    path = Path(value)
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()
def field_value(obj, candidates, default=None):
    for name in candidates:
        if hasattr(obj, name):
            value = getattr(obj, name)
            if value is not None and value != "":
                return value
    return default
def get_question_details(question):
    label = field_value(
        question,
        ("question_number", "question_label", "display_number",
         "label", "subpart_label"),
    )
    qtype = field_value(
        question,
        ("question_type", "type", "response_type"),
        "Not specified",
    )
    text = field_value(
        question,
        ("question_text", "text", "raw_text",
         "content", "extracted_text"),
        "",
    )
    return label, qtype, str(text)
def fit_image(image, max_size):
    image = image.copy()
    ratio = min(
        max_size[0] / image.width,
        max_size[1] / image.height,
    )
    new_size = (
        max(1, round(image.width * ratio)),
        max(1, round(image.height * ratio)),
    )
    return image.resize(new_size, Image.Resampling.LANCZOS)
def draw_wrapped(draw, text, xy, width_chars, font, fill, max_lines=None):
    lines = wrap(str(text), width=width_chars) or [""]
    if max_lines is not None:
        lines = lines[:max_lines]
    x, y = xy
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += font.size + 5
    return y
def main():
    db = SessionLocal()
    try:
        print("\nDOCUMENT 7 — REVIEW BATCH 2")
        print("=" * 65)
        print("Target crops:", list(EXPECTED))
        print("Mode: READ ONLY")
        associations = db.query(DocumentQuestionVisual).all()
        sheet_width = MARGIN * 2 + COLS * CARD_W + GAP
        rows = (len(EXPECTED) + COLS - 1) // COLS
        sheet_height = HEADER_H + MARGIN * 2 + rows * CARD_H + (rows - 1) * GAP
        sheet = Image.new(
            "RGB", (sheet_width, sheet_height), (240, 242, 246)
        )
        draw = ImageDraw.Draw(sheet)
        draw.text(
            (MARGIN, 18),
            "DOCUMENT 7 — VISUAL REVIEW BATCH 2",
            fill=(25, 32, 45),
            font=get_font(28, True),
        )
        draw.text(
            (MARGIN, 49),
            "Crops 6, 7, 8, 10, 11, 12, 13 and 14 — preview only",
            fill=(85, 90, 100),
            font=get_font(16),
        )
        for index, (crop_id, expected) in enumerate(EXPECTED.items()):
            crop = db.get(DocumentVisualCrop, crop_id)
            if crop is None or crop.document_id != 7:
                raise RuntimeError(
                    f"Crop #{crop_id} missing or belongs to another document."
                )
            region = db.get(DocumentRegion, crop.source_region_id)
            asset = db.get(
                DocumentVisualAsset, crop.source_visual_asset_id
            )
            question = db.get(ExtractedQuestion, expected["qid"])
            if region is None or asset is None or question is None:
                raise RuntimeError(
                    f"Missing region, asset or question for crop #{crop_id}."
                )
            if (
                region.id != expected["region"]
                or region.document_id != 7
                or asset.document_id != 7
                or asset.page_number != crop.page_number
                or region.page_number != crop.page_number
                or region.visual_asset_id != asset.id
            ):
                raise RuntimeError(
                    f"Source linkage validation failed for crop #{crop_id}."
                )
            matching = [
                a for a in associations
                if getattr(a, "visual_crop_id", None) == crop_id
            ]
            if len(matching) != 1:
                raise RuntimeError(
                    f"Expected one association for crop #{crop_id}; "
                    f"found {len(matching)}."
                )
            association = matching[0]
            linked_qid = field_value(
                association, ("question_id", "extracted_question_id")
            )
            if linked_qid != expected["qid"]:
                raise RuntimeError(
                    f"Question association mismatch for crop #{crop_id}: "
                    f"expected {expected['qid']}, got {linked_qid}."
                )
            page_path = resolve_path(asset.file_path)
            crop_path = resolve_path(crop.file_path)
            if not page_path.is_file():
                raise FileNotFoundError(page_path)
            if not crop_path.is_file():
                raise FileNotFoundError(crop_path)
            with Image.open(page_path) as im:
                page = im.convert("RGB")
            with Image.open(crop_path) as im:
                crop_image = im.convert("RGB")
            question_label, question_type, question_text = (
                get_question_details(question)
            )
            display_label = str(question_label or expected["label"])
            role = field_value(
                association,
                ("role", "visual_role", "association_role"),
                expected["role"],
            )
            assoc_status = field_value(
                association, ("review_status",), "unknown"
            )
            col = index % COLS
            row = index // COLS
            x = MARGIN + col * (CARD_W + GAP)
            y = HEADER_H + MARGIN + row * (CARD_H + GAP)
            draw.rounded_rectangle(
                (x, y, x + CARD_W, y + CARD_H),
                radius=12,
                fill=(255, 255, 255),
                outline=(200, 205, 215),
                width=2,
            )
            draw.text(
                (x + 18, y + 14),
                f"CROP #{crop_id}  |  Q{display_label}",
                font=get_font(22, True),
                fill=(30, 75, 140),
            )
            draw.text(
                (x + 18, y + 48),
                f"Page {crop.page_number}   |   Role: {role}   |   "
                f"Crop status: {crop.review_status}",
                font=get_font(15),
                fill=(75, 80, 90),
            )
            draw.text(
                (x + 18, y + 70),
                f"Association status: {assoc_status}   |   "
                f"Crop size: {crop.width} x {crop.height}",
                font=get_font(14),
                fill=(90, 95, 105),
            )
            # Source-page thumbnail on the left.
            page_thumb = fit_image(page, (200, 385))
            page_x = x + 18 + (200 - page_thumb.width) // 2
            page_y = y + 112 + (385 - page_thumb.height) // 2
            sheet.paste(page_thumb, (page_x, page_y))
            # Mark both the source region and stored crop boundary.
            draw_page = ImageDraw.Draw(sheet)
            sx = page_thumb.width / region.page_width
            sy = page_thumb.height / region.page_height
            rb = (
                page_x + region.x0 * sx,
                page_y + region.y0 * sy,
                page_x + region.x1 * sx,
                page_y + region.y1 * sy,
            )
            draw_page.rectangle(rb, outline=(235, 145, 35), width=3)
            bbox = crop.crop_bbox_json
            cb = (
                page_x + bbox[0] * sx,
                page_y + bbox[1] * sy,
                page_x + bbox[2] * sx,
                page_y + bbox[3] * sy,
            )
            draw_page.rectangle(cb, outline=(215, 45, 45), width=3)
            draw.text(
                (x + 18, y + 505),
                "Orange: source region  |  Red: stored crop boundary",
                font=get_font(12),
                fill=(85, 85, 95),
            )
            # Enlarged crop on the right.
            crop_preview = fit_image(crop_image, (800, 430))
            crop_x = x + 240 + (800 - crop_preview.width) // 2
            crop_y = y + 115 + (430 - crop_preview.height) // 2
            sheet.paste(crop_preview, (crop_x, crop_y))
            draw.rectangle(
                (x + 235, y + 110, x + 1040, y + 550),
                outline=(215, 220, 228),
                width=2,
            )
            text_preview = question_text.strip()
            if text_preview:
                draw_wrapped(
                    draw,
                    "Question text: " + text_preview[:180],
                    (x + 240, y + 555),
                    105,
                    get_font(11),
                    (90, 90, 100),
                    max_lines=1,
                )
            print(
                f"Crop #{crop_id}: page {crop.page_number}, "
                f"Q{display_label}, role={role}, "
                f"association verified, status={crop.review_status}"
            )
        sheet.save(OUTPUT)
        print("\nCONTACT SHEET CREATED")
        print(OUTPUT)
        print("\nNo database records or image files were modified.")
    finally:
        db.close()
if __name__ == "__main__":
    main()
