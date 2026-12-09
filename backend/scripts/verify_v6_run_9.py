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
    run = db.get(DocumentProcessingRun, 9)
    print("\nV6 DATABASE VERIFICATION")
    print("=" * 70)
    print("Document active processing run:", document.active_processing_run_id)
    print("Document active question run:", document.active_question_run_id)
    if run:
        print("Run 9 version:", run.pipeline_version)
        print("Run 9 trigger:", run.trigger)
        print("Run 9 status:", run.status)
        print("Run 9 config:", run.config_json)
    rows = list(db.scalars(
        select(ExtractedQuestion)
        .where(
            ExtractedQuestion.document_id == 7,
            ExtractedQuestion.processing_run_id == 9,
        )
        .order_by(ExtractedQuestion.page_number, ExtractedQuestion.id)
    ).all())
    print("\nV6 RECORDS")
    print("-" * 70)
    print("Count:", len(rows))
    print("ID range:", (rows[0].id, rows[-1].id) if rows else None)
    print("Records with marks:", sum(q.marks is not None for q in rows))
    print("Unique question numbers:", len({q.question_number for q in rows}))
    print("\nTYPE DISTRIBUTION")
    for kind, count in sorted(Counter(q.question_type for q in rows).items()):
        print(f"{kind:20} {count}")
    print("\nHISTORICAL RUN COUNTS")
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
        print(f"Run {run_id}: {count} records")
    print("\nMCQ OPTION REVIEW")
    for q in rows:
        if q.question_number in ("1(x)", "1(xv)"):
            print(f"\n{q.question_number}:")
            print(q.question_text)
    print("\nFINAL CHECKS")
    print("Run 9 succeeded:", bool(run and run.status == "succeeded"))
    print("V6 is active:", document.active_question_run_id == 9)
    print("Exactly 84 V6 rows:", len(rows) == 84)
    print("All rows belong to run 9:",
          all(q.processing_run_id == 9 for q in rows))
finally:
    db.close()
