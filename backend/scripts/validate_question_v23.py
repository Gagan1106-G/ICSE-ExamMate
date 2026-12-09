import json
from pathlib import Path
path = Path("scripts/question_extraction_v23_document_5_preview.json")
records = json.loads(path.read_text(encoding="utf-8"))
print("V2.3 STRUCTURAL VALIDATION")
print("=" * 55)
numbers = [q["question_number"] for q in records]
print("Total records:", len(records))
print("Duplicate question numbers:",
      sorted({n for n in numbers if numbers.count(n) > 1}))
required = [
    "1(i)", "1(xv)", "2(iii)(d)", "3(iii)(e)",
    "4(iii)(d)", "5(iii)(c)", "6(iii)(c)",
    "7(i)(c)", "8(iii)", "9(iii)", "10(ii)(c)"
]
for number in required:
    print(number, "FOUND" if number in numbers else "MISSING")
print("\nMCQ option validation:")
for q in records:
    if q.get("parent_question_number") == "1":
        opts = q.get("options", [])
        print(q["question_number"], len(opts),
              "options", "|",
              "complete" if len(opts) == 4 and all(o["text"] for o in opts)
              else "INCOMPLETE")
print("\nDATABASE UNCHANGED")
