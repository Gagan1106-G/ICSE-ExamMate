import sys
import importlib
import math
from pathlib import Path
from textwrap import wrap
sys.path.insert(0, str(Path.cwd()))
# Register all required SQLAlchemy models.
MODULES = [
    "app.models.student",
    "app.models.document",
    "app.models.document_processing_run",
    "app.models.document_visual_asset",
    "app.models.document_region",
    "app.models.extracted_question",
    "app.models.document_visual_crop",
    "app.models.document_question_visual",
    "app.models.document_extracted_table",
    "app.models.document_table_cell",
]
for module in MODULES:
    importlib.import_module(module)
from sqlalchemy import select
from PIL import Image, ImageDraw, ImageFont
from app.database.connection import Base, SessionLocal
ROOT = Path.cwd()
OUT = ROOT / "scripts" / "document_7_association_table_reviews"
OUT.mkdir(parents=True, exist_ok=True)
def get_table(name):
    table = Base.metadata.tables.get(name)
    if table is None:
        raise RuntimeError(f"Required table is not registered: {name}")
    return table
T = {
    name: get_table(name)
    for name in [
        "document_question_visuals",
        "document_visual_crops",
        "document_regions",
        "document_visual_assets",
        "extracted_questions",
        "document_extracted_tables",
        "document_table_cells",
    ]
}
def fetch_all(db, table_name, condition=None):
    statement = select(T[table_name])
    if condition is not None:
        statement = statement.where(condition)
    return [
        dict(row)
        for row in db.execute(statement).mappings().all()
    ]
def fetch_id(db, table_name, item_id):
    row = db.execute(
        select(T[table_name]).where(T[table_name].c.id == item_id)
    ).mappings().first()
    return dict(row) if row else None
def fetch_ids(db, table_name, ids):
    ids = list(set(i for i in ids if i is not None))
    if not ids:
        return []
    return fetch_all(
        db, table_name, T[table_name].c.id.in_(ids)
    )
def resolve_path(value):
    p = Path(value)
    if not p.is_absolute():
        p = ROOT / p
    return p.resolve()
def open_rgb(path):
    path = resolve_path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    with Image.open(path) as im:
        return im.convert("RGB")
def get_font(size, bold=False):
    filename = "arialbd.ttf" if bold else "arial.ttf"
    path = Path(r"C:\Windows\Fonts") / filename
    if path.is_file():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()
FONT = {
    "title": get_font(25, True),
    "heading": get_font(19, True),
    "body": get_font(15),
    "small": get_font(12),
    "tiny": get_font(10),
}
def field(row, names, default=None):
    if not row:
        return default
    for name in names:
        value = row.get(name)
        if value is not None and str(value).strip():
            return value
    return default
def question_details(question):
    label = field(
        question,
        [
            "question_number", "question_label", "display_number",
            "label", "subpart_label", "subpart", "number",
        ],
        "Not available",
    )
    qtype = field(
        question,
        ["question_type", "type", "response_type"],
        "Not specified",
    )
    text = field(
        question,
        [
            "question_text", "text", "raw_text", "content",
            "extracted_text", "prompt",
        ],
        "",
    )
    return str(label), str(qtype), str(text)
def fit_image(image, size):
    image = image.copy()
    image.thumbnail(size, Image.Resampling.LANCZOS)
    return image
def page_region_crop(page, region, padding=10):
    pw = float(region["page_width"])
    ph = float(region["page_height"])
    sx, sy = page.width / pw, page.height / ph
    x0 = max(0, float(region["x0"]) - padding)
    y0 = max(0, float(region["y0"]) - padding)
    x1 = min(pw, float(region["x1"]) + padding)
    y1 = min(ph, float(region["y1"]) + padding)
    return page.crop((
        max(0, math.floor(x0 * sx)),
        max(0, math.floor(y0 * sy)),
        min(page.width, math.ceil(x1 * sx)),
        min(page.height, math.ceil(y1 * sy)),
    ))
