import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
with engine.connect() as conn:
    print("\nFINAL EDIT VERIFICATION")
    print("=" * 55)
    header = conn.execute(text("""
        SELECT c.cell_text, c.source_region_ids
        FROM document_table_cells c
        JOIN document_extracted_tables t
          ON t.id = c.extracted_table_id
        WHERE t.document_id = 7
          AND t.processing_run_id = 10
          AND t.table_key = 'doc7_q10ii_family_probability'
          AND c.row_index = 0
          AND c.column_index = 0
    """)).mappings().first()
    print("Q10(ii) header:", dict(header) if header else None)
    crops = conn.execute(text("""
        SELECT id, width, height, review_status,
               reviewed_by_student_id, reviewed_at
        FROM document_visual_crops
        WHERE document_id = 7 AND id IN (1, 9)
        ORDER BY id
    """)).mappings().all()
    for crop in crops:
        print("Crop:", dict(crop))
