import json
from pathlib import Path
from collections import Counter
base = Path("scripts")
v5 = json.loads(
    (base / "question_extraction_v5_document_7_preview.json").read_text(encoding="utf-8")
)
v6 = json.loads(
    (base / "question_extraction_v6_document_7_preview.json").read_text(encoding="utf-8")
)
old = v5["questions"]
new = v6["questions"]
old_map = {q["question_number"]: q for q in old}
new_map = {q["question_number"]: q for q in new}
print("\nV5 vs V6 DIFFERENTIAL AUDIT")
print("=" * 75)
print("V5 records:", len(old))
print("V6 records:", len(new))
print("Question order identical:",
      [q["question_number"] for q in old] ==
      [q["question_number"] for q in new])
missing = sorted(set(old_map) - set(new_map))
added = sorted(set(new_map) - set(old_map))
print("Missing from V6:", missing)
print("New in V6:", added)
expected_changes = {
    "4(iii)": ("other", "geometry"),
    "9(ii)": ("other", "graph"),
    "10(i)": ("other", "algebra"),
}
type_changes = []
confidence_changes = []
content_differences = []
for number in sorted(set(old_map) & set(new_map)):
    a = old_map[number]
    b = new_map[number]
    if a.get("question_type") != b.get("question_type"):
        type_changes.append((
            number,
            a.get("question_type"),
            b.get("question_type")
        ))
    if a.get("confidence") != b.get("confidence"):
        confidence_changes.append((
            number,
            a.get("confidence"),
            b.get("confidence")
        ))
    for key in set(a) | set(b):
        if key in ("question_type", "confidence"):
            continue
        if a.get(key) != b.get(key):
            content_differences.append((number, key, a.get(key), b.get(key)))
print("\nTYPE CHANGES")
for item in type_changes:
    print(" ", item)
print("\nCONFIDENCE CHANGES")
for item in confidence_changes:
    print(" ", item)
print("\nOTHER FIELD DIFFERENCES")
for item in content_differences:
    print(" ", item)
unexpected_types = []
for number, old_type, new_type in type_changes:
    if expected_changes.get(number) != (old_type, new_type):
        unexpected_types.append((number, old_type, new_type))
print("\nSTRUCTURAL CHECKS")
print("Question text/page/marks/parent differences:", len(content_differences))
print("Unexpected classification changes:", unexpected_types)
# Only nested letter/Roman children need an existing extracted parent.
nested_missing = []
for q in new:
    number = q["question_number"]
    parent = q.get("parent_question_number")
    if number.count("(") >= 2 and parent not in new_map:
        nested_missing.append((number, parent))
print("Missing nested parents:", nested_missing)
print("\nCOUNTS")
print("Records with marks:", sum(q.get("marks") is not None for q in new))
print("MCQs:", sum(q.get("question_type") == "mcq" for q in new))
print("Other classifications:", sum(q.get("question_type") == "other" for q in new))
print("V6 type distribution:", dict(sorted(Counter(q.get("question_type") for q in new).items())))
print("\nAUDIT RESULT")
if (
    not missing
    and not added
    and not content_differences
    and not unexpected_types
    and not nested_missing
    and set((n, a, b) for n, a, b in type_changes) ==
        set((n, a, b) for n, (a, b) in expected_changes.items())
):
    print("PASS: V6 changes only the three intended classifications.")
else:
    print("REVIEW REQUIRED: differences found.")
