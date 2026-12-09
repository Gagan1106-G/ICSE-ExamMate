import sys
import json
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
import app.models.document_question_visual
from sqlalchemy import select
from PIL import Image, ImageDraw, ImageFont, ImageOps
from app.database.connection import SessionLocal
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_question_visual import DocumentQuestionVisual
from app.models.extracted_question import ExtractedQuestion
DOCUMENT_ID = 7
SOURCE_RUN_ID = 7
QUESTION_RUN_ID = 10
BASE = Path(__file__).resolve().parents[1]
OUTPUT_IMAGE = BASE / "scripts" / "document_7_review_contact_sheet.png"
OUTPUT_JSON = BASE / "scripts" / "document_7_review_contact_sheet.json"
# Layout.
COLUMNS = 3
CARD_WIDTH = 510
CARD_HEIGHT = 390
GAP = 24
MARGIN = 24
HEADER_HEIGHT = 100
FOOTER_HEIGHT = 110
BACKGROUND = (242, 244, 247)
CARD_BACKGROUND = (255, 255, 255)
BORDER = (205, 211, 220)
TEXT_COLOR = (35, 40, 48)
MUTED = (100, 108, 120)
GREEN = (30, 125, 75)
ORANGE = (175, 105, 20)
def load_font(size, bold=False):
    candidates = []
    if bold:
        candidates.extend([
            Path(r"C:\Windows\Fonts\arialbd.ttf"),
            Path(r"C:\Windows\Fonts\segoeuib.ttf"),
        ])
    candidates.extend([
        Path(r"C:\Windows\Fonts\arial.ttf"),
        Path(r"C:\Windows\Fonts\segoeui.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ])
    for candidate in candidates:
        if candidate.is_file():
            try:
                return ImageFont.truetype(str(candidate), size)
            except OSError:
                pass
    return ImageFont.load_default()
FONT_TITLE = load_font(29, bold=True)
FONT_CARD_TITLE = load_font(20, bold=True)
FONT_LABEL = load_font(14, bold=True)
FONT_BODY = load_font(16)
FONT_SMALL = load_font(14)
def load_rgb(path):
    path = Path(path)
    if not path.is_file():
        return None
    try:
        with Image.open(path) as image:
            return ImageOps.exif_transpose(image).convert("RGB")
    except Exception as exc:
        print(f"WARNING: Could not open image {path}: {exc}")
        return None
def fit_image(canvas, image, bounds):
    x, y, width, height = bounds
    if image is None:
        return False
    image = image.copy()
    image.thumbnail((width, height), Image.Resampling.LANCZOS)
    px = x + (width - image.width) // 2
    py = y + (height - image.height) // 2
    canvas.paste(image, (px, py))
    return True
def wrap_text(draw, text, font, max_width, max_lines=2):
    words = str(text).split()
    lines = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and draw.textlength(
            last + "...", font=font
        ) > max_width:
            last = last[:-1]
        lines[-1] = last.rstrip() + "..."
    return lines
def draw_wrapped(draw, text, x, y, font, max_width,
                 fill=TEXT_COLOR, max_lines=2, line_height=20):
    lines = wrap_text(draw, text, font, max_width, max_lines)
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += line_height
    return y
def main():
    session = SessionLocal()
    try:
        print("\nDOCUMENT 7 VISUAL REVIEW CONTACT SHEET")
        print("=" * 65)
        # Fetch crops from the active source processing run.
        crops = session.scalars(
            select(DocumentVisualCrop)
            .where(
                DocumentVisualCrop.document_id == DOCUMENT_ID,
                DocumentVisualCrop.processing_run_id == SOURCE_RUN_ID,
                DocumentVisualCrop.crop_version == "crop-v1",
            )
            .order_by(
                DocumentVisualCrop.page_number,
                DocumentVisualCrop.id,
            )
        ).all()
        if len(crops) != 14:
            raise RuntimeError(
                f"Expected 14 crops; found {len(crops)}"
            )
        # Fetch question associations from the active question run.
        association_rows = session.execute(
            select(
                DocumentQuestionVisual,
                ExtractedQuestion,
            )
            .join(
                ExtractedQuestion,
                DocumentQuestionVisual.extracted_question_id
                == ExtractedQuestion.id,
            )
            .where(
                DocumentQuestionVisual.document_id == DOCUMENT_ID,
                DocumentQuestionVisual.processing_run_id
                == QUESTION_RUN_ID,
            )
            .order_by(DocumentQuestionVisual.id)
        ).all()
        associations_by_crop = {}
        annotations_without_crop = []
        for association, question in association_rows:
            entry = {
                "association_id": association.id,
                "question_id": question.id,
                "question_number": question.question_number,
                "page_number": question.page_number,
                "role": association.role,
                "review_status": association.review_status,
            }
            if association.visual_crop_id is None:
                annotations_without_crop.append({
                    **entry,
                    "source_region_id": association.source_region_id,
                })
            else:
                associations_by_crop.setdefault(
                    association.visual_crop_id, []
                ).append(entry)
        # Fetch original page images.
        asset_ids = {
            crop.source_visual_asset_id
            for crop in crops
            if crop.source_visual_asset_id is not None
        }
        assets = {}
        if asset_ids:
            asset_rows = session.scalars(
                select(DocumentVisualAsset).where(
                    DocumentVisualAsset.id.in_(asset_ids),
                    DocumentVisualAsset.document_id == DOCUMENT_ID,
                    DocumentVisualAsset.processing_run_id == SOURCE_RUN_ID,
                )
            ).all()
            assets = {asset.id: asset for asset in asset_rows}
        rows = math.ceil(len(crops) / COLUMNS)
        canvas_width = (
            MARGIN * 2
            + COLUMNS * CARD_WIDTH
            + (COLUMNS - 1) * GAP
        )
        canvas_height = (
            HEADER_HEIGHT
            + MARGIN
            + rows * CARD_HEIGHT
            + (rows - 1) * GAP
            + FOOTER_HEIGHT
            + MARGIN
        )
        sheet = Image.new(
            "RGB",
            (canvas_width, canvas_height),
            BACKGROUND,
        )
        draw = ImageDraw.Draw(sheet)
        # Header.
        draw.text(
            (MARGIN, 22),
            "Document 7 — Visual Review",
            font=FONT_TITLE,
            fill=TEXT_COLOR,
        )
        draw.text(
            (MARGIN, 62),
            (
                f"{len(crops)} crops  |  "
                f"{len(association_rows)} question associations  |  "
                f"Source run {SOURCE_RUN_ID}  |  "
                f"Question run {QUESTION_RUN_ID}"
            ),
            font=FONT_BODY,
            fill=MUTED,
        )
        metadata = []
        missing_crop_files = []
        missing_page_files = []
        for index, crop in enumerate(crops):
            row_index = index // COLUMNS
            column_index = index % COLUMNS
            x = MARGIN + column_index * (CARD_WIDTH + GAP)
            y = HEADER_HEIGHT + MARGIN + row_index * (
                CARD_HEIGHT + GAP
            )
            # Card surface.
            draw.rectangle(
                (
                    x,
                    y,
                    x + CARD_WIDTH,
                    y + CARD_HEIGHT,
                ),
                fill=CARD_BACKGROUND,
                outline=BORDER,
                width=2,
            )
            title = (
                f"Crop #{crop.id}  |  Page {crop.page_number}  |  "
                f"{crop.crop_type}"
            )
            draw.text(
                (x + 14, y + 12),
                title,
                font=FONT_CARD_TITLE,
                fill=TEXT_COLOR,
            )
            # Image labels.
            draw.text(
                (x + 18, y + 49),
                "SOURCE PAGE",
                font=FONT_LABEL,
                fill=MUTED,
            )
            draw.text(
                (x + 168, y + 49),
                "EXTRACTED CROP",
                font=FONT_LABEL,
                fill=MUTED,
            )
            page_asset = assets.get(crop.source_visual_asset_id)
            page_image = (
                load_rgb(page_asset.file_path)
                if page_asset is not None
                else None
            )
            crop_image = load_rgb(crop.file_path)
            if page_image is None:
                missing_page_files.append(crop.page_number)
            if crop_image is None:
                missing_crop_files.append(crop.id)
            # Image frames.
            draw.rectangle(
                (x + 14, y + 72, x + 150, y + 273),
                fill=(235, 237, 240),
                outline=BORDER,
            )
            draw.rectangle(
                (x + 162, y + 72, x + 496, y + 273),
                fill=(235, 237, 240),
                outline=BORDER,
            )
            fit_image(
                sheet,
                page_image,
                (x + 17, y + 75, 130, 195),
            )
            fit_image(
                sheet,
                crop_image,
                (x + 165, y + 75, 328, 195),
            )
            if page_image is None:
                draw.text(
                    (x + 37, y + 165),
                    "Page image\nunavailable",
                    font=FONT_SMALL,
                    fill=MUTED,
                )
            if crop_image is None:
                draw.text(
                    (x + 260, y + 165),
                    "Crop unavailable",
                    font=FONT_SMALL,
                    fill=MUTED,
                )
            linked = associations_by_crop.get(crop.id, [])
            question_refs = [
                f"{a['question_number']} (QID {a['question_id']})"
                for a in linked
            ]
            roles = sorted({
                a["role"] for a in linked
            })
            draw.text(
                (x + 14, y + 281),
                (
                    f"Region: {crop.source_region_id}  |  "
                    f"Asset: {crop.source_visual_asset_id}"
                ),
                font=FONT_BODY,
                fill=TEXT_COLOR,
            )
            draw_wrapped(
                draw,
                "Question: " + (
                    ", ".join(question_refs)
                    if question_refs else "No linked question"
                ),
                x + 14,
                y + 307,
                FONT_BODY,
                CARD_WIDTH - 28,
                max_lines=1,
            )
            status_color = (
                GREEN if crop.review_status == "approved"
                else ORANGE if crop.review_status == "rejected"
                else MUTED
            )
            role_text = ", ".join(roles) if roles else crop.crop_type
            draw.text(
                (x + 14, y + 338),
                f"Role: {role_text}",
                font=FONT_SMALL,
                fill=MUTED,
            )
            draw.text(
                (x + 285, y + 338),
                f"Review: {crop.review_status.upper()}",
                font=FONT_SMALL,
                fill=status_color,
            )
            metadata.append({
                "crop_id": crop.id,
                "page_number": crop.page_number,
                "source_region_id": crop.source_region_id,
                "source_visual_asset_id": crop.source_visual_asset_id,
                "crop_type": crop.crop_type,
                "crop_path": str(crop.file_path),
                "page_path": (
                    str(page_asset.file_path)
                    if page_asset is not None else None
                ),
                "crop_file_available": crop_image is not None,
                "page_file_available": page_image is not None,
                "review_status": crop.review_status,
                "associations": linked,
            })
            print(
                f"Crop {crop.id:>2} | Page {crop.page_number:>2} | "
                f"Region {crop.source_region_id} | "
                f"Questions: {', '.join(question_refs) or 'None'} | "
                f"Status: {crop.review_status}"
            )
        # Footer: associations without independent crops.
        footer_y = (
            HEADER_HEIGHT
            + MARGIN
            + rows * CARD_HEIGHT
            + (rows - 1) * GAP
            + 18
        )
        draw.text(
            (MARGIN, footer_y),
            "Additional visual annotations",
            font=FONT_CARD_TITLE,
            fill=TEXT_COLOR,
        )
        annotation_description = "; ".join(
            (
                f"Region {item['source_region_id']} — "
                f"{item['question_number']} — {item['role']}"
            )
            for item in annotations_without_crop
        )
        if not annotation_description:
            annotation_description = "None"
        draw_wrapped(
            draw,
            (
                f"{len(annotations_without_crop)} association(s) "
                f"without standalone crop: {annotation_description}"
            ),
            MARGIN,
            footer_y + 32,
            FONT_BODY,
            canvas_width - MARGIN * 2,
            max_lines=2,
            line_height=22,
        )
        # Save outputs.
        OUTPUT_IMAGE.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(
            OUTPUT_IMAGE,
            format="PNG",
            optimize=True,
        )
        report = {
            "document_id": DOCUMENT_ID,
            "source_processing_run_id": SOURCE_RUN_ID,
            "question_extraction_run_id": QUESTION_RUN_ID,
            "crop_count": len(crops),
            "association_count": len(association_rows),
            "annotations_without_crops": annotations_without_crop,
            "missing_crop_ids": missing_crop_files,
            "missing_page_images": sorted(set(missing_page_files)),
            "crops": metadata,
            "contact_sheet": str(OUTPUT_IMAGE),
        }
        OUTPUT_JSON.write_text(
            json.dumps(report, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print("\n" + "=" * 65)
        print("CONTACT SHEET CREATED")
        print("Crops:", len(crops))
        print("Associations:", len(association_rows))
        print("Annotations without crops:", len(annotations_without_crop))
        print("Missing crop files:", missing_crop_files)
        print("Missing page images:", sorted(set(missing_page_files)))
        print("PNG:", OUTPUT_IMAGE)
        print("JSON:", OUTPUT_JSON)
        if missing_crop_files:
            print("\nWARNING: Some crop images could not be loaded.")
        else:
            print("\nAll crop images loaded successfully.")
    finally:
        session.close()
if __name__ == "__main__":
    main()
