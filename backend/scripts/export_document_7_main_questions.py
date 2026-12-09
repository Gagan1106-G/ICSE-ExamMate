import sys
import re
sys.path.insert(0, ".")
import app.models.student
import app.models.document
import app.models.document_processing_run
import app.models.extracted_question
from app.database.connection import SessionLocal
from app.models.extracted_question import ExtractedQuestion
db = SessionLocal()
try:
    rows = db.query(ExtractedQuestion).filter(
        ExtractedQuestion.document_id == 7,
        ExtractedQuestion.processing_run_id == 10,
    ).order_by(
        ExtractedQuestion.page_number,
        ExtractedQuestion.id,
    ).all()
    print("\nTOP-LEVEL QUESTION CONTENT")
    print("=" * 80)
    selected = [
        r for r in rows
        if len(re.findall(r"\([^)]*\)", r.question_number or "")) <= 1
    ]
    for r in selected:
        print("\n" + "-" * 80)
        print(
            f"QUESTION: {r.question_number} | "
            f"PAGE: {r.page_number} | "
            f"TYPE: {r.question_type} | "
            f"MARKS: {r.marks}"
        )
        print("TEXT:", r.question_text)
    print("\n" + "=" * 80)
    print(f"TOTAL RECORDS: {len(rows)}")
    print(f"DISPLAYED MAIN/MCQ RECORDS: {len(selected)}")
finally:
    db.close()
