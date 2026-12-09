from pathlib import Path
parser_dir = Path("app/services")
scripts_dir = Path("scripts")
v6_path = parser_dir / "question_extractor_v6.py"
preview_v6_path = scripts_dir / "preview_question_extraction_v6.py"
source = v6_path.read_text(encoding="utf-8-sig")
# Patch 1: preserve uppercase (A)/(R) when they are option content.
lines = source.splitlines()
finish_index = [
    i for i, line in enumerate(lines)
    if line.strip() == "# OCR sometimes repeats the option label in its value."
]
if len(finish_index) != 1:
    raise SystemExit(
        f"Expected one option-cleanup block; found {len(finish_index)}. No V7 files created."
    )
i = finish_index[0]
end = None
for j in range(i + 1, min(i + 12, len(lines))):
    if lines[j].strip() == ")":
        end = j
        break
if end is None:
    raise SystemExit("Could not locate the end of option-cleanup block.")
indent = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
finish_replacement = r'''            assertion_reason_context = (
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
            # Preserve the uppercase Assertion/Reason descriptors.
            if not (
                assertion_reason_context
                and starts_assertion_descriptor
            ):
                value = re.sub(
                    rf"^\({re.escape(option_label)}\)\s*",
                    "",
                    value,
                    flags=re.I,
                )'''
# Apply the existing indentation to the replacement.
replacement_lines = [
    indent + line if line else ""
    for line in finish_replacement.splitlines()
]
lines[i:end + 1] = replacement_lines
source = "\n".join(lines) + "\n"
# Patch 2: recognize uppercase (A)/(R) as option content
# before the generic lettered-option matcher sees them.
anchor = "            letter_match = LETTER_RE.match(line)\n"
if source.count(anchor) != 1:
    raise SystemExit(
        "Expected one letter-option parser location. No V7 files created."
    )
assertion_content_handler = r'''            # In assertion-reason MCQs, uppercase (A)/(R)
            # are part of the answer text, not new option labels.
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
'''
source = source.replace(
    anchor,
    assertion_content_handler + anchor,
    1,
)
# Give V7 its own parser function.
old_function = "def extract_questions_from_pages_v6("
new_function = "def extract_questions_from_pages_v7("
if source.count(old_function) != 1:
    raise SystemExit("V6 parser function not found exactly once.")
source = source.replace(old_function, new_function, 1)
# Clone the V6 preview builder.
if not preview_v6_path.exists():
    raise SystemExit("V6 preview builder missing.")
preview = preview_v6_path.read_text(encoding="utf-8-sig")
if "question_extractor_v6" not in preview:
    raise SystemExit("V6 preview import not found.")
preview = preview.replace("question_extractor_v6", "question_extractor_v7")
preview = preview.replace(
    "extract_questions_from_pages_v6",
    "extract_questions_from_pages_v7",
)
preview = preview.replace("question_extraction_v6", "question_extraction_v7")
preview = preview.replace("question-extractor-v6", "question-extractor-v7")
preview = preview.replace("V6", "V7")
preview = preview.replace("v6", "v7")
# Verify the two patches before writing files.
if "starts_assertion_descriptor" not in source:
    raise SystemExit("Option-cleanup patch verification failed.")
if "option_lines.append(line.strip())" not in source:
    raise SystemExit("Assertion/reason option patch verification failed.")
v7_path = parser_dir / "question_extractor_v7.py"
preview_v7_path = scripts_dir / "preview_question_extraction_v7.py"
v7_path.write_text(source, encoding="utf-8")
preview_v7_path.write_text(preview, encoding="utf-8")
print("V7 parser created:", v7_path)
print("V7 preview created:", preview_v7_path)
print("V6 parser and preview unchanged.")
print("Database unchanged.")
