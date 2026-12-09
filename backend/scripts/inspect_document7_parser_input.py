import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.document import DocumentPage
from app.models.extracted_question import ExtractedQuestion
db = SessionLocal()
try:
    pages = db.scalars(
        select(DocumentPage)
        .where(
            DocumentPage.document_id == 7,
            DocumentPage.processing_run_id == 7
        )
        .order_by(DocumentPage.page_number)
    ).all()
    print("\nDOCUMENT 7 — ORIGINAL PAGE TEXT")
    print("=" * 90)
    for page in pages:
        print(f"\n{'=' * 30} PAGE {page.page_number} {'=' * 30}")
        for index, line in enumerate(page.extracted_text.splitlines(), 1):
            line = line.strip()
            if line:
                print(f"{index:03}: {line}")
    questions = db.scalars(
        select(ExtractedQuestion)
        .where(
            ExtractedQuestion.document_id == 7,
            ExtractedQuestion.processing_run_id == 8
        )
        .order_by(
            ExtractedQuestion.page_number,
            ExtractedQuestion.id
        )
    ).all()
    print("\n\nRUN 8 — CURRENT EXTRACTION STRUCTURE")
    print("=" * 90)
    for q in questions:
        print(
            f"{q.question_number:12} | "
            f"{q.question_type:16} | "
            f"parent={str(q.parent_question_number):12} | "
            f"marks={str(q.marks):4} | "
            f"page={q.page_number:2} | "
            f"{q.question_text[:180]}"
        )
finally:
    db.close()
