import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.database.connection import SessionLocal
from app.models.extracted_question import ExtractedQuestion
db = SessionLocal()
try:
    rows = (
        db.query(ExtractedQuestion)
        .filter(ExtractedQuestion.document_id == 5)
        .order_by(ExtractedQuestion.id)
        .all()
    )
    print("EXISTING DATABASE QUESTION RECORDS")
    print("=" * 65)
    print("Total records:", len(rows))
    print("\nMODEL COLUMNS")
    for column in ExtractedQuestion.__table__.columns:
        print(column.name, "|", column.type, "| nullable:", column.nullable)
    print("\nFIRST 10 RECORDS")
    for row in rows[:10]:
        print({
            "id": row.id,
            "question_number": row.question_number,
            "parent": row.parent_question_number,
            "subpart": row.subpart,
            "page": row.page_number,
            "type": row.question_type
        })
    print("\nLAST 5 RECORDS")
    for row in rows[-5:]:
        print({
            "id": row.id,
            "question_number": row.question_number,
            "page": row.page_number
        })
    print("\nREAD-ONLY INSPECTION COMPLETE")
finally:
    db.close()
