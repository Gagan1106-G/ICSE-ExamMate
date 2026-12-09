import re
import unicodedata
MAIN_RE = re.compile(
    r"^\s*Question\s+(\d{1,2})\s*[:.)]?\s*(.*)$",
    re.IGNORECASE,
)
ROMAN_RE = re.compile(
    r"^\s*\(\s*(xv|xiv|xiii|xii|xi|x|ix|viii|vii|vi|v|iv|iii|ii|i)\s*\)\s*(.*)$",
    re.IGNORECASE,
)
LETTER_RE = re.compile(
    r"^\s*\(\s*([a-z])\s*\)\s*(.*)$",
    re.IGNORECASE,
)
MARKS_ONLY_RE = re.compile(r"^\[\s*(\d{1,2})\s*\]$")
MARKS_RE = re.compile(r"\[\s*(\d{1,2})\s*\]")
HEADER_RE = re.compile(r"^T\d{2}\s+\d{3}$", re.IGNORECASE)
SECTION_RE = re.compile(
    r"^(SECTION\s+[A-Z]|ATTEMPT\s+(ALL|ANY)\s+QUESTIONS)",
    re.IGNORECASE,
)
def classify_question(text, context="", is_mcq=False):
    value = f"{context} {text}".lower()
    if is_mcq:
        return "mcq"
    # English language and composition.
    if re.search(r"\bwrite an original short story\b", value):
        return "composition_story"
    if re.search(r"\bcomposition\b|\b300\s*-\s*350 words\b", value):
        return "composition"
    if re.search(r"\bwrite a letter\b", value):
        return "letter"
    if re.search(r"\bwrite an email\b", value):
        return "email"
    if re.search(r"\bwrite a notice\b|\bnotice board\b", value):
        return "notice"
    if re.search(
        r"\bread the following passage\b|\bpassage carefully\b",
        value,
    ):
        return "comprehension_passage"
    if re.search(r"\bnot more than \d+ words\b", value):
        return "summary"
    if re.search(
        r"\bfill in (?:each of the numbered )?blanks\b|"
        r"\bcorrect form of the word\b|"
        r"\bappropriate words\b",
        value,
    ):
        return "grammar_fill"
    if re.search(
        r"\bwithout using and, but or so\b|"
        r"\bone complete sentence\b",
        value,
    ):
        return "sentence_combination"
    if re.search(
        r"\brewrite the sentence\b|"
        r"\bbegin:|"
        r"\buse:|"
        r"\badd a question tag\b",
        value,
    ):
        return "sentence_transformation"
    # Explicit trigonometry indicators.
    # A circle tangent alone should not classify a question as trigonometry.
    if re.search(
        r"\bangle of elevation\b|"
        r"\bangle of depression\b|"
        r"\btrigonometry\b|"
        r"\bsine rule\b|"
        r"\bcosine rule\b",
        value,
    ):
        return "trigonometry"
    # Construction.
    if re.search(
        r"\bruler and compass\b|"
        r"\bconstruct\b|"
        r"\bconstruction\b|"
        r"\bcircumcircle\b|"
        r"\blocus of points\b",
        value,
    ):
        return "construction"
    # Graph-based questions.
    if re.search(
        r"\bhistogram\b|"
        r"\bogive\b|"
        r"\bgraph paper\b|"
        r"\bgraph sheet\b|"
        r"\bgraphically represent\b|"
        r"\busing the graph\b|"
        r"\buse the following graph\b|"
        r"\bgraph represents\b|"
        r"\bdraw a graph\b",
        value,
    ):
        return "graph"
    # Frequency tables and statistical distributions.
    if re.search(
        r"\bfrequency distribution\b|"
        r"\bstep-deviation\b|"
        r"\bclass interval\b|"
        r"\bfrequency table\b",
        value,
    ):
        return "table_analysis"
    # Proof questions.
    if re.search(r"\bprove\b|\bshow that\b|\bdemonstrate that\b", value):
        return "proof"
    # Geometry, including circle tangents.
    if re.search(
        r"\btriangle\b|"
        r"\bcircle\b|"
        r"\btangent\b|"
        r"\bquadrilateral\b|"
        r"\bangle\b|"
        r"\bradius\b|"
        r"\bdiameter\b|"
        r"\bparallel\b|"
        r"\bcoordinates\b|"
        r"\bco-ordinates\b|"
        r"\bmid-point\b|"
        r"\bsimilar triangles\b|"
        r"∥|Δ|∠",
        value,
    ):
        return "geometry"
    # Detect algebraic expressions containing styled mathematical variables.
    normalized = unicodedata.normalize("NFKC", value)
    if re.search(r"x+\s*=.*a+.*[-\u2212]\s*b+", normalized):
        return "algebra"
    # Algebra and equations.
    if re.search(
        r"\bpolynomial\b|"
        r"\bquadratic\b|"
        r"\binequation\b|"
        r"\bequation\b|"
        r"\bmatrix\b|"
        r"\barithmetic progression\b|"
        r"\bgeometric progression\b|"
        r"\bproportion\b|"
        r"\bfactorise\b|"
        r"\bfactorize\b|"
        r"\broots\b|"
        r"\ba\s*≠\s*b\b|"
        r"\bif\s+.*=",
        value,
    ):
        return "algebra"
    # Calculation-based questions.
    if re.search(
        r"\bprobability\b|"
        r"\bmean\b|"
        r"\bmedian\b|"
        r"\bmode\b|"
        r"\bvolume\b|"
        r"\bsurface area\b|"
        r"\binterest\b|"
        r"\bdividend\b|"
        r"\bdiscount\b|"
        r"\bgst\b|"
        r"\bshares\b|"
        r"\bcalculate\b|"
        r"\bfind\b|"
        r"\bsolve\b|"
        r"\bdetermine\b|"
        r"\bevaluate\b",
        value,
    ):
        return "calculation"
    if re.search(r"\bexplain\b|\bdescribe\b|\bdiscuss\b|\bjustify\b", value):
        return "long_answer"
    if re.search(
        r"\bwhat\b|\bwhy\b|\bwhen\b|\bwhere\b|\bwho\b|\bhow\b",
        value,
    ):
        return "short_answer"
    return "other"
