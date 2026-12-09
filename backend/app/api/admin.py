from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from app.api.auth import get_current_reviewer
from app.database.connection import get_db
from app.models.student import Student
from app.models.subject import Subject
from app.models.document import Document
from app.models.document_processing_run import DocumentProcessingRun
from app.models.extracted_question import ExtractedQuestion
from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_question_visual import DocumentQuestionVisual
from app.models.document_extracted_table import DocumentExtractedTable
router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
)
def _count(db: Session, statement):
    return db.scalar(statement) or 0
def _active_review_counts(db: Session, model, active_run_column):
    rows = db.execute(
        select(model.review_status, func.count(model.id))
        .join(
            Document,
            (Document.id == model.document_id)
            & (active_run_column == model.processing_run_id),
        )
        .group_by(model.review_status)
    ).all()
    counts = {
        "proposed": 0,
        "approved": 0,
        "rejected": 0,
    }
    for status, total in rows:
        counts[status] = total
    counts["total"] = sum(counts.values())
    return counts
@router.get("/dashboard-summary")
def get_admin_dashboard_summary(
    current_reviewer: Student = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    document_status_rows = db.execute(
        select(Document.status, func.count(Document.id))
        .group_by(Document.status)
    ).all()
    classification_rows = db.execute(
        select(
            Document.subject_classification_status,
            func.count(Document.id),
        )
        .group_by(Document.subject_classification_status)
    ).all()
    document_statuses = {
        status: total for status, total in document_status_rows
    }
    classification_statuses = {
        status: total for status, total in classification_rows
    }
    return {
        "total_students": _count(
            db, select(func.count(Student.id))
        ),
        "active_students": _count(
            db,
            select(func.count(Student.id)).where(Student.is_active.is_(True)),
        ),
        "total_documents": _count(
            db, select(func.count(Document.id))
        ),
        "document_statuses": document_statuses,
        "subject_classification_statuses": classification_statuses,
        "total_questions": _count(
            db, select(func.count(ExtractedQuestion.id))
        ),
        "total_processing_runs": _count(
            db, select(func.count(DocumentProcessingRun.id))
        ),
        "review_pending": {
            "visual_crops": _active_review_counts(
                db,
                DocumentVisualCrop,
                Document.active_processing_run_id,
            )["proposed"],
            "question_visual_associations": _active_review_counts(
                db,
                DocumentQuestionVisual,
                Document.active_question_run_id,
            )["proposed"],
            "structured_tables": _active_review_counts(
                db,
                DocumentExtractedTable,
                Document.active_question_run_id,
            )["proposed"],
        },
        "viewer": {
            "id": current_reviewer.id,
            "role": current_reviewer.role,
        },
    }
@router.get("/documents")
def get_all_documents(
    status: str | None = Query(default=None, max_length=30),
    subject_id: int | None = Query(default=None, ge=1),
    classification_status: str | None = Query(
        default=None, max_length=30
    ),
    search: str | None = Query(default=None, max_length=200),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    current_reviewer: Student = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    statement = (
        select(
            Document,
            Student.full_name,
            Student.email,
            Subject.name,
        )
        .join(Student, Document.student_id == Student.id)
        .outerjoin(Subject, Document.subject_id == Subject.id)
    )
    count_statement = (
        select(func.count(Document.id))
        .join(Student, Document.student_id == Student.id)
        .outerjoin(Subject, Document.subject_id == Subject.id)
    )
    filters = []
    if status:
        filters.append(Document.status == status)
    if subject_id is not None:
        filters.append(Document.subject_id == subject_id)
    if classification_status:
        filters.append(
            Document.subject_classification_status == classification_status
        )
    if search:
        term = f"%{search.strip()}%"
        filters.append(
            or_(
                Document.original_filename.ilike(term),
                Student.full_name.ilike(term),
                Student.email.ilike(term),
            )
        )
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = _count(db, count_statement)
    rows = db.execute(
        statement
        .order_by(Document.created_at.desc(), Document.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    items = []
    for document, student_name, student_email, subject_name in rows:
        items.append({
            "id": document.id,
            "original_filename": document.original_filename,
            "file_type": document.file_type,
            "document_type": document.document_type,
            "status": document.status,
            "file_size": document.file_size,
            "page_count": document.page_count,
            "student_id": document.student_id,
            "student_name": student_name,
            "student_email": student_email,
            "subject_id": document.subject_id,
            "subject_name": subject_name,
            "subject_classification_source": (
                document.subject_classification_source
            ),
            "subject_classification_status": (
                document.subject_classification_status
            ),
            "subject_confidence": document.subject_confidence,
            "active_processing_run_id": document.active_processing_run_id,
            "active_question_run_id": document.active_question_run_id,
            "created_at": document.created_at,
        })
    return {
        "items": items,
        "pagination": {
            "total": total,
            "offset": offset,
            "limit": limit,
            "has_more": offset + len(items) < total,
        },
    }
@router.get("/review-summary")
def get_admin_review_summary(
    current_reviewer: Student = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    crops = _active_review_counts(
        db,
        DocumentVisualCrop,
        Document.active_processing_run_id,
    )
    associations = _active_review_counts(
        db,
        DocumentQuestionVisual,
        Document.active_question_run_id,
    )
    tables = _active_review_counts(
        db,
        DocumentExtractedTable,
        Document.active_question_run_id,
    )
    return {
        "visual_crops": crops,
        "question_visual_associations": associations,
        "structured_tables": tables,
        "totals": {
            "proposed": (
                crops["proposed"]
                + associations["proposed"]
                + tables["proposed"]
            ),
            "approved": (
                crops["approved"]
                + associations["approved"]
                + tables["approved"]
            ),
            "rejected": (
                crops["rejected"]
                + associations["rejected"]
                + tables["rejected"]
            ),
            "all": crops["total"] + associations["total"] + tables["total"],
        },
    }
