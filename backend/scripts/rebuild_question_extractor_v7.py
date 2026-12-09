from pathlib import Path
parser_dir = Path("app/services")
scripts_dir = Path("scripts")
v6_path = parser_dir / "question_extractor_v6.py"
preview_v6_path = scripts_dir / "preview_question_extraction_v6.py"
source = v6_path.read_text(encoding="utf-8-sig")
lines = source.splitlines()
# ---------------------------------------------------------
# FIX 1: Preserve uppercase (A)/(R) inside MCQ option text.
# ---------------------------------------------------------
comments = [
    i for i, line in enumerate(lines)
    if line.strip() == "# OCR sometimes repeats the option label in its value."
]
if len(comments) != 1:
    raise SystemExit(
        f"Expected one option-cleanup comment; found {len(comments)}."
    )
start = comments[0]
indent = lines[start][:len(lines[start]) - len(lines[start].lstrip())]
end = None
for i in range(start + 1, min(start + 15, len(lines))):
    current_indent = len(lines[i]) - len(lines[i].lstrip())
    if lines[i].strip() == "if value:" and current_indent == len(indent):
        end = i
        break
if end is None:
    raise SystemExit("Could not locate option-cleanup block end.")
replacement = [
    "assertion_reason_context = (",
    "    active is not None",
    '    and active.get("is_mcq", False)',
    "    and re.search(",
    r'        r"\bAssertion\s*\(A\)|\bReason\s*\(R\)",',
    '        clean_text(active["lines"]),',
    "        re.I,",
    "    )",
    ")",
    "starts_assertion_descriptor = bool(",
    r'    re.match(r"^\s*\([AR]\)\s+", value)',
    ")",
    "",
    "# Preserve uppercase Assertion/Reason descriptors.",
    "if not (assertion_reason_context and starts_assertion_descriptor):",
    "    value = re.sub(",
    r'        rf"^\({re.escape(option_label)}\)\s*",',
    '        "",',
    "        value,",
    "        flags=re.I,",
    "    )",
]
lines[start:end] = [
    indent + line if line else ""
    for line in replacement
]
# ---------------------------------------------------------
# FIX 2: Do not interpret uppercase (A)/(R) as option labels.
# ---------------------------------------------------------
matches = [
    i for i, line in enumerate(lines)
    if line.strip() == "letter_match = LETTER_RE.match(line)"
]
if len(matches) != 1:
    raise SystemExit(
        f"Expected one letter parser location; found {len(matches)}."
    )
position = matches[0]
indent = lines[position][:len(lines[position]) - len(lines[position].lstrip())]
handler = [
    "# Uppercase (A)/(R) belong to Assertion/Reason option content.",
    "if (",
    "    option_label is not None",
    "    and active is not None",
    '    and active.get("is_mcq", False)',
    "    and re.search(",
    r'        r"\bAssertion\s*\(A\)|\bReason\s*\(R\)",',
    '        clean_text(active["lines"]),',
    "        re.I,",
    "    )",
    r'    and re.match(r"^\s*\([AR]\)\s+", line)',
    "):",
    "    option_lines.append(line.strip())",
    "    continue",
    "",
]
lines[position:position] = [
    indent + line if line else ""
    for line in handler
]
source = "\n".join(lines) + "\n"
# Create a separate V7 parser.
old_function = "def extract_questions_from_pages_v6("
new_function = "def extract_questions_from_pages_v7("
if source.count(old_function) != 1:
    raise SystemExit("V6 parser function not found exactly once.")
source = source.replace(old_function, new_function, 1)
if "starts_assertion_descriptor" not in source:
    raise SystemExit("Option-cleanup fix verification failed.")
# Create a separate V7 preview script.
if not preview_v6_path.exists():
    raise SystemExit("V6 preview script not found.")
preview = preview_v6_path.read_text(encoding="utf-8-sig")
replacements = [
    ("question_extractor_v6", "question_extractor_v7"),
    ("extract_questions_from_pages_v6", "extract_questions_from_pages_v7"),
    ("question_extraction_v6", "question_extraction_v7"),
    ("question-extractor-v6", "question-extractor-v7"),
    ("V6", "V7"),
    ("v6", "v7"),
]
for old, new in replacements:
    preview = preview.replace(old, new)
if "extract_questions_from_pages_v7" not in preview:
    raise SystemExit("V7 preview import verification failed.")
v7_path = parser_dir / "question_extractor_v7.py"
preview_v7_path = scripts_dir / "preview_question_extraction_v7.py"
v7_path.write_text(source, encoding="utf-8")
preview_v7_path.write_text(preview, encoding="utf-8")
print("V7 rebuilt from V6 successfully.")
print("Option cleanup fix applied.")
print("Assertion/Reason option parsing fix applied.")
print("V6 files unchanged.")
print("Database unchanged.")
