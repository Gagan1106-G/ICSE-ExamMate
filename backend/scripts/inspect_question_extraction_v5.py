from pathlib import Path
import json
source = Path("app/services/question_extractor_v5.py").read_text(encoding="utf-8").splitlines()
print("\n===== V5 CLASSIFICATION FUNCTION =====")
for i, line in enumerate(source):
    if line.startswith("def classify("):
        for row in source[i:i+115]:
            print(row)
        break
data = json.loads(
    Path("scripts/question_extraction_v5_document_7_preview.json")
    .read_text(encoding="utf-8")
)
questions = data["questions"]
print("\n===== PARENT AND CHILD RECORDS =====")
for target in ("4(iii)", "9(ii)", "10(i)"):
    print(f"\n{target}")
    for q in questions:
        if (
            q.get("question_number") == target
            or q.get("parent_question_number") == target
        ):
            print({
                "number": q.get("question_number"),
                "parent": q.get("parent_question_number"),
                "type": q.get("question_type"),
                "marks": q.get("marks"),
                "text": q.get("question_text"),
            })
print("\n===== NESTED PARENT CHECK =====")
numbers = {q.get("question_number") for q in questions}
for q in questions:
    parent = q.get("parent_question_number")
    if parent and "(" in str(q.get("question_number", "")) and parent not in numbers:
        print("Missing nested parent:", q.get("question_number"), "->", parent)