def extract_marks(text):
    matches = MARKS_RE.findall(text)
    if not matches:
        return None
    value = int(matches[-1])
    return value if 1 <= value <= 100 else None
def _normalise_text(lines):
    return re.sub(r"\s+", " ", " ".join(lines)).strip()
def _make_record(
    document_id,
    page_number,
    number,
    lines,
    parent=None,
    subpart=None,
    context="",
    is_mcq=False,
    level="question",
):
    text = _normalise_text(lines)
    if len(text) < 3:
        return None
    if level == "main_group":
        question_type = "mcq_group" if is_mcq else "question_group"
    else:
        question_type = classify_question(
            text,
            context=context,
            is_mcq=is_mcq,
        )
    return {
        "document_id": document_id,
        "page_number": page_number,
        "question_number": number,
        "parent_question_number": parent,
        "subpart": subpart,
        "question_type": question_type,
        "marks": extract_marks(text),
        "question_text": text,
        "confidence": 0.5,
    }
def extract_questions_from_pages(document_id, pages):
    results = []
    current_main = None
    main_page = None
    main_intro = []
    main_marks = None
    main_created = False
    current_group_number = None
    current_group_record = None
    mcq_mode = False
    active = None
    def ensure_main_record():
        nonlocal main_created
        if current_main is None or main_created:
            return
        text = _normalise_text(main_intro)
        if not text:
            text = f"Question {current_main}"
        record = {
            "document_id": document_id,
            "page_number": main_page,
            "question_number": current_main,
            "parent_question_number": None,
            "subpart": None,
            "question_type": "mcq_group" if mcq_mode else "question_group",
            "marks": main_marks,
            "question_text": text,
            "confidence": 0.5,
        }
        results.append(record)
        main_created = True
    def flush():
        nonlocal active
        nonlocal current_group_record
        if active is None:
            return
        record = _make_record(
            document_id=document_id,
            page_number=active["page"],
            number=active["number"],
            lines=active["lines"],
            parent=active["parent"],
            subpart=active["subpart"],
            context=active["context"],
            is_mcq=active["is_mcq"],
            level=active["level"],
        )
        if record:
            results.append(record)
            if active["level"] == "group":
                current_group_record = record
        active = None
    def start_record(
        number,
        text,
        level,
        parent=None,
        subpart=None,
        page=1,
        context="",
        is_mcq=False,
    ):
        nonlocal active
        flush()
        active = {
            "number": number,
            "lines": [text] if text else [],
            "level": level,
            "parent": parent,
            "subpart": subpart,
            "page": page,
            "context": context,
            "is_mcq": is_mcq,
        }
    def append_group_marks(line):
        nonlocal active
        nonlocal current_group_record
        if active is not None and active["level"] == "child":
            flush()
        if current_group_record is not None:
            current_text = current_group_record["question_text"]
            current_group_record["question_text"] = (
                current_text + " " + line
            ).strip()
            current_group_record["marks"] = extract_marks(
                current_group_record["question_text"]
            )
        elif active is not None:
            active["lines"].append(line)
    for page in pages:
        page_number = page.page_number
        for raw_line in page.extracted_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if HEADER_RE.fullmatch(line):
                continue
            if line == str(page_number):
                continue
            if re.fullmatch(r"Turn Over", line, re.IGNORECASE):
                continue
            if SECTION_RE.match(line):
                continue
            # A new main question starts a new hierarchy branch.
            main_match = MAIN_RE.match(line)
            if main_match:
                flush()
                ensure_main_record()
                current_main = main_match.group(1)
                main_page = page_number
                main_intro = []
                main_marks = None
                main_created = False
                current_group_number = None
                current_group_record = None
                mcq_mode = False
                continue
            # Marks before the first subpart belong to the main question.
            marks_match = MARKS_ONLY_RE.fullmatch(line)
            if marks_match and current_main is not None:
                if current_group_number is None and active is None:
                    main_marks = int(marks_match.group(1))
                elif mcq_mode and active is not None:
                    active["lines"].append(line)
                else:
                    append_group_marks(line)
                continue
            # Roman-numbered parts.
            roman_match = ROMAN_RE.match(line)
            if roman_match and current_main is not None:
                ensure_main_record()
                flush()
                label = roman_match.group(1).lower()
                content = roman_match.group(2).strip()
                current_group_number = f"{current_main}({label})"
                current_group_record = None
                if mcq_mode:
                    start_record(
                        number=current_group_number,
                        text=content,
                        level="mcq",
                        parent=current_main,
                        subpart=label,
                        page=page_number,
                        context=" ".join(main_intro),
                        is_mcq=True,
                    )
                else:
                    start_record(
                        number=current_group_number,
                        text=content,
                        level="group",
                        parent=current_main,
                        subpart=label,
                        page=page_number,
                    )
                continue
            # Lettered subparts or MCQ answer options.
            letter_match = LETTER_RE.match(line)
            if letter_match and current_main is not None:
                label = letter_match.group(1).lower()
                content = letter_match.group(2).strip()
                if mcq_mode:
                    if active is not None and active["level"] == "mcq":
                        active["lines"].append(
                            f"({label}) {content}".strip()
                        )
                    continue
                if current_group_number is not None:
                    flush()
                    context = ""
                    if current_group_record is not None:
                        context = current_group_record["question_text"]
                    child_number = f"{current_group_number}({label})"
                    start_record(
                        number=child_number,
                        text=content,
                        level="child",
                        parent=current_group_number,
                        subpart=label,
                        page=page_number,
                        context=context,
                    )
                    continue
            # Lines before the first Roman part belong to the main question.
            if (
                active is None
                and current_main is not None
                and current_group_number is None
            ):
                main_intro.append(line)
                if re.search(
                    r"choose the correct answers|"
                    r"choose the correct answer|"
                    r"given options",
                    line,
                    re.IGNORECASE,
                ):
                    mcq_mode = True
                continue
            if active is not None:
                active["lines"].append(line)
    flush()
    ensure_main_record()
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
