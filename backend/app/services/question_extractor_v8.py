import re
import unicodedata
from collections import Counter
MAIN_RE = re.compile(
    r"^\s*Question\s+(\d{1,2})\s*[:.)]?\s*(.*)$", re.I
)
ROMAN_RE = re.compile(
    r"^\s*\(\s*(xxx|xxix|xxviii|xxvii|xxvi|xxv|xxiv|xxiii|xxii|xxi|xx|xix|xviii|xvii|xvi|xv|xiv|xiii|xii|xi|x|ix|viii|vii|vi|v|iv|iii|ii|i)\s*\)\s*(.*)$",
    re.I,
)
LETTER_RE = re.compile(r"^\s*\(\s*([a-z])\s*\)\s*(.*)$", re.I)
MARKS_ONLY_RE = re.compile(r"^\[\s*(\d{1,2})\s*\]$")
MARKS_RE = re.compile(r"\[\s*(\d{1,2})\s*\]")
HEADER_RE = re.compile(r"^T\d{2}\s+\d{3}$", re.I)
def clean_text(lines):
    text = " ".join(str(x).strip() for x in lines if str(x).strip())
    text = re.sub(r"\s+", " ", text).strip()
    return text
def classify(text, context="", is_mcq=False):
    value = f"{context} {text}".lower()
    if is_mcq:
        return "mcq"
    if re.search(r"\bconstruct\b|\bconstruction\b|\bruler and compass\b", value):
        return "construction"
    if re.search(r"\bhistogram\b|\bogive\b|\bgraph paper\b|\bgraph sheet\b|\bgraphically\b|\busing the graph\b|\bgraph represents\b", value):
        return "graph"
    if re.search(r"\bangle of elevation\b|\bangle of depression\b|\btrigonometry\b|\bsine rule\b|\bcosine rule\b", value):
        return "trigonometry"
    if re.search(r"\bfrequency distribution\b|\bstep-deviation\b|\bclass interval\b|\bfrequency table\b", value):
        return "table_analysis"
    if re.search(r"\bprove\b|\bshow that\b|\bdemonstrate that\b|\bverify\b", value):
        return "proof"
    if re.search(r"\bwrite a letter\b", value):
        return "letter"
    if re.search(r"\bwrite an email\b", value):
        return "email"
    if re.search(r"\bwrite a notice\b|\bnotice board\b", value):
        return "notice"
    if re.search(r"\bcomposition\b|\bshort story\b", value):
        return "composition"
    if re.search(r"\bread the following passage\b|\bpassage carefully\b", value):
        return "comprehension_passage"
    if re.search(r"\bfill in\b|\bcorrect form of the word\b", value):
        return "grammar_fill"
    if re.search(r"\bwithout using and, but or so\b|\bone complete sentence\b", value):
        return "sentence_combination"
    if re.search(r"\brewrite the sentence\b|\bquestion tag\b", value):
        return "sentence_transformation"
    if re.search(r"\bpolynomial\b|\bquadratic\b|\binequation\b|\bequation\b|\bmatrix\b|\barithmetic progression\b|\bgeometric progression\b|\bproportion\b|\bfactoris[ez]e\b|\broots\b", value):
        return "algebra"
    if re.search(r"\btriangle\b|\bcircle\b|\btangent\b|\bquadrilateral\b|\bangle\b|\bradius\b|\bdiameter\b|\bcoordinates\b|\bco-ordinates\b|\bmid-point\b|\bsimilar triangles\b", value):
        return "geometry"
    if re.search(r"\bprobability\b|\bmean\b|\bmedian\b|\bmode\b|\bvolume\b|\bsurface area\b|\binterest\b|\bdividend\b|\bdiscount\b|\bgst\b|\bshares\b|\bcalculate\b|\bfind\b|\bsolve\b|\bdetermine\b|\bevaluate\b", value):
        return "calculation"
    if re.search(r"\bexplain\b|\bdescribe\b|\bdiscuss\b|\bjustify\b", value):
        return "long_answer"
    if re.search(r"\bwhat\b|\bwhy\b|\bwhen\b|\bwhere\b|\bwho\b|\bhow\b", value):
        return "short_answer"
    # V6: targeted classification for OCR/layout phrasing.
    if re.search(r"\b(?:following|given)\s+graph\b", value):
        return "graph"
    if "diagram" in value and re.search(r"[∥∠Δ△]", value):
        return "geometry"
    if "≠" in value:
        return "algebra"
    return "other"
