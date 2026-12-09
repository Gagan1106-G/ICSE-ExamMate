import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
with engine.connect() as conn:
    print("\nCROP REVIEW STATUS COUNTS")
    print("=" * 55)
    counts = conn.execute(text("""
        SELECT review_status, COUNT(*) AS total
        FROM document_visual_crops
        WHERE document_id = 7
          AND processing_run_id = 7
        GROUP BY review_status
        ORDER BY review_status
    """)).mappings().all()
    for row in counts:
        print(dict(row))
    print("\nALL DOCUMENT 7 CROPS")
    print("=" * 55)
    crops = conn.execute(text("""
        SELECT id, source_region_id, processing_run_id,
               review_status, reviewed_by_student_id,
               reviewed_at, review_note
        FROM document_visual_crops
        WHERE document_id = 7
        ORDER BY id
    """)).mappings().all()
    for row in crops:
        print(dict(row))
    print("\nASSOCIATION REFERENCING CROP 1")
    print("=" * 55)
    association = conn.execute(text("""
        SELECT id, extracted_question_id, source_region_id,
               visual_crop_id, review_status
        FROM document_question_visuals
        WHERE visual_crop_id = 1
    """)).mappings().all()
    for row in association:
        print(dict(row))
