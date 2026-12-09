from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select, func
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.document_processing_run import DocumentProcessingRun
from app.models.extracted_question import ExtractedQuestion
print("\n===== EXTRACTED QUESTION MODEL =====")
print(Path("app/models/extracted_question.py").read_text(encoding="utf-8"))
print("\n===== API RESPONSE SCHEMA =====")
print(Path("app/schemas/extracted_question.py").read_text(encoding="utf-8"))
print("\n===== V6 PREVIEW RECORD FIELDS =====")
preview = json.loads(
    Path("scripts/question_extraction_v6_document_7_preview.json")
    .read_text(encoding="utf-8")
)
questions = preview["questions"]
print("Record count:", len(questions))
print("First record fields:", sorted(questions[0].keys()))
all_keys = sorted({key for question in questions for key in question})
print("All record fields:", all_keys)
print("\n===== CURRENT ACTIVE QUESTION RUN =====")
db = SessionLocal()
try:
    document = db.get(Document, 7)
    if document is None:
        print("Document 7 not found.")
    else:
        print("Document ID:", document.id)
        print("Active document-processing run:", document.active_processing_run_id)
        print("Active question run:", document.active_question_run_id)
        if document.active_question_run_id is not None:
            run = db.get(
                DocumentProcessingRun,
                document.active_question_run_id,
            )
            print("Active question run details:")
            if run:
                print("  Run ID:", run.id)
                print("  Version:", run.pipeline_version)
                print("  Status:", run.status)
                count = db.scalar(
                    select(func.count(ExtractedQuestion.id)).where(
                        ExtractedQuestion.document_id == document.id,
                        ExtractedQuestion.processing_run_id == run.id,
                    )
                )
                print("  Stored question records:", count)
            else:
                print("  Run record not found.")
finally:
    db.close()
print("\nREAD-ONLY INSPECTION COMPLETE")

