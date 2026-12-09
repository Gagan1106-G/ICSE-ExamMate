import json
import math
from pathlib import Path
from PIL import Image
report_path = Path("scripts/document_7_visual_association_review_v1.json")
if not report_path.exists():
    raise SystemExit("Visual association review file not found.")
report = json.loads(report_path.read_text(encoding="utf-8"))
visuals = {
    item["visual_region"]["region_id"]: item
    for item in report["visual_candidates"]
}
table_pages = {
    item["page_number"]: item
    for item in report["table_page_reviews"]
}
# Proposed associations based on page location and nearby question text.
mapping = [
    (1048, "1(vii)", "diagram", "Sphere and hemisphere illustration"),
    (1047, "1(viii)", "diagram", "Cyclic quadrilateral illustration"),
    (1087, "1(xiii)", "diagram", "Right-angled triangle AOB"),
    (1133, "2(iii)", "diagram", "Circle and tangent illustration"),
    (1134, "3(ii)", "diagram", "Eye-drop bottle illustration"),
    (1162, "4(iii)", "diagram", "Similar triangles illustration"),
    (1172, "5(i)", "graph", "Histogram image"),
    (1174, "5(i)", "graph_vector_component", "Vector component of histogram"),
    (1206, "6(ii)", "table_grid_component", "Frequency-table grid"),
    (1231, "7(i)", "diagram", "Flagpole illustration"),
    (1232, "7(ii)", "table_grid_component", "Weight-distribution table grid"),
    (1267, "9(ii)", "graph", "Coordinate graph"),
    (1286, "9(iii)", "diagram", "Composite solid illustration"),
    (1301, "10(ii)", "table_grid_component", "Probability-table grid"),
    (1300, "10(iii)", "diagram", "Circle geometry illustration"),
]
output_dir = Path("scripts/document_7_visual_crops_v1")
output_dir.mkdir(parents=True, exist_ok=True)
def find_question(visual, number):
    for question in visual["same_page_questions"]:
        if question["question_number"] == number:
            return question
    return None
def make_crop(visual, region_id):
    region = visual["visual_region"]
    asset = visual["page_asset"]
    if not asset:
        raise ValueError(f"Region {region_id}: page asset unavailable.")
    source_path = Path(asset["file_path"])
    if not source_path.exists():
        raise FileNotFoundError(source_path)
    x0, y0, x1, y1 = region["bbox"]
    page_width, page_height = region["page_size"]
    with Image.open(source_path) as page:
        scale_x = page.width / page_width
        scale_y = page.height / page_height
        padding = 10.0
        left = max(0, math.floor((x0 - padding) * scale_x))
        top = max(0, math.floor((y0 - padding) * scale_y))
        right = min(page.width, math.ceil((x1 + padding) * scale_x))
        bottom = min(page.height, math.ceil((y1 + padding) * scale_y))
        if right <= left or bottom <= top:
            raise ValueError(f"Region {region_id}: invalid crop bounds.")
        crop = page.crop((left, top, right, bottom))
        filename = (
            f"page_{region['page_number']:02d}"
            f"_region_{region_id}.png"
        )
        destination = output_dir / filename
        crop.save(destination, format="PNG")
    return {
        "crop_path": str(destination.resolve()),
        "crop_width": crop.width,
        "crop_height": crop.height,
    }
associations = []
errors = []
for region_id, question_number, role, description in mapping:
    visual = visuals.get(region_id)
    if visual is None:
        errors.append(f"Visual region {region_id} not found.")
        continue
    question = find_question(visual, question_number)
    if question is None:
        errors.append(
            f"Question {question_number} not found on region {region_id}'s page."
        )
        continue
    try:
        crop_info = make_crop(visual, region_id)
    except Exception as exc:
        crop_info = {"crop_error": str(exc)}
    associations.append({
        "region_id": region_id,
        "page_number": visual["visual_region"]["page_number"],
        "question_id": question["question_id"],
        "question_number": question_number,
        "role": role,
        "description": description,
        "source_type": visual["visual_region"]["source_type"],
        "visual_asset_id": visual["visual_region"]["visual_asset_id"],
        "source_bbox": visual["visual_region"]["bbox"],
        "page_size": visual["visual_region"]["page_size"],
        **crop_info,
        "review_status": "proposed_not_yet_approved",
    })
