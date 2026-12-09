import json
from pathlib import Path
data = json.loads(
    Path("scripts/question_extraction_v26_document_5_preview.json")
    .read_text(encoding="utf-8")
)
print("QUESTION 9 — FULL TEXT")
print("=" * 70)
for q in data["questions"]:
    if q.get("question_number", "").startswith("9"):
        print(f'\n{q["question_number"]} | Page {q.get("page_number")}')
        print(q.get("question_text", ""))
