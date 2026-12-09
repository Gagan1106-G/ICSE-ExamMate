import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select, func
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.document_processing_run import DocumentProcessingRun
from app.models.extracted_question import ExtractedQuestion
db = SessionLocal()
try:
    document = db.get(Document, 7)
    run = db.get(DocumentProcessingRun, 10)
    rows = list(db.scalars(
        select(ExtractedQuestion)
        .where(
            ExtractedQuestion.document_id == 7,
            ExtractedQuestion.processing_run_id == 10,
        )
        .order_by(ExtractedQuestion.id)
    ).all())
    print("\nV7 FINAL DATABASE AUDIT")
    print("=" * 65)
    print("Active page-processing run:", document.active_processing_run_id)
    print("Active question run:", document.active_question_run_id)
    print("V7 run version:", run.pipeline_version if run else None)
    print("V7 run status:", run.status if run else None)
    print("V7 stored records:", len(rows))
    print("V7 ID range:", (rows[0].id, rows[-1].id) if rows else None)
    print("\nTYPE DISTRIBUTION")
    for kind, count in sorted(Counter(q.question_type for q in rows).items()):
        print(f"{kind:20} {count}")
    print("\nHISTORICAL RECORD COUNTS")
    counts = db.execute(
        select(
            ExtractedQuestion.processing_run_id,
            func.count(ExtractedQuestion.id),
        )
        .where(ExtractedQuestion.document_id == 7)
        .group_by(ExtractedQuestion.processing_run_id)
        .order_by(ExtractedQuestion.processing_run_id)
    ).all()
    for run_id, count in counts:
        print(f"Run {run_id}: {count}")
    print("\nASSERTION–REASON QUESTIONS")
    for q in rows:
        if q.question_number in ("1(x)", "1(xv)"):
            print(f"\n{q.question_number}:")
            print(q.question_text)
    print("\nFINAL CHECKS")
    print("V7 succeeded:", bool(run and run.status == "succeeded"))
    print("V7 active:", document.active_question_run_id == 10)
    print("84 records:", len(rows) == 84)
    print("All records belong to run 10:",
          all(q.processing_run_id == 10 for q in rows))
finally:
    db.close()
