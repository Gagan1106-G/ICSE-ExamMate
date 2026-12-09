from pathlib import Path
p = Path("migrations/versions/19a21d650ade_add_document_processing_runs.py")
s = p.read_text(encoding="utf-8")
# The Alembic operation already runs after both tables exist.
s = s.replace(", use_alter=True)", ")")
marker = """    op.create_foreign_key('fk_extracted_questions_processing_run_id_document_processing_runs', 'extracted_questions', 'document_processing_runs', ['processing_run_id'], ['id'], ondelete='SET NULL')
"""
assert marker in s
assert "LEGACY PROCESSING RUN BACKFILL" not in s
backfill = marker + '''
    # LEGACY PROCESSING RUN BACKFILL
    # Preserve existing document outputs and associate them with one
    # historical processing run per document.
    connection = op.get_bind()
    documents = connection.execute(
        sa.text("""
            SELECT id, status, created_at
            FROM documents
            ORDER BY id
        """)
    ).mappings().all()
    for document in documents:
        legacy_status = (
            "succeeded"
            if document["status"] == "processed"
            else "failed"
        )
        legacy_error = (
            None
            if legacy_status == "succeeded"
            else (
                "Legacy processing outcome inferred from document status: "
                + str(document["status"])
            )
        )
        run_id = connection.execute(
            sa.text("""
                INSERT INTO document_processing_runs (
                    document_id,
                    pipeline_version,
                    trigger,
                    status,
                    config_json,
                    error_message,
                    started_at,
                    completed_at,
                    created_at
                )
                VALUES (
                    :document_id,
                    'legacy-unversioned',
                    'legacy',
                    :status,
                    NULL,
                    :error_message,
                    :created_at,
                    :created_at,
                    :created_at
                )
                RETURNING id
            """),
            {
                "document_id": document["id"],
                "status": legacy_status,
                "error_message": legacy_error,
                "created_at": document["created_at"],
            },
        ).scalar_one()
        for table_name in (
            "document_pages",
            "document_visual_assets",
            "document_regions",
            "extracted_questions",
        ):
            connection.execute(
                sa.text(
                    f"""
                    UPDATE {table_name}
                    SET processing_run_id = :run_id
                    WHERE document_id = :document_id
                    """
                ),
                {
                    "run_id": run_id,
                    "document_id": document["id"],
                },
            )
        if legacy_status == "succeeded":
            connection.execute(
                sa.text("""
                    UPDATE documents
                    SET active_processing_run_id = :run_id
                    WHERE id = :document_id
                """),
                {
                    "run_id": run_id,
                    "document_id": document["id"],
                },
            )
'''
s = s.replace(marker, backfill, 1)
p.write_text(s, encoding="utf-8")
print("Legacy processing-run backfill added.")
print("Migration updated:", p)
