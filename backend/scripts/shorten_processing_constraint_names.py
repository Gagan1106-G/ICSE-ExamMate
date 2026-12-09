from pathlib import Path
replacements = {
    "fk_document_processing_runs_document_id_documents": "fk_dpr_document_id",
    "fk_document_pages_processing_run_id_document_processing_runs": "fk_dp_run_id",
    "fk_document_regions_processing_run_id_document_processing_runs": "fk_dr_run_id",
    "fk_document_visual_assets_processing_run_id_document_processing_runs": "fk_dva_run_id",
    "fk_documents_active_processing_run_id_document_processing_runs": "fk_docs_active_run",
    "fk_extracted_questions_processing_run_id_document_processing_runs": "fk_eq_run_id",
}
files = [
    Path("app/models/document.py"),
    Path("app/models/document_processing_run.py"),
    Path("app/models/document_visual_asset.py"),
    Path("app/models/document_region.py"),
    Path("app/models/extracted_question.py"),
    Path("migrations/versions/19a21d650ade_add_document_processing_runs.py"),
]
for path in files:
    content = path.read_text(encoding="utf-8")
    for old, new in replacements.items():
        content = content.replace(old, new)
    path.write_text(content, encoding="utf-8")
for name in replacements.values():
    assert len(name) <= 63, f"Constraint name too long: {name}"
print("Constraint names shortened in all model and migration files.")
for old, new in replacements.items():
    print(f"{old} -> {new}")