# Reconstruct the three tables, preserving source-region provenance.
table_specs = [
    {
        "table_id": "doc7_q6ii_frequency",
        "page_number": 11,
        "question_number": "6(ii)",
        "method": "step_deviation",
        "context": "Assumed mean = 28",
        "source_region_ids": list(range(1193, 1200)) + [1206],
        "columns": ["Class interval", "Frequency"],
        "rows": [
            ["0–8", "10"],
            ["8–16", "20"],
            ["16–24", "14"],
            ["24–32", "16"],
            ["32–40", "18"],
            ["40–48", "22"],
        ],
        "validation": {
            "frequency_total": 100,
        },
    },
    {
        "table_id": "doc7_q7ii_weight_distribution",
        "page_number": 12,
        "question_number": "7(ii)",
        "source_region_ids": list(range(1217, 1226)) + [1232],
        "columns": ["Weight (kg)", "Number of students"],
        "rows": [
            ["35–40", "4"],
            ["40–45", "6"],
            ["45–50", "10"],
            ["50–55", "24"],
            ["55–60", "26"],
            ["60–65", "17"],
            ["65–70", "8"],
            ["70–75", "5"],
        ],
        "validation": {
            "student_total": 100,
        },
    },
    {
        "table_id": "doc7_q10ii_family_probability",
        "page_number": 16,
        "question_number": "10(ii)",
        "source_region_ids": [1290, 1291, 1301],
        "columns": [
            "Measure",
            "2",
            "1",
            "0",
            "Total",
        ],
        "rows": [
            ["Number of girl children", "2", "1", "0", "Total"],
            ["Number of families", "95", "165", "40", "300"],
        ],
        "validation": {
            "family_total": 300,
            "sum_of_category_counts": 300,
        },
    },
]
tables = []
for spec in table_specs:
    page = table_pages.get(spec["page_number"])
    if page is None:
        errors.append(f"Table page {spec['page_number']} not found.")
        continue
    questions = {
        q["question_number"]: q
        for q in page["questions"]
    }
    question = questions.get(spec["question_number"])
    if question is None:
        errors.append(
            f"Table question {spec['question_number']} not found."
        )
        continue
    available_region_ids = {
        r["region_id"] for r in page["text_regions"]
    }
    available_region_ids.update(
        item["visual_region"]["region_id"]
        for item in report["visual_candidates"]
        if item["visual_region"]["page_number"] == spec["page_number"]
    )
    missing = [
        region_id for region_id in spec["source_region_ids"]
        if region_id not in available_region_ids
    ]
    if missing:
        errors.append(
            f"{spec['table_id']}: missing source regions {missing}"
        )
        continue
    tables.append({
        **spec,
        "question_id": question["question_id"],
        "review_status": "proposed_not_yet_approved",
    })
proposal = {
    "document_id": 7,
    "source_processing_run_id": 7,
    "question_extraction_run_id": 10,
    "proposal_version": "visual-table-association-v1",
    "associations": associations,
    "tables": tables,
    "excluded_regions": [
        {
            "region_id": 987,
            "page_number": 1,
            "reason": "Whole-page layout decoration, not a question illustration.",
        }
    ],
    "errors": errors,
    "database_modified": False,
}
destination = Path(
    "scripts/document_7_visual_table_proposal_v1.json"
)
destination.write_text(
    json.dumps(proposal, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print("\nVISUAL AND TABLE PROPOSAL")
print("=" * 75)
print("Proposed visual associations:", len(associations))
print("Structured table candidates:", len(tables))
print("Image crops directory:", output_dir.resolve())
for item in associations:
    print(
        f"Page {item['page_number']:2} | "
        f"Region {item['region_id']} | "
        f"{item['question_number']:8} | "
        f"{item['role']}"
    )
    if item.get("crop_error"):
        print("  CROP ERROR:", item["crop_error"])
    else:
        print("  Crop:", item["crop_path"])
for table in tables:
    print(
        f"\n{table['table_id']} -> {table['question_number']}"
    )
    print("  Columns:", table["columns"])
    for row in table["rows"]:
        print(" ", row)
    print("  Source regions:", table["source_region_ids"])
if errors:
    print("\nREVIEW ERRORS")
    for error in errors:
        print(" ", error)
print("\nProposal JSON:", destination.resolve())
print("Database modified: NO")
