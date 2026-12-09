import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select, func
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.document_processing_run import DocumentProcessingRun
from app.models.extracted_question import ExtractedQuestion
db = SessionLocal()
try:
    document = db.get(Document, 7)
    print("\nDOCUMENT 7")
    print("=" * 75)
    print("Active document run:", document.active_processing_run_id)
    print("Active question run:", document.active_question_run_id)
    runs = db.scalars(
        select(DocumentProcessingRun)
        .where(DocumentProcessingRun.document_id == 7)
        .order_by(DocumentProcessingRun.id)
    ).all()
    print("\nPROCESSING RUN HISTORY")
    print("-" * 75)
    for run in runs:
        count = db.scalar(
            select(func.count(ExtractedQuestion.id)).where(
                ExtractedQuestion.document_id == 7,
                ExtractedQuestion.processing_run_id == run.id,
            )
        )
        print({
            "run_id": run.id,
            "version": run.pipeline_version,
            "trigger": run.trigger,
            "status": run.status,
            "question_records": count,
            "config": run.config_json,
        })
    print("\nQUESTION COUNTS BY RUN")
    print("-" * 75)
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
finally:
    db.close()
print("\nREAD-ONLY HISTORY AUDIT COMPLETE")