def draw_lines(draw, text, xy, max_chars, font, fill, max_lines=3):
    lines = wrap(str(text or ""), width=max_chars)
    if not lines:
        lines = [""]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(" .,") + "..."
    x, y = xy
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += font.size + 4
    return y
def draw_source_page(
    sheet, page, region, x, y, max_size,
    label=None, other_regions=None,
):
    thumb = fit_image(page, max_size)
    sheet.paste(thumb, (x, y))
    draw = ImageDraw.Draw(sheet)
    sx = thumb.width / float(region["page_width"])
    sy = thumb.height / float(region["page_height"])
    if other_regions:
        for other in other_regions:
            if other["id"] == region["id"]:
                continue
            box = (
                x + float(other["x0"]) * sx,
                y + float(other["y0"]) * sy,
                x + float(other["x1"]) * sx,
                y + float(other["y1"]) * sy,
            )
            draw.rectangle(box, outline=(235, 155, 45), width=2)
    box = (
        x + float(region["x0"]) * sx,
        y + float(region["y0"]) * sy,
        x + float(region["x1"]) * sx,
        y + float(region["y1"]) * sy,
    )
    draw.rectangle(box, outline=(215, 45, 45), width=3)
    if label:
        draw.text(
            (x + 3, y + 3), str(label),
            font=FONT["tiny"], fill=(215, 45, 45),
        )
    return thumb
