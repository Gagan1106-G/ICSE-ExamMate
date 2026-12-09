from datetime import datetime, timezone
import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from app.api.auth import get_current_student
from app.database.connection import get_db
from app.models.student import Student
from app.models.document import Document, DocumentPage
from app.models.chapter import Chapter
from app.models.topic import Topic
from app.models.subject import Subject
from app.services.question_topic_proposer import propose_topic_mappings_for_questions
from app.models.syllabus_version import SyllabusVersion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.document_processing_run import DocumentProcessingRun
from app.models.extracted_question import ExtractedQuestion
from app.schemas.extracted_question import (
    ExtractedQuestionResponse,
    QuestionExtractionRunResponse,
)
from app.services.question_extractor_v8 import extract_questions_from_pages_v8 as extract_questions_from_pages
from app.schemas.question_analysis import QuestionAnalysisResponse
from app.services.question_analytics import build_question_analysis
from app.services.cross_paper_analytics import collect_active_question_records
from app.models.subject import Subject
from app.services.question_topic_proposer import propose_topic_mappings_for_questions
from app.services.subject_question_bank import load_subject_question_bank

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/documents",
    tags=["Question Analysis"],
)
PARSER_VERSION = "question-extractor-v8"
def _get_owned_document(
    document_id: int,
    student_id: int,
    db: Session,
    for_update: bool = False,
):
    statement = select(Document).where(
        Document.id == document_id,
        Document.student_id == student_id,
    )
    if for_update:
        statement = statement.with_for_update()
    document = db.scalar(statement)
    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )
    return document
def _get_question_rows(
    document_id: int,
    run_id: int,
    db: Session,
):
    return list(
        db.scalars(
            select(ExtractedQuestion)
            .where(
                ExtractedQuestion.document_id == document_id,
                ExtractedQuestion.processing_run_id == run_id,
            )
            .order_by(
                ExtractedQuestion.page_number,
                ExtractedQuestion.id,
            )
        ).all()
    )
def _validate_source_and_get_pages(
    document: Document,
    db: Session,
):
    if document.status != "processed":
        raise HTTPException(
            status_code=422,
            detail="Document processing has not completed successfully.",
        )
    source_run_id = document.active_processing_run_id
    if source_run_id is None:
        raise HTTPException(
            status_code=422,
            detail="Document has no active document-processing run.",
        )
    source_run = db.scalar(
        select(DocumentProcessingRun).where(
            DocumentProcessingRun.id == source_run_id,
            DocumentProcessingRun.document_id == document.id,
            DocumentProcessingRun.status == "succeeded",
        )
    )
    if source_run is None:
        raise HTTPException(
            status_code=422,
            detail="The active document-processing run is unavailable or unsuccessful.",
        )
    pages = list(
        db.scalars(
            select(DocumentPage)
            .where(
                DocumentPage.document_id == document.id,
                DocumentPage.processing_run_id == source_run_id,
            )
            .order_by(DocumentPage.page_number)
        ).all()
    )
    if not pages:
        raise HTTPException(
            status_code=422,
            detail="The active document-processing run has no extracted pages.",
        )
    return source_run_id, pages
def _create_question_extraction_version(
    document: Document,
    db: Session,
):
    source_run_id, pages = _validate_source_and_get_pages(document, db)
    run_config = {
        "stage": "question_extraction",
        "parser_version": PARSER_VERSION,
        "source_processing_run_id": source_run_id,
        "source": "document_pages",
    }
    run = DocumentProcessingRun(
        document_id=document.id,
        pipeline_version=PARSER_VERSION,
        trigger="question_extraction",
        status="running",
        config_json=run_config,
    )
    db.add(run)
    db.flush()
    try:
        extracted = extract_questions_from_pages(
            document.id,
            pages,
        )
        if not extracted:
            raise ValueError(
                "The parser returned zero questions. "
                "The previous active extraction was not changed."
            )
        rows = [
            ExtractedQuestion(
                **item,
                processing_run_id=run.id,
            )
            for item in extracted
        ]
        db.add_all(rows)
        db.flush()
        # Create conservative, reviewable topic suggestions during extraction.
        # A failed suggestion pass must not discard otherwise successful questions.
        mapping_proposal_count = 0
        try:
            with db.begin_nested():
                mapping_proposal_count = propose_topic_mappings_for_questions(
                    document, rows, db
                )
        except Exception:
            logger.exception(
                "Topic proposal generation failed for document_id=%s run_id=%s",
                document.id, run.id,
            )
            mapping_proposal_count = 0

        run.status = "succeeded"
        run.completed_at = datetime.now(timezone.utc)
        run.config_json = {
            **run_config,
            "record_count": len(rows),
            "topic_mapping_proposal_count": mapping_proposal_count,
        }
        # Only the question pointer changes.
        # The active document-processing run remains untouched.
        document.active_question_run_id = run.id
        db.commit()
        for row in rows:
            db.refresh(row)
        return rows
    except Exception as exc:
        db.rollback()
        # Preserve a failed-run audit entry. The previous active
        # question version remains selected because its pointer
        # was not committed.
        failed_run = DocumentProcessingRun(
            document_id=document.id,
            pipeline_version=PARSER_VERSION,
            trigger="question_extraction",
            status="failed",
            config_json=run_config,
            error_message=str(exc)[:4000],
            completed_at=datetime.now(timezone.utc),
        )
        db.add(failed_run)
        db.commit()
        raise HTTPException(
            status_code=500,
            detail=(
                "Question extraction failed. "
                "The previously active question version was preserved."
            ),
        ) from exc


