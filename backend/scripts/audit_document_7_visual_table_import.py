import sys
import importlib
from pathlib import Path
from sqlalchemy import text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.database.connection import Base, engine
MODULES = [
    "app.models.document",
    "app.models.document_processing_run",
    "app.models.document_region",
    "app.models.document_visual_asset",
    "app.models.extracted_question",
    "app.models.document_visual_crop",
    "app.models.document_question_visual",
    "app.models.document_extracted_table",
    "app.models.document_table_cell",
]
for module in MODULES:
    importlib.import_module(module)
REQUIRED_TABLES = [
    "documents",
    "document_processing_runs",
    "document_regions",
    "document_visual_assets",
    "extracted_questions",
    "document_visual_crops",
    "document_question_visuals",
    "document_extracted_tables",
    "document_table_cells",
]
EXPECTED_CELLS = {
    "doc7_q6ii_frequency": (14, 2),
    "doc7_q7ii_weight_distribution": (18, 2),
    "doc7_q10ii_family_probability": (10, 5),
}
errors = []
def check(condition, message):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {message}")
    if not condition:
        errors.append(message)
def rows(conn, sql, params=None):
    return conn.execute(text(sql), params or {}).mappings().all()
def one(conn, sql, params=None):
    return conn.execute(text(sql), params or {}).mappings().first()
print("\nDOCUMENT 7 POST-IMPORT AUDIT")
print("=" * 65)
# 1. SQLAlchemy metadata registration
print("\n1. MODEL REGISTRATION")
for name in REQUIRED_TABLES:
    check(name in Base.metadata.tables, f"Model registered: {name}")
