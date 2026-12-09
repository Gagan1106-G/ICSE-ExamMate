import json
from pathlib import Path
from copy import deepcopy
source = Path("scripts/question_extraction_v23_document_5_preview.json")
output = Path("scripts/question_extraction_v24_document_5_preview.json")
metadata_output = Path("scripts/question_extraction_v24_document_5_metadata.json")
records = json.loads(source.read_text(encoding="utf-8"))
records = deepcopy(records)
# Preserve the instruction separately instead of treating it as a question.
instruction_records = [
    q for q in records
    if q.get("question_number") == "1"
    and q.get("parent_question_number") is None
]
cleaned = [
    q for q in records
    if q not in instruction_records
]
# Correct only the four verified fractions in Q1(iv).
target = next(
    (q for q in cleaned if q.get("question_number") == "1(iv)"),
    None
)
if target is None:
    raise ValueError("Q1(iv) was not found.")
correct_fractions = ["4/26", "5/26", "21/26", "5/24"]
options = target.get("options", [])
if len(options) != 4:
    raise ValueError(f"Q1(iv) has {len(options)} options; expected 4.")
for option, value in zip(options, correct_fractions):
    option["text"] = value
# Save the cleaned question list.
output.write_text(
    json.dumps(cleaned, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
# Save the instruction as separate metadata.
metadata = {
    "document_instruction": [
        q.get("question_text", "")
        for q in instruction_records
    ]
}
metadata_output.write_text(
    json.dumps(metadata, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
print("QUESTION EXTRACTION V2.4")
print("=" * 60)
print("Original preview records:", len(records))
print("Instruction records separated:", len(instruction_records))
print("Clean question records:", len(cleaned))
print("Q1(iv) fractions:", [o["text"] for o in options])
print("\nFULL Q6(i) TEXT")
print("=" * 60)
q6 = next(
    (q for q in cleaned if q.get("question_number") == "6(i)"),
    None
)
if q6:
    print(q6.get("question_text", ""))
else:
    print("Q6(i) NOT FOUND")
print("\nSaved:", output)
print("Metadata:", metadata_output)
print("DATABASE UNCHANGED")