@router.get("/question-bank")
def search_subject_question_bank(
    subject_id: int | None = None,
    search: str | None = None,
    document_ids: list[int] | None = None,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """Return the selected subject's papers and raw active question items.

    This endpoint deliberately does not use the 500-record cap used by
    cross-paper analytics. The practice-paper builder needs item-level MCQs and
    all selected source papers, not question-family report samples.
    """
    if subject_id is None:
        raise HTTPException(status_code=422, detail="Select a subject to load its question bank.")
    try:
        return load_subject_question_bank(
            db=db,
            student=current_student,
            subject_id=subject_id,
            document_ids=document_ids,
            search=search,
        )
    except HTTPException:
        raise
    except Exception as exc:
        # Ensure an aborted PostgreSQL transaction does not remain attached to
        # the request-scoped session when the service raises unexpectedly.
        db.rollback()
        logger.exception(
            "Subject question-bank failed for student_id=%s subject_id=%s documents=%s",
            current_student.id,
            subject_id,
            document_ids,
        )
        raise HTTPException(
            status_code=500,
            detail="The subject question bank could not be loaded. Check the backend terminal for the Subject question-bank error log.",
        ) from exc

@router.get("/search-questions")
def search_all_subject_questions(
    search: str | None = Query(default=None, max_length=300),
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """Search active extracted question records across every subject owned by this student."""
    statement = (
        select(ExtractedQuestion, Document)
        .join(Document, Document.id == ExtractedQuestion.document_id)
        .where(
            Document.student_id == current_student.id,
            Document.status == "processed",
            Document.active_question_run_id == ExtractedQuestion.processing_run_id,
        )
        .order_by(Document.created_at.desc(), ExtractedQuestion.page_number, ExtractedQuestion.id)
    )
    if search and search.strip():
        term = f"%{search.strip()}%"
        statement = statement.where(or_(ExtractedQuestion.question_text.ilike(term), Document.original_filename.ilike(term)))
    rows = db.execute(statement.limit(500)).all()
    question_ids = [question.id for question, _document in rows]
    topic_by_question: dict[int, dict[str, object]] = {}
    if question_ids:
        mapping_rows = db.execute(
            select(QuestionTopicMapping, Topic, Chapter, SyllabusVersion, Subject)
            .join(Topic, Topic.id == QuestionTopicMapping.topic_id)
            .join(Chapter, Chapter.id == Topic.chapter_id)
            .join(SyllabusVersion, SyllabusVersion.id == QuestionTopicMapping.syllabus_version_id)
            .join(Subject, Subject.id == SyllabusVersion.subject_id)
            .where(QuestionTopicMapping.extracted_question_id.in_(question_ids), QuestionTopicMapping.review_status != "rejected")
            .order_by(QuestionTopicMapping.review_status.desc(), QuestionTopicMapping.confidence.desc())
        ).all()
        for mapping, topic, chapter, _version, subject in mapping_rows:
            topic_by_question.setdefault(mapping.extracted_question_id, {
                "topic_title": topic.title, "chapter_title": chapter.title,
                "mapping_review_status": mapping.review_status, "mapped_subject_id": subject.id,
                "mapped_subject_name": subject.name,
            })
    documents = {document.id: document for _question, document in rows}
    questions = []
    for question, document in rows:
        mapping = topic_by_question.get(question.id, {})
        explicit_subject = db.get(Subject, document.subject_id) if document.subject_id else None
        subject_name = explicit_subject.name if explicit_subject else mapping.get("mapped_subject_name")
        questions.append({
            "question_id": question.id, "document_id": document.id,
            "filename": document.original_filename, "page_number": question.page_number,
            "question_number": question.question_number, "family_question_number": question.parent_question_number or question.question_number,
            "marks": question.marks, "question_type": question.question_type,
            "question_text": question.question_text, "topic_title": mapping.get("topic_title"),
            "chapter_title": mapping.get("chapter_title"),
            "mapping_review_status": mapping.get("mapping_review_status"),
            "subject_classification_source": "user_selected" if explicit_subject else ("syllabus_mapping" if mapping else "unclassified"),
            "subject_name": subject_name or "Subject not confirmed",
        })
    return {
        "subject_id": None, "subject_name": "All subjects",
        "documents_scanned": len(documents), "question_count": len(questions),
        "documents": [{"document_id": document.id, "filename": document.original_filename, "page_count": document.page_count, "file_type": document.file_type, "active_question_run_id": document.active_question_run_id} for document in documents.values()],
        "questions": questions, "truncated": len(rows) >= 500, "status": "ready" if questions else "no_eligible_papers",
        "note": "Search covers active extracted questions from all processed uploads. Subject labels come from the upload assignment or available syllabus mappings; unconfirmed labels are shown explicitly.",
    }


@router.post(
    "/{document_id}/extract-questions",
    response_model=list[ExtractedQuestionResponse],
)
def extract_document_questions(
    document_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """
    Create the first question extraction if none exists.
    Otherwise return the currently active question extraction.
    Repeated requests are idempotent.
    """
    document = _get_owned_document(
        document_id,
        current_student.id,
        db,
        for_update=True,
    )
    if document.active_question_run_id is not None:
        active_run = db.scalar(
            select(DocumentProcessingRun).where(
                DocumentProcessingRun.id == document.active_question_run_id,
                DocumentProcessingRun.document_id == document.id,
                DocumentProcessingRun.status == "succeeded",
            )
        )
        rows = _get_question_rows(
            document.id,
            document.active_question_run_id,
            db,
        )
        if active_run is not None and rows:
            return rows
        raise HTTPException(
            status_code=409,
            detail=(
                "The active question extraction pointer is invalid or "
                "has no records. Use the version history to investigate."
            ),
        )
    return _create_question_extraction_version(document, db)
@router.post(
    "/{document_id}/extract-questions/new-version",
    response_model=list[ExtractedQuestionResponse],
)
def create_new_question_extraction_version(
    document_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """
    Always create a new question-extraction version.
    Previous versions remain stored.
    """
    document = _get_owned_document(
        document_id,
        current_student.id,
        db,
        for_update=True,
    )
    return _create_question_extraction_version(document, db)
@router.get(
    "/{document_id}/question-extraction-runs",
    response_model=list[QuestionExtractionRunResponse],
)
def get_question_extraction_versions(
    document_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    document = _get_owned_document(
        document_id,
        current_student.id,
        db,
    )
    question_run_ids = (
        select(ExtractedQuestion.processing_run_id)
        .where(
            ExtractedQuestion.document_id == document.id,
            ExtractedQuestion.processing_run_id.is_not(None),
        )
        .distinct()
    )
    return list(
        db.scalars(
            select(DocumentProcessingRun)
            .where(
                DocumentProcessingRun.document_id == document.id,
                DocumentProcessingRun.id.in_(question_run_ids),
            )
            .order_by(DocumentProcessingRun.created_at.desc())
        ).all()
    )
@router.post(
    "/{document_id}/questions/activate/{run_id}",
    response_model=list[ExtractedQuestionResponse],
)
def activate_question_extraction_version(
    document_id: int,
    run_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """
    Switch the active question version to an existing successful run.
    The document's active page-processing run is not changed.
    """
    document = _get_owned_document(
        document_id,
        current_student.id,
        db,
        for_update=True,
    )
    target_run = db.scalar(
        select(DocumentProcessingRun).where(
            DocumentProcessingRun.id == run_id,
            DocumentProcessingRun.document_id == document.id,
            DocumentProcessingRun.status == "succeeded",
        )
    )
    if target_run is None:
        raise HTTPException(
            status_code=404,
            detail="Successful question extraction version not found.",
        )
    rows = _get_question_rows(
        document.id,
        run_id,
        db,
    )
    if not rows:
        raise HTTPException(
            status_code=409,
            detail="This processing run has no stored question records.",
        )
    document.active_question_run_id = run_id
    db.commit()
    return rows
@router.get(
    "/{document_id}/questions",
    response_model=list[ExtractedQuestionResponse],
)
def get_document_questions(
    document_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    document = _get_owned_document(
        document_id,
        current_student.id,
        db,
    )
    if document.active_question_run_id is None:
        return []
    return _get_question_rows(
        document.id,
        document.active_question_run_id,
        db,
    )
@router.get(
    "/{document_id}/question-analysis",
    response_model=QuestionAnalysisResponse,
)
def get_document_question_analysis(
    document_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """
    Analyze the currently active question extraction.
    Read-only:
    - Does not create a processing run.
    - Does not rerun the parser.
    - Does not change the active extraction pointer.
    - Does not modify extracted question records.
    """
    document = _get_owned_document(
        document_id,
        current_student.id,
        db,
    )
    run_id = document.active_question_run_id
    if run_id is None:
        raise HTTPException(
            status_code=409,
            detail="Document has no active question extraction.",
        )
    active_run = db.scalar(
        select(DocumentProcessingRun).where(
            DocumentProcessingRun.id == run_id,
            DocumentProcessingRun.document_id == document.id,
            DocumentProcessingRun.status == "succeeded",
        )
    )
    if active_run is None:
        raise HTTPException(
            status_code=409,
            detail="The active question extraction is unavailable.",
        )
    rows = _get_question_rows(
        document.id,
        run_id,
        db,
    )
    if not rows:
        raise HTTPException(
            status_code=409,
            detail="The active question extraction has no records.",
        )
    return build_question_analysis(
        document_id=document.id,
        run_id=run_id,
        parser_version=active_run.pipeline_version,
        rows=rows,
    )

