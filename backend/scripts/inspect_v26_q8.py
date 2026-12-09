import json
from pathlib import Path
path = Path("scripts/question_extraction_v26_document_5_preview.json")
data = json.loads(path.read_text(encoding="utf-8"))
print("QUESTION 8 — FULL TEXT")
print("=" * 70)
for q in data["questions"]:
    number = q.get("question_number", "")
    if number.startswith("8"):
        print(f'\n{number} | Page {q.get("page_number")}')
        print(q.get("question_text", ""))
print("\nEXISTING REGION 691 LINK")
print("=" * 70)
for q in data["questions"]:
    for visual in q.get("visual_assets", []):
        if visual.get("visual_region_id") == 691:
            print("Currently linked to:", q["question_number"])
