from pathlib import Path
import re
# Document's active-run FK: defer creation to resolve the circular dependency.
p = Path("app/models/document.py")
s = p.read_text(encoding="utf-8")
old = 'ForeignKey("document_processing_runs.id", ondelete="SET NULL")'
new = (
    'ForeignKey("document_processing_runs.id", '
    'ondelete="SET NULL", '
    'name="fk_documents_active_processing_run_id_document_processing_runs", '
    'use_alter=True)'
)
assert old in s
s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
# Processing run's document FK.
p = Path("app/models/document_processing_run.py")
s = p.read_text(encoding="utf-8")
old = 'ForeignKey("documents.id", ondelete="CASCADE")'
new = (
    'ForeignKey("documents.id", '
    'ondelete="CASCADE", '
    'name="fk_document_processing_runs_document_id_documents")'
)
assert old in s
s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
# Name all newly added output-table foreign keys.
names = {
    "document.py": "fk_document_pages_processing_run_id_document_processing_runs",
    "document_visual_asset.py": "fk_document_visual_assets_processing_run_id_document_processing_runs",
    "document_region.py": "fk_document_regions_processing_run_id_document_processing_runs",
    "extracted_question.py": "fk_extracted_questions_processing_run_id_document_processing_runs",
}
for filename, constraint_name in names.items():
    p = Path("app/models") / filename
    s = p.read_text(encoding="utf-8")
    old = 'ForeignKey("document_processing_runs.id", ondelete="SET NULL")'
    new = (
        'ForeignKey("document_processing_runs.id", '
        'ondelete="SET NULL", '
        f'name="{constraint_name}")'
    )
    if filename == "document.py":
        # Its active-run FK was already updated above.
        assert old in s
        s = s.replace(old, new, 1)
    else:
        assert old in s, filename
        s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8")
# Remove only the unapplied migration generated in the previous step.
migration = Path("migrations/versions/e5c62753c874_add_document_processing_runs.py")
assert migration.exists(), "Expected generated migration was not found."
migration.unlink()
print("Foreign-key definitions corrected.")
print("Circular FK is now deferred.")
print("New foreign keys have explicit names.")
print("Unapplied generated migration removed.")
