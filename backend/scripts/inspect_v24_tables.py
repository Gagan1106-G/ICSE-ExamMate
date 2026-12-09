import json
from pathlib import Path
path = Path("scripts/question_extraction_v24_document_5_preview.json")
records = json.loads(path.read_text(encoding="utf-8"))
for q in records:
    if q.get("question_number") in ["6(i)", "8(i)", "10(ii)"]:
        print("\nQUESTION:", q["question_number"])
        print("PAGE:", q.get("page_number"))
        print("TEXT:", q.get("question_text", ""))
print("\nRelevant visual region IDs for document 5:")
print("Page 8 embedded image: 669")
print("Page 8 vector table: 765")
