import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import app.models.student
import app.models.document
import app.models.document_processing_run
import app.models.extracted_question
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.extracted_question import ExtractedQuestion
from app.models.document_processing_run import DocumentProcessingRun
from app.services.question_analytics import build_question_analysis
from app.schemas.question_analysis import QuestionAnalysisResponse
db = SessionLocal()
try:
    document = db.get(Document, 7)
    if document is None:
        raise RuntimeError("Document 7 not found.")
    run_id = document.active_question_run_id
    run = db.get(DocumentProcessingRun, run_id)
    if run is None or run.status != "succeeded":
        raise RuntimeError("Active question extraction is not successful.")
    rows = db.query(ExtractedQuestion).filter(
        ExtractedQuestion.document_id == 7,
        ExtractedQuestion.processing_run_id == run_id,
    ).order_by(
        ExtractedQuestion.page_number,
        ExtractedQuestion.id,
    ).all()
    result = build_question_analysis(
        document_id=7,
        run_id=run_id,
        parser_version=run.pipeline_version,
        rows=rows,
    )
    validated = QuestionAnalysisResponse.model_validate(result)
    print("\nDOCUMENT 7 QUESTION ANALYSIS TEST")
    print("=" * 60)
    print("Active run:", validated.active_question_run_id)
    print("Parser:", validated.parser_version)
    print("Total records:", validated.total_records)
    print("Pages:", validated.page_numbers)
    print("\nQUESTION TYPES")
    for item in validated.question_type_breakdown:
        print(f"{item.label}: {item.count}")
    print("\nMARKS DISTRIBUTION")
    for item in validated.marks_distribution:
        print(f"{item.label}: {item.count}")
    print("\nHIERARCHY DEPTH")
    for item in validated.hierarchy_depth_distribution:
        print(f"{item.label}: {item.count}")
    print("\nQUESTION GROUPS")
    for group in validated.question_groups:
        print(
            f"Q{group.group_number}: "
            f"{group.record_count} records, "
            f"pages={group.page_numbers}, "
            f"marked={group.marked_records}, "
            f"unmarked={group.unmarked_records}"
        )
    print("\nCONFIDENCE")
    print(validated.confidence_summary.model_dump())
    print("\nNOTES")
    for note in validated.notes:
        print("-", note)
    assert validated.total_records == len(rows)
    assert validated.total_records == 84
    assert validated.active_question_run_id == run_id
    print("\nANALYSIS TEST PASSED.")
finally:
    db.close()