with engine.connect() as conn:
    # 2. Document and active processing pointers
    print("\n2. DOCUMENT AND ACTIVE RUNS")
    document = one(conn, """
        SELECT id, active_processing_run_id, active_question_run_id
        FROM documents
        WHERE id = 7
    """)
    check(document is not None, "Document 7 exists")
    if document:
        print(f"Active processing run: {document['active_processing_run_id']}")
        print(f"Active question run: {document['active_question_run_id']}")
        check(
            document["active_processing_run_id"] == 7,
            "Document 7 still points to processing run 7"
        )
        check(
            document["active_question_run_id"] == 10,
            "Document 7 still points to question run 10"
        )
    # 3. Processing run status
    print("\n3. PROCESSING RUNS")
    runs = rows(conn, """
        SELECT id, document_id, pipeline_version, trigger,
               status, config_json
        FROM document_processing_runs
        WHERE id IN (7, 10)
        ORDER BY id
    """)
    run_map = {r["id"]: r for r in runs}
    for run_id in (7, 10):
        run = run_map.get(run_id)
        check(run is not None, f"Processing run {run_id} exists")
        if run:
            print(
                f"Run {run_id}: pipeline={run['pipeline_version']}, "
                f"status={run['status']}, config={run['config_json']}"
            )
            check(run["document_id"] == 7, f"Run {run_id} belongs to Document 7")
            check(run["status"] == "succeeded", f"Run {run_id} succeeded")
    # 4. Question extraction baseline
    print("\n4. V7 QUESTION EXTRACTION BASELINE")
    question_stats = one(conn, """
        SELECT COUNT(*) AS total,
               MIN(id) AS min_id,
               MAX(id) AS max_id
        FROM extracted_questions
        WHERE document_id = 7
          AND processing_run_id = 10
    """)
    print(f"Question count: {question_stats['total']}")
    print(f"Question ID range: {question_stats['min_id']}–{question_stats['max_id']}")
    check(question_stats["total"] == 84, "V7 still contains 84 questions")
    check(
        question_stats["min_id"] == 545 and question_stats["max_id"] == 628,
        "V7 question ID range remains 545–628"
    )
    # 5. Visual crops
    print("\n5. VISUAL CROPS")
    crops = rows(conn, """
        SELECT id, source_region_id, source_visual_asset_id,
               page_number, file_path, review_status,
               reviewed_by_student_id, reviewed_at, review_note
        FROM document_visual_crops
        WHERE document_id = 7
          AND processing_run_id = 7
          AND crop_version = 'crop-v1'
        ORDER BY source_region_id
    """)
    print(f"Crop records: {len(crops)}")
    check(len(crops) == 14, "Exactly 14 visual crops imported")
    check(
        len({r["source_region_id"] for r in crops}) == len(crops),
        "No duplicate crop source regions"
    )
    for crop in crops:
        expected_status = "proposed"
        check(
            crop["review_status"] == expected_status,
            f"Crop {crop['id']} has expected status {expected_status}"
        )
        if crop["id"] == 1:
            check(
                crop["reviewed_by_student_id"] is None
                and crop["reviewed_at"] is None
                and crop["review_note"] is None,
                "Crop 1 previous approval metadata was cleared"
            )
        check(
            Path(crop["file_path"]).is_file(),
            f"Crop file exists for region {crop['source_region_id']}"
        )
    # 6. Question-visual associations
    print("\n6. QUESTION-VISUAL ASSOCIATIONS")
    associations = rows(conn, """
        SELECT id, extracted_question_id, source_region_id,
               visual_crop_id, page_number, role,
               association_method, review_status
        FROM document_question_visuals
        WHERE document_id = 7
          AND processing_run_id = 10
        ORDER BY source_region_id
    """)
    print(f"Association records: {len(associations)}")
    check(len(associations) == 15, "Exactly 15 question-visual associations imported")
    association_keys = {
        (r["extracted_question_id"], r["source_region_id"])
        for r in associations
    }
    check(
        len(association_keys) == len(associations),
        "No duplicate question-region associations"
    )
    annotation = [r for r in associations if r["source_region_id"] == 1174]
    check(len(annotation) == 1, "Region 1174 has exactly one association")
    if annotation:
        a = annotation[0]
        check(a["role"] == "graph_annotation", "Region 1174 role is graph_annotation")
        check(a["visual_crop_id"] is None, "Region 1174 has no standalone crop")
    check(
        all(r["review_status"] == "proposed" for r in associations),
        "All associations remain proposed"
    )
    check(
        all(r["association_method"] == "proposal_import" for r in associations),
        "All associations use proposal_import method"
    )
    # 7. Structured tables
    print("\n7. STRUCTURED TABLES")
    tables = rows(conn, """
        SELECT id, table_key, row_count, column_count, review_status
        FROM document_extracted_tables
        WHERE document_id = 7
          AND processing_run_id = 10
        ORDER BY table_key
    """)
    print(f"Structured table records: {len(tables)}")
    check(len(tables) == 3, "Exactly 3 structured tables imported")
    table_keys = {r["table_key"] for r in tables}
    check(
        table_keys == set(EXPECTED_CELLS),
        "All three expected table keys are present"
    )
    check(
        all(r["review_status"] == "proposed" for r in tables),
        "All structured tables remain proposed"
    )
    for table in tables:
        print(
            f"{table['table_key']}: "
            f"rows={table['row_count']}, columns={table['column_count']}"
        )
    # 8. Table cells
    print("\n8. TABLE CELLS")
    cell_stats = rows(conn, """
        SELECT t.table_key,
               COUNT(c.id) AS cell_count,
               COUNT(c.id) FILTER (WHERE c.is_header) AS header_count
        FROM document_extracted_tables t
        LEFT JOIN document_table_cells c
          ON c.extracted_table_id = t.id
        WHERE t.document_id = 7
          AND t.processing_run_id = 10
        GROUP BY t.table_key
        ORDER BY t.table_key
    """)
    cell_map = {
        r["table_key"]: (r["cell_count"], r["header_count"])
        for r in cell_stats
    }
    for key, expected in EXPECTED_CELLS.items():
        actual = cell_map.get(key)
        print(f"{key}: cells={actual}")
        check(actual == expected, f"{key} has expected cells and headers")
    total_cells = sum(r["cell_count"] for r in cell_stats)
    print(f"Total table cells: {total_cells}")
    check(total_cells == 42, "Exactly 42 table cells imported")
    # 9. Duplicate checks
    print("\n9. DUPLICATE CHECKS")
    duplicate_crops = rows(conn, """
        SELECT processing_run_id, source_region_id, crop_version, COUNT(*) AS n
        FROM document_visual_crops
        WHERE document_id = 7 AND processing_run_id = 7
        GROUP BY processing_run_id, source_region_id, crop_version
        HAVING COUNT(*) > 1
    """)
    duplicate_associations = rows(conn, """
        SELECT processing_run_id, extracted_question_id,
               source_region_id, COUNT(*) AS n
        FROM document_question_visuals
        WHERE document_id = 7 AND processing_run_id = 10
        GROUP BY processing_run_id, extracted_question_id, source_region_id
        HAVING COUNT(*) > 1
    """)
    duplicate_tables = rows(conn, """
        SELECT processing_run_id, extracted_question_id,
               table_key, COUNT(*) AS n
        FROM document_extracted_tables
        WHERE document_id = 7 AND processing_run_id = 10
        GROUP BY processing_run_id, extracted_question_id, table_key
        HAVING COUNT(*) > 1
    """)
    check(not duplicate_crops, "No duplicate visual crops")
    check(not duplicate_associations, "No duplicate visual associations")
    check(not duplicate_tables, "No duplicate structured tables")
print("\n" + "=" * 65)
if errors:
    print(f"AUDIT FAILED: {len(errors)} issue(s) found.")
    for error in errors:
        print(f" - {error}")
    raise SystemExit(1)
print("AUDIT PASSED.")
print("All 74 imported records and the V7 question baseline passed checks.")