def confidence_score(text, question_type):
    # Provisional text-quality heuristic, not a calibrated probability.
    score = 0.94
    if len(text) < 12:
        score -= 0.15
    if "\ufffd" in text:
        score -= 0.25
    if re.search(r"[Ãâ][\w]", text):
        score -= 0.12
    if re.search(r"\b(?:T\d{2}\s+\d{3}|Turn Over)\b", text, re.I):
        score -= 0.20
    if question_type == "other":
        score -= 0.08
    return round(max(0.30, min(0.98, score)), 2)
def extract_marks(text):
    # Marks may be embedded beside a question stem, but an array/program
    # expression such as a[2].charAt(2) is not a marks annotation. Only accept
    # a bracketed number at the end of the complete text with a non-word
    # boundary before the bracket. The parser separately handles standalone
    # [N] lines, which are the normal ICSE layout.
    match = re.search(r"(?<![\w])\[\s*(\d{1,2})\s*\]\s*$", text or "")
    if not match:
        return None
    value = int(match.group(1))
    return value if 1 <= value <= 100 else None
def extract_questions_from_pages_v8(document_id, pages):
    results = []
    record_by_number = {}
    current_main = None
    main_page = None
    main_intro = []
    main_marks = None
    main_record_created = False
    mcq_mode = False
    current_roman = None
    active = None
    option_label = None
    option_lines = []
    def finish_option():
        nonlocal option_label, option_lines
        if option_label is not None and active is not None:
            value = clean_text(option_lines)
            assertion_reason_context = (
                active is not None
                and active.get("is_mcq", False)
                and re.search(
                    r"\bAssertion\s*\(A\)|\bReason\s*\(R\)",
                    clean_text(active["lines"]),
                    re.I,
                )
            )
            starts_assertion_descriptor = bool(
                re.match(r"^\s*\([AR]\)\s+", value)
            )

            # Preserve uppercase Assertion/Reason descriptors.
            if not (assertion_reason_context and starts_assertion_descriptor):
                value = re.sub(
                    rf"^\({re.escape(option_label)}\)\s*",
                    "",
                    value,
                    flags=re.I,
                )
            if value:
                active["options"].append((option_label, value))
        option_label = None
        option_lines = []
    def flush():
        nonlocal active
        if active is None:
            return
        finish_option()
        text = clean_text(active["lines"])
        if active["options"]:
            option_text = " | ".join(
                f"({label}) {value}"
                for label, value in active["options"]
            )
            text = f"{text} Options: {option_text}".strip()
        marks = active["marks"] or extract_marks(text)
        text = MARKS_RE.sub("", text)
        text = clean_text([text])
        if len(text) >= 3:
            kind = (
                "mcq"
                if active["is_mcq"]
                else classify(text, active["context"])
            )
            record = {
                "document_id": document_id,
                "page_number": active["page"],
                "question_number": active["number"],
                "parent_question_number": active["parent"],
                "subpart": active["subpart"],
                "question_type": kind,
                "marks": marks,
                "question_text": text,
                "confidence": confidence_score(text, kind),
            }
            results.append(record)
            record_by_number[record["question_number"]] = record
        active = None
    def start(number, content, page, parent=None, subpart=None,
              is_mcq=False, context=""):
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
            "is_mcq": is_mcq,
            "context": context,
        }
    def ensure_main_record():
        nonlocal main_record_created
        if current_main is None or main_record_created:
            return
        text = clean_text(main_intro)
        # Do not create empty "Question N" placeholder records.
        if not text:
            return
        kind = "mcq_group" if mcq_mode else "question_group"
        record = {
            "document_id": document_id,
            "page_number": main_page,
            "question_number": current_main,
            "parent_question_number": None,
            "subpart": None,
            "question_type": kind,
            "marks": main_marks,
            "question_text": text,
            "confidence": confidence_score(text, kind),
        }
        results.append(record)
        record_by_number[current_main] = record
        main_record_created = True
    def assign_marks(value):
        # Marks printed after nested parts usually belong to their
        # parent roman-numbered question.
        target = current_roman or current_main
        if target and target in record_by_number:
            record_by_number[target]["marks"] = value
        elif active is not None:
            active["marks"] = value
    for page in pages:
        for raw_line in page.extracted_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if HEADER_RE.fullmatch(line):
                continue
            if line == str(page.page_number):
                continue
            if re.fullmatch(r"Turn Over|© Copyright reserved\.?", line, re.I):
                continue
            if re.match(r"^SECTION\s+[A-Z]", line, re.I):
                continue
            if re.match(r"^\(Attempt\s+(all|any)\b", line, re.I):
                continue
            main_match = MAIN_RE.match(line)
            if main_match:
                flush()
                ensure_main_record()
                current_main = main_match.group(1)
                main_page = page.page_number
                main_intro = []
                main_marks = None
                main_record_created = False
                current_roman = None
                mcq_mode = False
                continue
            if current_main is None:
                continue
            marks_match = MARKS_ONLY_RE.fullmatch(line)
            if marks_match:
                value = int(marks_match.group(1))
                if not 1 <= value <= 100:
                    continue
                if option_label is not None:
                    finish_option()
                # In an MCQ block, a marks token printed after the final roman
                # sub-question (for example [20] after (xx)) is the total for
                # the entire MCQ group, not the mark value of the last item.
                # Keep the parent total and distribute it only when the item
                # count divides the total exactly (e.g. 20 items -> 1 mark each).
                if mcq_mode and current_main and active is not None:
                    flush()
                    group = record_by_number.get(current_main)
                    children = [
                        item for item in results
                        if item.get("parent_question_number") == current_main
                        and item.get("question_type") == "mcq"
                    ]
                    if group is not None:
                        group["marks"] = value
                    if children and value % len(children) == 0:
                        per_item_marks = value // len(children)
                        for child in children:
                            child["marks"] = per_item_marks
                    continue
                if active is not None:
                    if (
                        current_roman
                        and active["number"] != current_roman
                        and current_roman in record_by_number
                    ):
                        record_by_number[current_roman]["marks"] = value
                    else:
                        active["marks"] = value
                elif current_roman:
                    assign_marks(value)
                else:
                    main_marks = value
                    if current_main in record_by_number:
                        record_by_number[current_main]["marks"] = value
                continue
            roman_match = ROMAN_RE.match(line)
            if roman_match:
                flush()
                ensure_main_record()
                label = roman_match.group(1).lower()
                content = roman_match.group(2).strip()
                current_roman = f"{current_main}({label})"
                start(
                    number=current_roman,
                    content=content,
                    page=page.page_number,
                    parent=current_main,
                    subpart=label,
                    is_mcq=mcq_mode,
                    context=clean_text(main_intro),
                )
                continue
            # Uppercase (A)/(R) belong to Assertion/Reason option content.
            if (
                option_label is not None
                and active is not None
                and active.get("is_mcq", False)
                and re.search(
                    r"\bAssertion\s*\(A\)|\bReason\s*\(R\)",
                    clean_text(active["lines"]),
                    re.I,
                )
                and re.match(r"^\s*\([AR]\)\s+", line)
            ):
                option_lines.append(line.strip())
                continue

            letter_match = LETTER_RE.match(line)
            if letter_match:
                label = letter_match.group(1).lower()
                content = letter_match.group(2).strip()
                if mcq_mode and active is not None and active["number"].startswith(current_main + "("):
                    finish_option()
                    option_label = label
                    option_lines = [content] if content else []
                    continue
                if current_roman:
                    # Flush parent before reading its text as child context.
                    flush()
                    parent_context = record_by_number.get(
                        current_roman, {}
                    ).get("question_text", "")

                    start(
                        number=f"{current_roman}({label})",
                        content=content,
                        page=page.page_number,
                        parent=current_roman,
                        subpart=label,
                        context=parent_context,
                    )
                    continue
            if option_label is not None:
                option_lines.append(line)
                continue
            if active is None and current_roman is None:
                main_intro.append(line)
                if re.search(
                    r"choose the correct answers?|given options",
                    line,
                    re.I,
                ):
                    mcq_mode = True
                continue
            if active is not None:
                active["lines"].append(line)
    flush()
    ensure_main_record()
    # Many ICSE papers place a group mark immediately after the MCQ heading
    # (for example, "Question 1 ... [20]" followed by (i) ... (xx)). In that
    # layout the group row already holds the total before any child exists.
    # Distribute it after parsing, but only when it divides evenly across the
    # complete MCQ set. Preserve the total on the group record as provenance.
    for group in results:
        if group.get("question_type") != "mcq_group" or group.get("marks") is None:
            continue
        group_number = str(group.get("question_number") or "")
        children = [
            item for item in results
            if item.get("parent_question_number") == group_number
            and item.get("question_type") == "mcq"
        ]
        total_marks = int(group["marks"])
        if children and total_marks % len(children) == 0:
            per_item_marks = total_marks // len(children)
            for child in children:
                if child.get("marks") is None:
                    child["marks"] = per_item_marks
    # Remove exact duplicate records without changing original order.
    unique = []
    seen = set()
    for item in results:
        key = (
            item["page_number"],
            item["question_number"],
            item["question_text"].casefold(),
        )
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


# Backwards-readable symbol for tests/migration tooling.
extract_questions_from_pages = extract_questions_from_pages_v8