def make_association_sheets(db):
    associations = fetch_all(
        db,
        "document_question_visuals",
        T["document_question_visuals"].c.document_id == 7,
    )
    associations.sort(key=lambda r: r["id"])
    if len(associations) != 15:
        raise RuntimeError(
            f"Expected 15 associations, found {len(associations)}."
        )
    print("\nASSOCIATION REVIEW")
    print("=" * 65)
    for batch_number in range(3):
        batch = associations[
            batch_number * 5:(batch_number + 1) * 5
        ]
        card_w, card_h = 1050, 480
        cols, gap, margin = 2, 16, 20
        rows = math.ceil(len(batch) / cols)
        header_h = 85
        width = margin * 2 + cols * card_w + gap
        height = header_h + margin * 2 + rows * card_h + (rows - 1) * gap
        sheet = Image.new(
            "RGB", (width, height), (241, 243, 247)
        )
        draw = ImageDraw.Draw(sheet)
        draw.text(
            (margin, 15),
            f"DOCUMENT 7 — ASSOCIATION REVIEW BATCH {batch_number + 1}",
            font=FONT["title"], fill=(30, 38, 52),
        )
        draw.text(
            (margin, 52),
            "Red box = associated source region. "
            "Review question-to-visual linkage.",
            font=FONT["body"], fill=(85, 90, 100),
        )
        for index, association in enumerate(batch):
            aid = association["id"]
            region = fetch_id(
                db, "document_regions", association["source_region_id"]
            )
            question = fetch_id(
                db, "extracted_questions",
                association["extracted_question_id"],
            )
            crop = (
                fetch_id(
                    db, "document_visual_crops",
                    association["visual_crop_id"],
                )
                if association["visual_crop_id"] is not None
                else None
            )
            if region is None or question is None:
                raise RuntimeError(
                    f"Missing question or region for association {aid}."
                )
            asset_id = region.get("visual_asset_id")
            if asset_id is None and crop:
                asset_id = crop.get("source_visual_asset_id")
            asset = fetch_id(
                db, "document_visual_assets", asset_id
            )
            if asset is None:
                raise RuntimeError(
                    f"Missing page asset for association {aid}."
                )
            if (
                region["document_id"] != 7
                or asset["document_id"] != 7
                or region["page_number"] != association["page_number"]
                or asset["page_number"] != association["page_number"]
            ):
                raise RuntimeError(
                    f"Page/source mismatch for association {aid}."
                )
            page = open_rgb(asset["file_path"])
            if crop:
                crop_preview = open_rgb(crop["file_path"])
                crop_description = (
                    f"Stored crop #{crop['id']} — "
                    f"{crop_preview.width} x {crop_preview.height}"
                )
            else:
                # Q5(i) graph_annotation has no standalone crop.
                crop_preview = page_region_crop(page, region)
                crop_description = (
                    "Temporary source-region context view — "
                    "no standalone crop is stored"
                )
            qlabel, qtype, qtext = question_details(question)
            col, row = index % cols, index // cols
            x = margin + col * (card_w + gap)
            y = header_h + margin + row * (card_h + gap)
            draw.rounded_rectangle(
                (x, y, x + card_w, y + card_h),
                radius=10,
                fill=(255, 255, 255),
                outline=(195, 202, 214),
                width=2,
            )
            draw.text(
                (x + 16, y + 12),
                f"ASSOCIATION #{aid}  |  Q{qlabel}",
                font=FONT["heading"], fill=(30, 75, 140),
            )
            metadata = (
                f"Page {association['page_number']} | "
                f"Question ID {association['extracted_question_id']} | "
                f"Region {association['source_region_id']}"
            )
            draw.text(
                (x + 16, y + 43),
                metadata, font=FONT["body"], fill=(65, 70, 80),
            )
            metadata2 = (
                f"Role: {association['role']} | "
                f"Crop ID: {association['visual_crop_id']} | "
                f"Association: {association['review_status']}"
            )
            draw.text(
                (x + 16, y + 66),
                metadata2, font=FONT["small"], fill=(90, 95, 105),
            )
            page_thumb = fit_image(page, (175, 280))
            page_x = x + 15 + (175 - page_thumb.width) // 2
            page_y = y + 105 + (280 - page_thumb.height) // 2
            # Draw source region on the source-page thumbnail.
            draw_source_page(
                sheet, page, region,
                page_x, page_y, (175, 280),
                label=f"R{region['id']}",
            )
            preview = fit_image(crop_preview, (820, 280))
            preview_x = x + 210 + (820 - preview.width) // 2
            preview_y = y + 105 + (280 - preview.height) // 2
            sheet.paste(preview, (preview_x, preview_y))
            draw.rectangle(
                (x + 205, y + 100, x + 1035, y + 390),
                outline=(215, 220, 228), width=2,
            )
            draw.text(
                (x + 215, y + 393),
                crop_description[:105],
                font=FONT["small"], fill=(75, 80, 90),
            )
            draw.text(
                (x + 215, y + 415),
                f"Question type: {qtype}",
                font=FONT["small"], fill=(75, 80, 90),
            )
            draw_lines(
                draw,
                "Question: " + qtext[:220],
                (x + 215, y + 438),
                118, FONT["tiny"], (90, 90, 100), 2,
            )
            print(
                f"Association #{aid}: Q{qlabel}, "
                f"region={region['id']}, role={association['role']}, "
                f"crop={association['visual_crop_id']}"
            )
        output = OUT / (
            f"document_7_association_review_batch_{batch_number + 1}.png"
        )
        sheet.save(output)
        print("Created:", output)
