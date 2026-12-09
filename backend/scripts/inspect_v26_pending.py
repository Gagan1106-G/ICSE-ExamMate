import json
from pathlib import Path
path = Path("scripts/question_extraction_v26_document_5_preview.json")
data = json.loads(path.read_text(encoding="utf-8"))
questions = data["questions"]
print("QUESTIONS 6–7: FULL TEXT")
print("=" * 75)
for q in questions:
    number = q.get("question_number", "")
    if number.startswith(("6", "7")):
        print("\nQuestion:", number)
        print("Page:", q.get("page_number"))
        print("Parent:", q.get("parent_question_number"))
        print("Text:", q.get("question_text", ""))
print("\nUNMATCHED VISUAL ASSETS")
print("=" * 75)
for asset in data["unmatched_visual_assets"]:
    print(asset)
