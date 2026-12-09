import json
from pathlib import Path
from copy import deepcopy
questions_path = Path("scripts/question_extraction_v24_document_5_preview.json")
tables_path = Path("scripts/question_table_data_v1.json")
output_path = Path("scripts/question_extraction_v25_document_5_preview.json")
questions = json.loads(questions_path.read_text(encoding="utf-8"))
table_data = json.loads(tables_path.read_text(encoding="utf-8"))
questions = deepcopy(questions)
question_map = {
    q["question_number"]: q
    for q in questions
}
print("BUILDING ENRICHED QUESTION PREVIEW")
print("=" * 60)
for table in table_data["tables"]:
    number = table["question_number"]
    if number not in question_map:
        raise ValueError(f"Question {number} not found in V2.4.")
    question = question_map[number]
    question["table_data"] = {
        "table_type": table["table_type"],
        "headers": table["headers"],
        "rows": table["rows"],
        "source": {
            "document_id": table_data["document_id"],
            "page_number": table["page_number"],
            "visual_region_id": table["visual_region_id"]
        }
    }
    if "frequency_total" in table:
        question["table_data"]["frequency_total"] = table["frequency_total"]
    print(
        f'{number}: linked region {table["visual_region_id"]} '
        f'| {len(table["rows"])} rows'
    )
# Final integrity checks
linked = [
    q for q in questions
    if "table_data" in q
]
if len(linked) != 4:
    raise ValueError(f"Expected 4 linked tables, found {len(linked)}.")
output_path.write_text(
    json.dumps(questions, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
print("\nENRICHED PREVIEW VALIDATION PASSED")
print("Question records:", len(questions))
print("Questions with linked tables:", len(linked))
print("Separate table sidecar preserved:", tables_path.exists())
print("Saved:", output_path)
print("DATABASE UNCHANGED")
