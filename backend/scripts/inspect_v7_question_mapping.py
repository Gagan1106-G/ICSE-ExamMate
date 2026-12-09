import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
with engine.connect() as conn:
    rows = conn.execute(text("""
        SELECT id, page_number, question_number, parent_question_number,
               subpart, question_type
        FROM extracted_questions
        WHERE document_id = 7 AND processing_run_id = 10
        ORDER BY page_number, id
    """))
    for row in rows:
        print(dict(row._mapping))
