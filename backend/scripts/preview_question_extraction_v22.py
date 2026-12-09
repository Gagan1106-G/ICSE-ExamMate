import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.document import DocumentPage
ROMANS = {
    "i", "ii", "iii", "iv", "v", "vi", "vii",
    "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv"
}
MAIN_RE = re.compile(r"^\s*Question\s+(\d{1,2})\s*[:.)]?\s*(.*)$", re.I)
ROMAN_RE = re.compile(r"^\s*\(([ivxlcdm]+)\)\s*(.*)$", re.I)
LETTER_RE = re.compile(r"^\s*\(([a-z])\)\s*(.*)$", re.I)
MARK_RE = re.compile(r"^\s*\[\s*(\d{1,2})\s*\]\s*$")
def classify(text, mcq=False):
    if mcq:
        return "mcq"
    v = text.lower()
    if any(x in v for x in ("prove", "show that", "verify")):
        return "proof"
    if any(x in v for x in ("histogram", "ogive", "graph paper")):
        return "graph"
    if "construct" in v and ("ruler" in v or "compass" in v):
        return "construction"
    if any(x in v for x in ("tangent", "circle", "triangle", "chord")):
        return "geometry"
    if any(x in v for x in ("find", "calculate", "solve", "factorize", "factorise", "mean", "probability")):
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
            raise RuntimeError("No extracted pages found.")
        results = []
        active = None
        current_main = None
        current_roman = None
        main_is_mcq = False
        option_label = None
        option_lines = []
        def finish_option():
            nonlocal option_label, option_lines
            if option_label is not None and active is not None:
                active["options"].append({
                    "label": option_label,
                    "text": " ".join(option_lines).strip()
                })
            option_label = None
            option_lines = []
        def flush():
            nonlocal active
            if active is None:
                return
            finish_option()
            text = " ".join(active["lines"]).strip()
            # Do not save empty main-question headings.
            if len(text) >= 3:
                if active["options"]:
                    text += "\nOptions: " + " | ".join(
                        f'({o["label"]}) {o["text"]}'
                        for o in active["options"]
                    )
                results.append({
                    "page_number": active["page"],
                    "question_number": active["number"],
                    "parent_question_number": active["parent"],
                    "subpart": active["subpart"],
                    "question_type": classify(text, active["is_mcq"]),
                    "marks": active["marks"],
                    "question_text": text,
                    "options": active["options"],
                    "review_status": "needs_review"
                })
            active = None
        def start(number, content, page, parent=None,
                  subpart=None, is_mcq=False):
            nonlocal active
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
        for page in pages:
            for raw in page.extracted_text.splitlines():
                line = raw.strip()
                if not line:
                    continue
                if re.fullmatch(
                    r"T23\s+511|Turn Over|© Copyright reserved\.|\d{1,2}",
                    line,
                    re.I
                ):
                    continue
                # 1. New main question
                main = MAIN_RE.match(line)
                if main:
                    flush()
                    current_main = main.group(1)
                    current_roman = None
                    main_is_mcq = False
                    start(
                        current_main,
                        main.group(2),
                        page.page_number
                    )
                    continue
                # 2. Roman numeral subquestion
                roman = ROMAN_RE.match(line)
                if roman and current_main is not None:
                    label = roman.group(1).lower()
                    if label in ROMANS:
                        current_roman = label
                        # Q1 is the MCQ section.
                        is_mcq = current_main == "1"
                        start(
                            f"{current_main}({label})",
                            roman.group(2),
                            page.page_number,
                            parent=current_main,
                            subpart=label,
                            is_mcq=is_mcq
                        )
                        continue
                # 3. Lettered subparts and MCQ options
                letter = LETTER_RE.match(line)
                if letter and active is not None:
                    label = letter.group(1).lower()
                    content = letter.group(2)
                    # (f) in a frequency table is a column label.
                    if label == "f":
                        active["lines"].append(line)
                        continue
                    if active["is_mcq"]:
                        finish_option()
                        option_label = label
                        option_lines = [content] if content else []
                        continue
                    parent = (
                        f"{current_main}({current_roman})"
                        if current_roman else current_main
                    )
                    start(
                        f"{parent}({label})",
                        content,
                        page.page_number,
                        parent=parent,
                        subpart=label
                    )
                    continue
                # 4. Marks
                marks = MARK_RE.match(line)
                if marks and active is not None:
                    active["marks"] = int(marks.group(1))
                    continue
                # 5. Main-question instruction text and ordinary continuation
                if active is not None:
                    if option_label is not None:
                        option_lines.append(line)
                    else:
                        active["lines"].append(line)
                    if active["number"] == "1" and re.search(
                        r"choose the correct answers|choose the correct option",
                        line,
                        re.I
                    ):
                        main_is_mcq = True
        flush()
        unique = []
        seen = set()
        for q in results:
            key = (q["page_number"], q["question_number"], q["question_text"])
            if key not in seen:
                seen.add(key)
                unique.append(q)
        return unique
    finally:
        db.close()
document_id = 5
questions = extract(document_id)
out = Path("scripts") / f"question_extraction_v22_document_{document_id}_preview.json"
out.write_text(
    json.dumps({
        "document_id": document_id,
        "parser_version": "v2.2-preview",
        "total_questions": len(questions),
        "questions": questions,
        "note": "Preview only. Database was not modified."
    }, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
mcqs = [q for q in questions if q["question_type"] == "mcq"]
print("\nQUESTION EXTRACTION V2.2")
print("=" * 55)
print("Total records:", len(questions))
print("MCQ records:", len(mcqs))
print("MCQs with four options:", sum(len(q["options"]) == 4 for q in mcqs))
print("MCQs with incomplete options:", sum(len(q["options"]) != 4 for q in mcqs))
print("Saved:", out)
print("\nKEY RECORDS")
for number in ("1(i)", "1(ii)", "1(xv)", "2(iii)(a)",
               "2(iii)(d)", "3(iii)(e)", "6(iii)(c)",
               "8(i)", "10(ii)(c)"):
    matches = [q for q in questions if q["question_number"] == number]
    print(number, "FOUND" if matches else "MISSING")
print("\nMCQ OPTION COUNTS")
for q in mcqs:
    print(q["question_number"], len(q["options"]))
print("\nDATABASE UNCHANGED")
