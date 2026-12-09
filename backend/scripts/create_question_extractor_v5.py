from pathlib import Path
backend = Path.cwd()
parser_dir = backend / "app" / "services"
scripts_dir = backend / "scripts"
source = (parser_dir / "question_extractor_v4.py").read_text(encoding="utf-8")
lines = source.splitlines()
# Find the marks block by its actual code statements, ignoring indentation.
marks_index = None
for i in range(len(lines) - 3):
    if (
        lines[i].strip() == 'if active is not None:'
        and lines[i + 1].strip() == 'active["marks"] = value'
        and lines[i + 2].strip() == 'elif current_roman:'
        and lines[i + 3].strip() == 'assign_marks(value)'
    ):
        marks_index = i
        break
if marks_index is None:
    raise SystemExit("Marks block not found. No files created.")
indent = lines[marks_index][:len(lines[marks_index]) - len(lines[marks_index].lstrip())]
replacement = [
    indent + 'if active is not None:',
    indent + '    if (',
    indent + '        current_roman',
    indent + '        and active["number"] != current_roman',
    indent + '        and current_roman in record_by_number',
    indent + '    ):',
    indent + '        record_by_number[current_roman]["marks"] = value',
    indent + '    else:',
    indent + '        active["marks"] = value',
    indent + 'elif current_roman:',
    indent + '    assign_marks(value)',
]
lines[marks_index:marks_index + 4] = replacement
# Find the lettered-subpart block using its distinctive question-number line.
letter_index = None
for i, line in enumerate(lines):
    if line.strip() == 'number=f"{current_roman}({label})",':
        # Expected structure: if current_roman -> start( -> number=...
        if i >= 2 and lines[i - 2].strip() == 'if current_roman:' and lines[i - 1].strip() == 'start(':
            letter_index = i - 2
            break
if letter_index is None:
    raise SystemExit("Letter-subpart block not found. No V5 files created.")
indent = lines[letter_index][:len(lines[letter_index]) - len(lines[letter_index].lstrip())]
# Find the end of this block at its matching continue statement.
end_index = None
for i in range(letter_index + 1, min(letter_index + 30, len(lines))):
    if lines[i].strip() == 'continue':
        end_index = i
        break
if end_index is None:
    raise SystemExit("End of letter-subpart block not found. No V5 files created.")
letter_replacement = [
    indent + 'if current_roman:',
    indent + '    # Flush parent before reading its text as child context.',
    indent + '    flush()',
    indent + '    parent_context = record_by_number.get(',
    indent + '        current_roman, {}',
    indent + '    ).get("question_text", "")',
    '',
    indent + '    start(',
    indent + '        number=f"{current_roman}({label})",',
    indent + '        content=content,',
    indent + '        page=page.page_number,',
    indent + '        parent=current_roman,',
    indent + '        subpart=label,',
    indent + '        context=parent_context,',
    indent + '    )',
    indent + '    continue',
]
lines[letter_index:end_index + 1] = letter_replacement
v5_source = "\n".join(lines) + "\n"
# Confirm both intended changes exist before writing.
if 'record_by_number[current_roman]["marks"] = value' not in v5_source:
    raise SystemExit("Marks fix verification failed. No files created.")
if 'parent_context = record_by_number.get(' not in v5_source:
    raise SystemExit("Parent-context fix verification failed. No files created.")
preview_path = scripts_dir / "preview_question_extraction_v4.py"
preview_source = preview_path.read_text(encoding="utf-8")
old_import = "from app.services.question_extractor_v4 import extract_questions_from_pages_v4"
new_import = "from app.services.question_extractor_v5 import extract_questions_from_pages_v4"
if old_import not in preview_source:
    raise SystemExit("V4 preview import not found. No V5 files created.")
preview_source = preview_source.replace(old_import, new_import)
preview_source = preview_source.replace(
    "question_extraction_v4_document_",
    "question_extraction_v5_document_",
)
preview_source = preview_source.replace(
    "question-extractor-v4-preview",
    "question-extractor-v5-preview",
)
preview_source = preview_source.replace(
    "QUESTION EXTRACTION V4 — PREVIEW ONLY",
    "QUESTION EXTRACTION V5 — PREVIEW ONLY",
)
(parser_dir / "question_extractor_v5.py").write_text(
    v5_source, encoding="utf-8"
)
(scripts_dir / "preview_question_extraction_v5.py").write_text(
    preview_source, encoding="utf-8"
)
print("V5 parser and preview script created.")
print("V4 files unchanged.")
print("Database unchanged.")
