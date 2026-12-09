import json
from pathlib import Path
from collections import Counter
path = Path("scripts/question_extraction_v5_document_7_preview.json")
data = json.loads(path.read_text(encoding="utf-8"))
questions = data["questions"]
print("\nV5 STRUCTURAL AUDIT")
print("=" * 75)
print("Total records:", len(questions))
print("\n1. RECORDS WITH MARKS")
print("-" * 75)
for q in questions:
    if q.get("marks") is not None:
        print(
            f'{q.get("question_number"):12} '
            f'marks={q.get("marks")} '
            f'page={q.get("page_number")}'
        )
print("\n2. REMAINING 'OTHER' CLASSIFICATIONS")
print("-" * 75)
for q in questions:
    if q.get("question_type") == "other":
        print(f'\n{q.get("question_number")}:')
        print(q.get("question_text", ""))
print("\n3. PARENT-CHILD RELATIONSHIPS")
print("-" * 75)
numbers = {q.get("question_number") for q in questions}
missing_parents = []
for q in questions:
    parent = q.get("parent_question_number")
    if parent and parent not in numbers:
        missing_parents.append((q.get("question_number"), parent))
print("Children with missing parents:", len(missing_parents))
for child, parent in missing_parents:
    print(f"  {child} -> missing {parent}")
print("\n4. QUESTION TEXT LENGTHS")
print("-" * 75)
short_records = []
for q in questions:
    text = q.get("question_text", "").strip()
    if len(text) < 12:
        short_records.append((q.get("question_number"), text))
print("Very short records:", len(short_records))
for number, text in short_records:
    print(f"  {number}: {text!r}")
print("\n5. MCQ OPTION COUNTS")
print("-" * 75)
for q in questions:
    if q.get("question_type") == "mcq":
        text = q.get("question_text", "")
        options = sum(
            text.count(f"({letter})")
            for letter in "abcd"
        )
        print(f'{q.get("question_number")}: {options} option labels')
print("\n6. TYPE DISTRIBUTION")
print("-" * 75)
for kind, count in sorted(
    Counter(q.get("question_type") for q in questions).items()
):
    print(f"{kind:20} {count}")
print("\nAUDIT COMPLETE — PREVIEW JSON ONLY")
