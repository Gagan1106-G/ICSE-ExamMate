import json
from pathlib import Path
path = Path("scripts/question_extraction_v22_document_5_preview.json")
data = json.loads(path.read_text(encoding="utf-8"))
records = data if isinstance(data, list) else data.get("questions", [])
print("\nCOMPLETE QUESTION HIERARCHY")
print("=" * 90)
for q in records:
    number = q.get("question_number", "?")
    parent = q.get("parent_question_number")
    subpart = q.get("subpart")
    text = " ".join(q.get("question_text", "").split())
    print(f"\n{number} | parent={parent} | subpart={subpart}")
    print(f"  {text[:350]}")
    options = q.get("options", [])
    if options:
        for option in options:
            print(f"    {option}")
print(f"\nTOTAL DISPLAYED: {len(records)}")