def make_table_review(db):
    tables = fetch_all(
        db,
        "document_extracted_tables",
        T["document_extracted_tables"].c.document_id == 7,
    )
    tables.sort(key=lambda r: r["id"])
    if len(tables) != 3:
        raise RuntimeError(
            f"Expected 3 extracted tables, found {len(tables)}."
        )
    cells_all = fetch_all(db, "document_table_cells")
    associations = fetch_all(
        db,
        "document_question_visuals",
        T["document_question_visuals"].c.document_id == 7,
    )
    card_w, card_h = 1900, 625
    margin, gap, header_h = 20, 18, 85
    width = margin * 2 + card_w
    height = header_h + margin * 2 + 3 * card_h + 2 * gap
    sheet = Image.new(
        "RGB", (width, height), (241, 243, 247)
    )
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (margin, 15),
        "DOCUMENT 7 — STRUCTURED TABLE REVIEW",
        font=FONT["title"], fill=(30, 38, 52),
    )
    draw.text(
        (margin, 52),
        "Source page, visual region, extracted cell values and "
        "cell-level source-region IDs.",
        font=FONT["body"], fill=(85, 90, 100),
    )
    for index, table_record in enumerate(tables):
        tid = table_record["id"]
        x = margin
        y = header_h + margin + index * (card_h + gap)
        table_cells = [
            c for c in cells_all
            if c["extracted_table_id"] == tid
        ]
        table_cells.sort(
            key=lambda c: (c["row_index"], c["column_index"])
        )
        if len(table_cells) != (
            table_record["row_count"] * table_record["column_count"]
        ):
            raise RuntimeError(
                f"Table #{tid} cell count mismatch."
            )
        qid = table_record["extracted_question_id"]
        question = fetch_id(db, "extracted_questions", qid)
        qlabel, qtype, qtext = question_details(question)
        region_ids = table_record["source_region_ids"]
        region_map = {
            r["id"]: r
            for r in fetch_ids(db, "document_regions", region_ids)
        }
        grid_association = next(
            (
                a for a in associations
                if a["extracted_question_id"] == qid
                and a["role"] == "table_grid_component"
            ),
            None,
        )
        if grid_association is None:
            raise RuntimeError(
                f"No table-grid association found for table #{tid}."
            )
        grid_region = region_map.get(
            grid_association["source_region_id"]
        )
        if grid_region is None:
            raise RuntimeError(
                f"Grid region missing for table #{tid}."
            )
        asset = fetch_id(
            db,
            "document_visual_assets",
            grid_region["visual_asset_id"],
        )
        if asset is None or asset["page_number"] != table_record["page_number"]:
            raise RuntimeError(
                f"Source page asset mismatch for table #{tid}."
            )
        page = open_rgb(asset["file_path"])
        draw.rounded_rectangle(
            (x, y, x + card_w, y + card_h),
            radius=10,
            fill=(255, 255, 255),
            outline=(195, 202, 214),
            width=2,
        )
        heading = (
            f"TABLE #{tid} — Q{qlabel} — "
            f"{table_record['table_key']}"
        )
        draw.text(
            (x + 16, y + 12),
            heading, font=FONT["heading"], fill=(30, 75, 140),
        )
        draw.text(
            (x + 16, y + 43),
            f"Page {table_record['page_number']} | "
            f"Type: {table_record['table_type']} | "
            f"Shape: {table_record['row_count']} x "
            f"{table_record['column_count']} | "
            f"Status: {table_record['review_status']}",
            font=FONT["body"], fill=(65, 70, 80),
        )
        if table_record.get("title"):
            draw.text(
                (x + 16, y + 66),
                f"Table note: {table_record['title']}",
                font=FONT["small"], fill=(80, 85, 95),
            )
        # Source page with all cited regions outlined.
        page_thumb = fit_image(page, (255, 445))
        page_x = x + 18 + (255 - page_thumb.width) // 2
        page_y = y + 115 + (445 - page_thumb.height) // 2
        sx = page_thumb.width / float(grid_region["page_width"])
        sy = page_thumb.height / float(grid_region["page_height"])
        sheet.paste(page_thumb, (page_x, page_y))
        page_draw = ImageDraw.Draw(sheet)
        for rid in region_ids:
            region = region_map.get(rid)
            if region is None:
                continue
            box = (
                page_x + float(region["x0"]) * sx,
                page_y + float(region["y0"]) * sy,
                page_x + float(region["x1"]) * sx,
                page_y + float(region["y1"]) * sy,
            )
            is_grid = rid == grid_region["id"]
            color = (215, 45, 45) if is_grid else (235, 150, 40)
            page_draw.rectangle(box, outline=color, width=3 if is_grid else 2)
            page_draw.text(
                (box[0], max(page_y, box[1] - 12)),
                str(rid), font=FONT["tiny"], fill=color,
            )
        # Render structured table with cell provenance under each value.
        table_x = x + 300
        table_y = y + 155
        table_w = 835
        nrows = table_record["row_count"]
        ncols = table_record["column_count"]
        row_h = min(48, max(40, 425 // nrows))
        col_w = table_w / ncols
        cells_by_position = {
            (c["row_index"], c["column_index"]): c
            for c in table_cells
        }
        for r in range(nrows):
            for c in range(ncols):
                cell = cells_by_position.get((r, c))
                if cell is None:
                    raise RuntimeError(
                        f"Missing table cell at {r},{c} in table #{tid}."
                    )
                left = table_x + c * col_w
                top = table_y + r * row_h
                right = table_x + (c + 1) * col_w
                bottom = top + row_h
                fill_color = (
                    (226, 232, 240)
                    if cell["is_header"]
                    else (250, 251, 253)
                )
                page_draw = ImageDraw.Draw(sheet)
                page_draw.rectangle(
                    (left, top, right, bottom),
                    fill=fill_color,
                    outline=(155, 165, 180),
                    width=1,
                )
                value = str(cell["cell_text"])
                source_ids = ",".join(
                    str(v) for v in cell["source_region_ids"]
                )
                max_chars = max(9, int(col_w / 9))
                lines = wrap(value, width=max_chars) or [""]
                lines = lines[:2]
                line_y = top + 5
                for line in lines:
                    bbox = page_draw.textbbox(
                        (0, 0), line, font=FONT["body"]
                    )
                    line_width = bbox[2] - bbox[0]
                    text_x = left + max(4, (col_w - line_width) / 2)
                    page_draw.text(
                        (text_x, line_y),
                        line,
                        font=FONT["body"],
                        fill=(30, 35, 45),
                    )
                    line_y += 18
                page_draw.text(
                    (left + 4, bottom - 14),
                    f"src: {source_ids}",
                    font=FONT["tiny"],
                    fill=(100, 105, 115),
                )
        # Question and source-region text panel.
        panel_x = x + 1170
        panel_y = y + 115
        draw.text(
            (panel_x, panel_y),
            f"Question ID: {qid} | Type: {qtype}",
            font=FONT["body"], fill=(55, 65, 80),
        )
        draw_lines(
            draw,
            "Question: " + qtext[:260],
            (panel_x, panel_y + 28),
            83, FONT["small"], (70, 75, 85), 3,
        )
        region_y = panel_y + 105
        draw.text(
            (panel_x, region_y),
            "SOURCE REGIONS",
            font=FONT["body"], fill=(30, 75, 140),
        )
        region_y += 25
        for rid in region_ids:
            region = region_map.get(rid)
            if region is None:
                continue
            text = str(region.get("extracted_text") or "").replace(
                "\n", " "
            ).strip()
            if not text:
                text = "(no extracted text)"
            draw_lines(
                draw,
                f"#{rid}: {text[:85]}",
                (panel_x, region_y),
                88, FONT["tiny"], (75, 80, 90), 2,
            )
            region_y += 31
        print(
            f"Table #{tid}: {table_record['table_key']}, "
            f"{len(table_cells)} cells, "
            f"{len(region_ids)} source regions, "
            f"grid region {grid_region['id']}"
        )
    output = OUT / "document_7_structured_table_review.png"
    sheet.save(output)
    print("\nCreated:", output)
def main():
    db = SessionLocal()
    try:
        print("\nDOCUMENT 7 — ASSOCIATION AND TABLE REVIEW SHEETS")
        print("=" * 70)
        print("READ ONLY. No database records or original images will be changed.")
        make_association_sheets(db)
        make_table_review(db)
        print("\nALL REVIEW SHEETS CREATED")
        print("Output folder:", OUT)
    finally:
        db.close()
if __name__ == "__main__":
    main()
