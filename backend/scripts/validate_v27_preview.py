import json
from pathlib import Path
path = Path("scripts/question_extraction_v27_document_5_preview.json")
data = json.loads(path.read_text(encoding="utf-8"))
questions = data["questions"]
unmatched = data["unmatched_visual_assets"]
print("\nV2.7 VALIDATION")
print("=" * 55)
print("Question records:", len(questions))
print("Questions with tables:", sum(bool(q.get("table_data")) for q in questions))
for q in questions:
    for diagram in q.get("visual_assets", []):
        print("Diagram:", diagram.get("visual_region_id"), "->", q["question_number"])
print("\nUnmatched assets:")
for asset in unmatched:
    print(asset["visual_region_id"], "| page", asset["page_number"])
assert len(questions) == 75
assert sum(bool(q.get("table_data")) for q in questions) == 4
assert 691 in [a["visual_region_id"] for a in unmatched]
print("\nBASIC VALIDATION PASSED")
print("Database was not modified by this preview validation.")
