import sys
import json
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.document import DocumentPage
PREVIEW = ROOT / "scripts" / "question_extraction_v22_document_5_preview.json"
OUTPUT = ROOT / "scripts" / "question_extraction_v23_document_5_preview.json"
data = json.loads(PREVIEW.read_text(encoding="utf-8"))
records = data if isinstance(data, list) else data["questions"]
db = SessionLocal()
try:
    pages = db.scalars(
        select(DocumentPage)
        .where(DocumentPage.document_id == 5)
        .order_by(DocumentPage.page_number)
    ).all()
    page_text = {
        p.page_number: p.extracted_text
        for p in pages
    }
finally:
    db.close()
def extract_mcq_options(text):
    lines = text.splitlines()
    options = {}
    current = None
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        match = re.match(r"^\(([a-d])\)\s*(.*)$", line, re.I)
        if match:
            label = match.group(1).lower()
            content = match.group(2).strip()
            current = label
            options[current] = [content] if content else []
            continue
        if current is not None:
            # Stop at the next question or section.
            if re.match(r"^\((?:i|ii|iii|iv|v|vi|vii|viii|ix|x|xi|xii|xiii|xiv|xv)\)$", line, re.I):
                break
            if re.match(r"^Question\s+\d+", line, re.I):
                break
            if re.match(r"^\[\s*\d+\s*\]$", line):
                break
            # Preserve split numerator/denominator lines.
            options[current].append(line)
    return {
        label: " ".join(part for part in parts if part).strip()
        for label, parts in options.items()
    }
for q in records:
    if q.get("parent_question_number") != "1":
        continue
    number = q.get("question_number", "")
    match = re.fullmatch(r"1\(([^)]+)\)", number)
    if not match:
        continue
    roman = match.group(1)
    page = q.get("page_number")
    source = page_text.get(page, "")
    # Locate this MCQ's starting label and stop at the next Roman label.
    start_pattern = re.compile(
        rf"^\s*\({re.escape(roman)}\)\s*$",
        re.I | re.M
    )
    start_match = start_pattern.search(source)
    if not start_match:
        continue
    remainder = source[start_match.end():]
    next_match = re.search(
        r"^\s*\((?:i|ii|iii|iv|v|vi|vii|viii|ix|x|xi|xii|xiii|xiv|xv)\)\s*$",
        remainder,
        re.I | re.M
    )
    block = remainder[:next_match.start()] if next_match else remainder
    extracted = extract_mcq_options(block)
    if set(extracted) == {"a", "b", "c", "d"}:
        q["options"] = [
            {"label": label, "text": extracted[label]}
            for label in "abcd"
        ]
        q["question_type"] = "mcq"
        q["question_text"] = re.sub(
            r"\s+Options:.*$",
            "",
            q.get("question_text", ""),
            flags=re.S
        ).strip()
        q["question_text"] += "\nOptions: " + " | ".join(
            f"({label}) {extracted[label]}" for label in "abcd"
        )
    else:
        q["mcq_option_review"] = {
            "status": "incomplete_source_extraction",
            "found_labels": sorted(extracted),
            "extracted": extracted
        }
OUTPUT.write_text(
    json.dumps(records, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
mcqs = [
    q for q in records
    if q.get("parent_question_number") == "1"
    and re.fullmatch(r"1\([^)]+\)", q.get("question_number", ""))
]
print("\nQUESTION EXTRACTION V2.3")
print("=" * 55)
print("Total records:", len(records))
print("MCQs:", len(mcqs))
for q in mcqs:
    opts = q.get("options", [])
    valid = len(opts) == 4 and all(o.get("text") for o in opts)
    print(
        q["question_number"],
        "|",
        "4 COMPLETE OPTIONS" if valid else "NEEDS REVIEW"
    )
    for o in opts:
        print(f"   ({o['label']}) {o['text']}")
print("\nSaved:", OUTPUT.relative_to(ROOT))
print("DATABASE UNCHANGED")
