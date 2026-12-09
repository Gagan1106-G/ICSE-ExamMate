import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
proposal_path = Path("scripts/document_7_visual_table_proposal_v1.json")
proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
# Correct the Q10(ii) table: its header was duplicated as a data row.
for table in proposal["tables"]:
    if table["table_id"] == "doc7_q10ii_family_probability":
        table["columns"] = [
            "Number of girl children", "2", "1", "0", "Total"
        ]
        table["rows"] = [
            ["Number of families", "95", "165", "40", "300"]
        ]
# Validate all three reconstructed tables.
for table in proposal["tables"]:
    if table["table_id"] == "doc7_q6ii_frequency":
        total = sum(int(row[1]) for row in table["rows"])
        assert total == 100, f"Q6(ii) frequency total incorrect: {total}"
    elif table["table_id"] == "doc7_q7ii_weight_distribution":
        total = sum(int(row[1]) for row in table["rows"])
        assert total == 100, f"Q7(ii) student total incorrect: {total}"
    elif table["table_id"] == "doc7_q10ii_family_probability":
        assert len(table["rows"]) == 1, "Q10(ii) duplicate table header remains."
        row = table["rows"][0]
        category_total = sum(int(value) for value in row[1:4])
        declared_total = int(row[4])
        assert category_total == 300, f"Q10(ii) category total incorrect: {category_total}"
        assert declared_total == category_total, "Q10(ii) declared total does not match category total."
# Verify all generated image crops and prepare a labelled contact sheet.
crop_dir = Path("scripts/document_7_visual_crops_v1")
crop_audit = []
tile_width = 390
tile_height = 275
columns = 3
rows = (len(proposal["associations"]) + columns - 1) // columns
sheet = Image.new(
    "RGB",
    (columns * tile_width, rows * tile_height),
    "white",
)
draw = ImageDraw.Draw(sheet)
for index, item in enumerate(proposal["associations"]):
    crop_path = Path(item["crop_path"])
    if not crop_path.exists():
        raise SystemExit(f"Missing crop: {crop_path}")
    file_size = crop_path.stat().st_size
    if file_size == 0:
        raise SystemExit(f"Empty crop: {crop_path}")
    with Image.open(crop_path) as source:
        source.load()
        width, height = source.size
        thumbnail = ImageOps.contain(
            source.convert("RGB"),
            (tile_width - 30, tile_height - 65),
        )
    col = index % columns
    row = index // columns
    x = col * tile_width
    y = row * tile_height
    draw.text(
        (x + 10, y + 8),
        f"{item['question_number']} | Region {item['region_id']}",
        fill="black",
    )
    draw.text(
        (x + 10, y + 27),
        item["role"],
        fill="black",
    )
    image_x = x + (tile_width - thumbnail.width) // 2
    image_y = y + 55
    sheet.paste(thumbnail, (image_x, image_y))
    crop_audit.append({
        "region_id": item["region_id"],
        "question_number": item["question_number"],
        "path": str(crop_path.resolve()),
        "width": width,
        "height": height,
        "file_size_bytes": file_size,
        "exists": True,
    })
sheet_path = crop_dir / "contact_sheet_v1.png"
sheet.save(sheet_path)
proposal["proposal_version"] = "visual-table-association-v2"
proposal["crop_audit"] = crop_audit
proposal["table_validation"] = {
    "6(ii)_frequency_total": 100,
    "7(ii)_student_total": 100,
    "10(ii)_family_total": 300,
    "all_checks_passed": True,
}
proposal["database_modified"] = False
output = Path("scripts/document_7_visual_table_proposal_v2.json")
output.write_text(
    json.dumps(proposal, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print("\nPROPOSAL V2 VALIDATION")
print("=" * 70)
print("Visual associations:", len(proposal["associations"]))
print("Crop files verified:", len(crop_audit))
print("Structured tables:", len(proposal["tables"]))
for table in proposal["tables"]:
    print(f"\n{table['question_number']}")
    print("Columns:", table["columns"])
    for row in table["rows"]:
        print(" ", row)
print("\nAll table totals validated.")
print("Contact sheet:", sheet_path.resolve())
print("Proposal JSON:", output.resolve())
print("Database modified: NO")

