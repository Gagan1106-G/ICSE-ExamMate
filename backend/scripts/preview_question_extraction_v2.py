import json
import re
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.document import DocumentPage
MAIN_RE = re.compile(r"^\s*Question\s+(\d{1,2})\s*[:.)]?\s*(.*)$", re.I)
ROMAN_RE = re.compile(r"^\s*\(([ivxlcdm]+)\)\s*(.*)$", re.I)
LETTER_RE = re.compile(r"^\s*\(([a-z])\)\s*(.*)$", re.I)
MARK_RE = re.compile(r"\[\s*(\d{1,2})\s*\]")
def classify(text, is_mcq=False):
    value = text.lower()
    if is_mcq:
        return "mcq"
    if "prove" in value or "show that" in value or "verify" in value:
        return "proof"
    if "draw a graph" in value or "use graph paper" in value or "ogive" in value or "histogram" in value:
        return "graph"
    if "construct" in value and ("ruler" in value or "compass" in value):
        return "construction"
    if any(word in value for word in ("circle", "tangent", "triangle", "chord", "angle of depression")):
        return "geometry"
    if any(word in value for word in ("find", "calculate", "solve", "evaluate", "factorize", "factorise", "mean", "probability")):
        return "calculation"
    return "other"
def extract(document_id):
    db = SessionLocal()
    try:
        pages = db.scalars(
            select(DocumentPage)
            .where(DocumentPage.document_id == document_id)
            .order_by(DocumentPage.page_number)
        ).all()
        if not pages:
            raise RuntimeError(f"No extracted pages for document {document_id}")
        results = []
        active = None
        active_level = None
        current_main = None
        current_roman = None
        main_is_mcq = False
        option_label = None
        option_lines = []
        def finish_option():
            nonlocal option_label, option_lines
            if option_label is not None and active is not None:
                option_text = " ".join(option_lines).strip()
                active["options"].append({
                    "label": option_label,
                    "text": option_text
                })
            option_label = None
            option_lines = []
        def flush():
            nonlocal active, active_level, main_is_mcq
            if active is None:
                return
            finish_option()
            text = " ".join(active["lines"]).strip()
            if active_level == "main":
                main_is_mcq = bool(
                    re.search(
                        r"choose the correct answers|choose the correct option",
                        text,
                        re.I
                    )
                )
            if len(text) >= 3:
                if active["options"]:
                    option_text = " | ".join(
                        f'({o["label"]}) {o["text"]}'
                        for o in active["options"]
                    )
                    text += "\nOptions: " + option_text
                results.append({
                    "page_number": active["page"],
                    "question_number": active["number"],
                    "parent_question_number": active["parent"],
                    "subpart": active["subpart"],
                    "question_type": classify(
                        text,
                        active["is_mcq"]
                    ),
                    "marks": active["marks"],
                    "question_text": text,
                    "options": active["options"],
                    "review_status": "needs_review"
                })
            active = None
            active_level = None
        def start(number, content, level, page, parent=None,
                  subpart=None, is_mcq=False):
            nonlocal active, active_level
            flush()
            active = {
                "number": number,
                "page": page,
                "parent": parent,
                "subpart": subpart,
                "lines": [content] if content else [],
                "marks": None,
                "options": [],
                "is_mcq": is_mcq
            }
            active_level = level
        ignored = re.compile(
            r"^(T23\s+511|Turn Over|© Copyright reserved\.|"
            r"SECTION [AB].*|\(Attempt all questions.*|"
            r"\(Attempt any four.*)$",
            re.I
        )
        for page in pages:
            for raw in page.extracted_text.splitlines():
                line = raw.strip()
                if not line:
                    continue
                if ignored.match(line):
                    continue
                if re.fullmatch(r"\d{1,2}", line):
                    continue
                main = MAIN_RE.match(line)
                if main:
                    flush()
                    current_main = main.group(1)
                    current_roman = None
                    main_is_mcq = False
                    start(
                        current_main,
                        main.group(2),
                        "main",
                        page.page_number
                    )
                    continue
                roman = ROMAN_RE.match(line)
                if roman and current_main is not None:
                    label = roman.group(1).lower()
                    content = roman.group(2)
                    current_roman = label
                    is_mcq = main_is_mcq
                    start(
                        f"{current_main}({label})",
                        content,
                        "roman",
                        page.page_number,
                        parent=current_main,
                        subpart=label,
                        is_mcq=is_mcq
                    )
                    continue
                letter = LETTER_RE.match(line)
                if letter and current_main is not None:
                    label = letter.group(1).lower()
                    content = letter.group(2)
                    # In Question 1, letter labels are MCQ choices.
                    if main_is_mcq and active is not None and active["is_mcq"]:
                        finish_option()
                        option_label = label
                        option_lines = [content] if content else []
                        continue
                    # In other questions, letter labels are subquestions.
                    parent = (
                        f"{current_main}({current_roman})"
                        if current_roman else current_main
                    )
                    number = f"{parent}({label})"
                    start(
                        number,
                        content,
                        "letter",
                        page.page_number,
                        parent=parent,
                        subpart=label
                    )
                    continue
                # Preserve marks separately rather than treating them as text.
                marks = MARK_RE.fullmatch(line)
                if marks and active is not None:
                    value = int(marks.group(1))
                    if 1 <= value <= 100:
                        active["marks"] = value
                    continue
                # Capture option text across multiple extracted lines.
                if option_label is not None:
                    option_lines.append(line)
                elif active is not None:
                    active["lines"].append(line)
        flush()
        # Remove exact duplicates while preserving order.
        unique = []
        seen = set()
        for item in results:
            key = (
                item["page_number"],
                item["question_number"],
                item["question_text"]
            )
            if key not in seen:
                seen.add(key)
                unique.append(item)
        return unique
    finally:
        db.close()
document_id = 5
questions = extract(document_id)
output_dir = Path("scripts")
output_dir.mkdir(exist_ok=True)
output_file = output_dir / f"question_extraction_v2_document_{document_id}_preview.json"
payload = {
    "document_id": document_id,
    "parser_version": "v2-preview",
    "total_questions": len(questions),
    "note": "Preview only. Existing database records were not modified.",
    "questions": questions
}
output_file.write_text(
    json.dumps(payload, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
print("\nQUESTION EXTRACTION V2 — PREVIEW")
print("=" * 55)
print(f"Document ID: {document_id}")
print(f"Extracted records: {len(questions)}")
print(f"MCQ records: {sum(q['question_type'] == 'mcq' for q in questions)}")
print(f"Records with options: {sum(bool(q['options']) for q in questions)}")
print(f"Nested subparts: {sum(')(' in q['question_number'] for q in questions)}")
print(f"Preview saved: {output_file}")
print("\nEXTRACTED HIERARCHY")
print("=" * 55)
for q in questions:
    preview = q["question_text"].replace("\n", " ")
    print(
        f"Page {q['page_number']:>2} | "
        f"{q['question_number']:<12} | "
        f"{q['question_type']:<14} | "
        f"{preview[:125]}"
    )
print("\nDATABASE SAFETY: Existing extracted_questions records were NOT changed.")

