from pathlib import Path
from datetime import datetime
path = Path("app/api/question_analysis.py")
source = path.read_text(encoding="utf-8-sig")
old_import = (
    "from app.services.question_extractor "
    "import extract_questions_from_pages"
)
new_import = (
    "from app.services.question_extractor_v6 "
    "import extract_questions_from_pages_v6 "
    "as extract_questions_from_pages"
)
old_version = 'PARSER_VERSION = "question-extractor-v3"'
new_version = 'PARSER_VERSION = "question-extractor-v6"'
if source.count(old_import) != 1:
    raise SystemExit("Expected V3 import not found exactly once. No changes made.")
if source.count(old_version) != 1:
    raise SystemExit("Expected V3 version label not found exactly once. No changes made.")
updated = source.replace(old_import, new_import, 1)
updated = updated.replace(old_version, new_version, 1)
backup = path.with_name(
    f"question_analysis.py.backup_pre_v6_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
)
backup.write_text(source, encoding="utf-8")
path.write_text(updated, encoding="utf-8")
print("API updated to V6.")
print("Backup:", backup)
print("Parser version:", new_version)
print("No database changes made.")
