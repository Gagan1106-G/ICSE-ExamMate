import sys
from pathlib import Path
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
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
from app.models.document_question_visual import DocumentQuestionVisual
from app.models.extracted_question import ExtractedQuestion
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "scripts" / "document_7_review_batch_1.png"
CROP_IDS = [2, 3, 4, 5]
CARD_W = 850
CARD_H = 475
GAP = 22
MARGIN = 20
HEADER = 90
COLS = 2
def load_font(size, bold=False):
    name = "arialbd.ttf" if bold else "arial.ttf"
    path = Path(r"C:\Windows\Fonts") / name
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()
def wrap(draw, text, font, width, max_lines=3):
    words = str(text).split()
    lines, current = [], ""
    for word in words:
        test = (current + " " + word).strip()
        if draw.textlength(test, font=font) <= width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip() + "..."
    return lines
def fit(image, size, allow_upscale=False):
    image = image.copy()
    factor = min(size[0] / image.width, size[1] / image.height)
    if not allow_upscale:
        factor = min(factor, 1.0)
    else:
        factor = min(factor, 2.0)
    dimensions = (
        max(1, int(image.width * factor)),
        max(1, int(image.height * factor)),
    )
    return image.resize(dimensions, Image.Resampling.LANCZOS)
db = SessionLocal()
try:
    crops = db.scalars(
        select(DocumentVisualCrop)
        .where(
            DocumentVisualCrop.document_id == 7,
            DocumentVisualCrop.processing_run_id == 7,
            DocumentVisualCrop.id.in_(CROP_IDS),
        )
        .order_by(DocumentVisualCrop.id)
    ).all()
    if len(crops) != len(CROP_IDS):
        raise RuntimeError("One or more requested crops are missing.")
    associations = db.execute(
        select(DocumentQuestionVisual, ExtractedQuestion)
        .join(
            ExtractedQuestion,
            DocumentQuestionVisual.extracted_question_id
            == ExtractedQuestion.id,
        )
        .where(
            DocumentQuestionVisual.document_id == 7,
            DocumentQuestionVisual.processing_run_id == 10,
            DocumentQuestionVisual.visual_crop_id.in_(CROP_IDS),
        )
    ).all()
    links = {
        association.visual_crop_id: (association, question)
        for association, question in associations
    }
    rows = 2
    sheet = Image.new(
        "RGB",
        (
            MARGIN * 2 + COLS * CARD_W + GAP,
            HEADER + MARGIN * 2 + rows * CARD_H + GAP,
        ),
        (242, 244, 247),
    )
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (MARGIN, 17),
        "Document 7 — Visual Review Batch 1",
        font=load_font(27, True),
        fill=(30, 35, 45),
    )
    draw.text(
        (MARGIN, 55),
        "Crops 2, 3, 4 and 5 | Original page beside extracted crop",
        font=load_font(16),
        fill=(90, 98, 110),
    )
    for index, crop in enumerate(crops):
        col = index % COLS
        row = index // COLS
        x = MARGIN + col * (CARD_W + GAP)
        y = HEADER + MARGIN + row * (CARD_H + GAP)
        draw.rounded_rectangle(
            (x, y, x + CARD_W, y + CARD_H),
            radius=8,
            fill=(255, 255, 255),
            outline=(205, 211, 220),
            width=2,
        )
        link = links.get(crop.id)
        if link:
            association, question = link
            qnumber = question.question_number
            question_text = question.question_text
            role = association.role
        else:
            qnumber = "Unlinked"
            question_text = ""
            role = crop.crop_type
        draw.text(
            (x + 15, y + 12),
            f"CROP #{crop.id} | PAGE {crop.page_number} | {qnumber}",
            font=load_font(21, True),
            fill=(35, 45, 60),
        )
        draw.text(
            (x + 20, y + 48),
            "ORIGINAL PAGE",
            font=load_font(14, True),
            fill=(90, 100, 115),
        )
        draw.text(
            (x + 300, y + 48),
            "EXTRACTED CROP",
            font=load_font(14, True),
            fill=(90, 100, 115),
        )
        asset = db.get(
            DocumentVisualAsset,
            crop.source_visual_asset_id,
        )
        region = db.get(
            DocumentRegion,
            crop.source_region_id,
        )
        if asset is None or region is None:
            raise RuntimeError(f"Missing source for crop {crop.id}")
        with Image.open(asset.file_path) as opened:
            page = opened.convert("RGB")
        with Image.open(crop.file_path) as opened:
            crop_image = opened.convert("RGB")
        page_preview = fit(page, (245, 320))
        page_x = x + 20 + (245 - page_preview.width) // 2
        page_y = y + 80
        sheet.paste(page_preview, (page_x, page_y))
        # Draw the crop boundary over the source-page thumbnail.
        sx = page_preview.width / page.width
        sy = page_preview.height / page.height
        outline = (
            page_x + region.x0 / region.page_width * page_preview.width,
            page_y + region.y0 / region.page_height * page_preview.height,
            page_x + region.x1 / region.page_width * page_preview.width,
            page_y + region.y1 / region.page_height * page_preview.height,
        )
        draw.rectangle(outline, outline=(220, 45, 45), width=4)
        crop_preview = fit(
            crop_image,
            (555, 320),
            allow_upscale=True,
        )
        crop_x = x + 280 + (555 - crop_preview.width) // 2
        crop_y = y + 80 + (320 - crop_preview.height) // 2
        sheet.paste(crop_preview, (crop_x, crop_y))
        draw.text(
            (x + 18, y + 408),
            f"Region {crop.source_region_id} | {role} | "
            f"{crop.width} x {crop.height}px | "
            f"{crop.review_status.upper()}",
            font=load_font(15),
            fill=(70, 80, 95),
        )
        text_lines = wrap(
            draw,
            question_text,
            load_font(13),
            CARD_W - 35,
            max_lines=2,
        )
        for line_index, line in enumerate(text_lines):
            draw.text(
                (x + 18, y + 432 + line_index * 17),
                line,
                font=load_font(13),
                fill=(100, 105, 115),
            )
    sheet.save(OUTPUT, optimize=True)
    print("\nBATCH 1 CONTACT SHEET CREATED")
    print("Crop IDs:", CROP_IDS)
    print("PNG:", OUTPUT)
    print("Database changes: NONE")
finally:
    db.close()
