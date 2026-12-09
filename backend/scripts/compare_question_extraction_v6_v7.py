import json
import re
from pathlib import Path
folder = Path("scripts")
v6 = json.loads(
    (folder / "question_extraction_v6_document_7_preview.json")
    .read_text(encoding="utf-8")
)
v7 = json.loads(
    (folder / "question_extraction_v7_document_7_preview.json")
    .read_text(encoding="utf-8")
)
old = {q["question_number"]: q for q in v6["questions"]}
new = {q["question_number"]: q for q in v7["questions"]}
targets = ("1(x)", "1(xv)")
expected_labels = ["a", "b", "c", "d"]
print("\nV6 vs V7 ASSERTION–REASON AUDIT")
print("=" * 75)
print("V6 records:", len(old))
print("V7 records:", len(new))
print("Question numbers identical:", set(old) == set(new))
unexpected = []
for number in sorted(set(old) & set(new)):
    for key in set(old[number]) | set(new[number]):
        if number in targets and key == "question_text":
            continue
        if old[number].get(key) != new[number].get(key):
            unexpected.append((number, key))
print("Unexpected field changes:", unexpected)
for number in targets:
    print(f"\n===== {number} =====")
    if number not in new or number not in old:
        print("FAIL: question missing")
        continue
    text = new[number]["question_text"]
    old_text = old[number]["question_text"]
    print("Text changed from V6:", text != old_text)
    if "Options:" not in text:
        print("FAIL: Options section missing")
        continue
    option_text = text.split("Options:", 1)[1].strip()
    parts = [part.strip() for part in option_text.split(" | ")]
    parsed = []
    for part in parts:
        match = re.match(r"^\(([a-d])\)\s*(.*)$", part)
        if match:
            parsed.append((match.group(1), match.group(2)))
        else:
            parsed.append(("INVALID", part))
    labels = [label for label, _ in parsed]
    print("Option labels:", labels)
    print("Option count:", len(parts))
    for label, content in parsed:
        print(f"  ({label}) {content}")
    valid = (
        labels == expected_labels
        and len(parts) == 4
        and parsed[0][1].startswith("(A)")
        and "(R)" in parsed[0][1]
        and parsed[1][1].startswith("(A)")
        and "(R)" in parsed[1][1]
        and parsed[2][1].startswith("Both (A) and (R)")
        and parsed[3][1].startswith("Both (A) and (R)")
    )
    print("Assertion–reason options:", "PASS" if valid else "FAIL")
    if not valid:
        unexpected.append((number, "option_structure"))
print("\nSUMMARY")
print("-" * 75)
print("V7 record count:", len(new))
print("Unexpected structural changes:", unexpected)
print("V6 and V7 record counts match:", len(old) == len(new))
if (
    len(old) == 84
    and len(new) == 84
    and set(old) == set(new)
    and not unexpected
):
    print("\nAUDIT PASSED")
else:
    print("\nAUDIT REQUIRES REVIEW")
print("Database unchanged — preview files only.")
