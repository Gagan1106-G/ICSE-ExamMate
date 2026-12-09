import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.document import DocumentPage
ROMAN_LABELS = {
    "i", "ii", "iii", "iv", "v", "vi", "vii", "viii",
    "ix", "x", "xi", "xii", "xiii", "xiv", "xv"
}
MAIN_RE = re.compile(r"^\s*Question\s+(\d{1,2})\s*[:.)]?\s*(.*)$", re.I)
ROMAN_RE = re.compile(r"^\s*\(([ivxlcdm]+)\)\s*(.*)$", re.I)
LETTER_RE = re.compile(r"^\s*\(([a-z])\)\s*(.*)$", re.I)
MARK_RE = re.compile(r"^\s*\[\s*(\d{1,2})\s*\]\s*$")
def classify(text, is_mcq=False):
    if is_mcq:
        return "mcq"
    value = text.lower()
    if any(x in value for x in ("prove", "show that", "verify")):
        return "proof"
    if any(x in value for x in ("histogram", "ogive", "draw a graph", "use graph paper")):
        return "graph"
    if "construct" in value and ("ruler" in value or "compass" in value):
        return "construction"
    if any(x in value for x in ("tangent", "circle", "triangle", "chord", "angle of depression")):
        return "geometry"
    if any(x in value for x in (
        "find", "calculate", "solve", "evaluate", "factorize",
        "factorise", "mean", "probability"
    )):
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
            if len(text) >= 3:
                if active["options"]:
                    option_text = " | ".join(
                        f'({item["label"]}) {item["text"]}'
                        for item in active["options"]
                    )
                    text += "\nOptions: " + option_text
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
        ignored = re.compile(
            r"^(T23\s+511|Turn Over|© Copyright reserved\.|"
            r"SECTION [AB].*|\(Attempt all questions.*|"
            r"\(Attempt any four.*)$",
            re.I
        )
        for page in pages:
            for raw in page.extracted_text.splitlines():
                line = raw.strip()
                if not line or ignored.match(line):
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
                        page.page_number
                    )
                    continue
                # Update the MCQ instruction state before Q1(i) begins.
                if active is not None and active["number"] == current_main:
                    active["lines"].append(line)
                    if current_main == "1" and re.search(
                        r"choose the correct answers|choose the correct option",
                        line,
                        re.I
                    ):
                        main_is_mcq = True
                        active["is_mcq"] = False
                    marks = MARK_RE.match(line)
                    if marks:
                        active["lines"].pop()
                        active["marks"] = int(marks.group(1))
                    continue
                roman = ROMAN_RE.match(line)
                if roman and current_main is not None:
                    label = roman.group(1).lower()
                    if label in ROMAN_LABELS:
                        current_roman = label
                        start(
                            f"{current_main}({label})",
                            roman.group(2),
                            page.page_number,
                            parent=current_main,
                            subpart=label,
                            is_mcq=(current_main == "1" and main_is_mcq)
                        )
                        continue
                letter = LETTER_RE.match(line)
                if letter and active is not None:
                    label = letter.group(1).lower()
                    content = letter.group(2)
                    # Frequency-table heading, not a question subpart.
                    table_heading = (
                        label == "f"
                        and any(
                            phrase in " ".join(active["lines"]).lower()
                            for phrase in (
                                "number of students",
                                "number of workers",
                                "frequency"
                            )
                        )
                    )
                    if table_heading:
                        active["lines"].append(line)
                        continue
                    # Q1 answer choices belong inside each MCQ record.
                    if active["is_mcq"]:
                        finish_option()
                        option_label = label
                        option_lines = [content] if content else []
                        continue
                    # Genuine lettered subquestions.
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
                marks = MARK_RE.match(line)
                if marks and active is not None:
                    active["marks"] = int(marks.group(1))
                    continue
                # Continue multi-line MCQ options.
                if option_label is not None:
                    option_lines.append(line)
                elif active is not None:
                    active["lines"].append(line)
        flush()
        # Exact duplicate removal.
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
output = Path("scripts") / f"question_extraction_v21_document_{document_id}_preview.json"
output.write_text(
    json.dumps({
        "document_id": document_id,
        "parser_version": "v2.1-preview",
        "total_questions": len(questions),
        "note": "Preview only. Database records were not modified.",
        "questions": questions
    }, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
mcqs = [q for q in questions if q["question_type"] == "mcq"]
print("\nQUESTION EXTRACTION V2.1")
print("=" * 55)
print("Total records:", len(questions))
print("MCQ records:", len(mcqs))
print("MCQs with four options:", sum(len(q["options"]) == 4 for q in mcqs))
print("MCQs with incomplete options:", sum(len(q["options"]) != 4 for q in mcqs))
print("Preview:", output)
print("\nIMPORTANT QUESTION CHECKS")
for number in (
    "1(i)", "1(ii)", "1(xv)",
    "2(iii)(a)", "2(iii)(d)",
    "3(iii)(e)", "6(iii)(c)",
    "8(i)", "10(ii)(c)"
):
    found = [q for q in questions if q["question_number"] == number]
    print(f"{number}: {'FOUND' if found else 'MISSING'}")
print("\nMCQ OPTION COUNTS")
for q in mcqs:
    print(q["question_number"], ":", len(q["options"]), "options")
print("\nDATABASE SAFETY: No database records were changed.")
