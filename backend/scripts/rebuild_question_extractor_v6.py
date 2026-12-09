from pathlib import Path
backend = Path.cwd()
parser_dir = backend / "app" / "services"
scripts_dir = backend / "scripts"
v5_parser_path = parser_dir / "question_extractor_v5.py"
v5_preview_path = scripts_dir / "preview_question_extraction_v5.py"
if not v5_parser_path.exists() or not v5_preview_path.exists():
    raise SystemExit("V5 source files missing. No changes made.")
source = v5_parser_path.read_text(encoding="utf-8-sig")
# Locate only the classify() function.
start = source.find("def classify(")
end = source.find("\ndef confidence_score", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate classify(). No changes made.")
classify_block = source[start:end]
if '    return "other"' not in classify_block:
    raise SystemExit("Classification fallback not found. No changes made.")
# Add targeted OCR/layout classification rules.
new_rules = """    # V6: targeted classification for OCR/layout phrasing.
    if re.search(r"\\b(?:following|given)\\s+graph\\b", value):
        return "graph"
    if "diagram" in value and re.search(r"[∥∠Δ△]", value):
        return "geometry"
    if "≠" in value:
        return "algebra"
"""
classify_block = classify_block.replace(
    '    return "other"',
    new_rules + '    return "other"',
    1,
)
source = source[:start] + classify_block + source[end:]
# Give the V6 parser its own function name.
old_function = "def extract_questions_from_pages_v4("
new_function = "def extract_questions_from_pages_v6("
if old_function not in source:
    raise SystemExit("V5 extraction function not found. No files written.")
source = source.replace(old_function, new_function, 1)
if 'def extract_questions_from_pages_v6(' not in source:
    raise SystemExit("V6 function verification failed.")
# Clone the V5 preview builder and redirect it to V6.
preview = v5_preview_path.read_text(encoding="utf-8-sig")
if "question_extractor_v5" not in preview:
    raise SystemExit("V5 preview import not found. No files written.")
preview = preview.replace("question_extractor_v5", "question_extractor_v6")
preview = preview.replace(
    "extract_questions_from_pages_v4",
    "extract_questions_from_pages_v6",
)
preview = preview.replace("question_extraction_v5", "question_extraction_v6")
preview = preview.replace("V5", "V6")
preview = preview.replace("v5", "v6")
if "question_extractor_v6" not in preview:
    raise SystemExit("V6 preview import verification failed.")
v6_parser = parser_dir / "question_extractor_v6.py"
v6_preview = scripts_dir / "preview_question_extraction_v6.py"
v6_parser.write_text(source, encoding="utf-8")
v6_preview.write_text(preview, encoding="utf-8")
print("V6 rebuilt successfully from V5.")
print("Added classification rules:")
print("  - Following/given graph -> graph")
print("  - Diagram with geometric symbols -> geometry")
print("  - Not-equal mathematical expression -> algebra")
print("V5 files unchanged.")
print("Database unchanged.")
