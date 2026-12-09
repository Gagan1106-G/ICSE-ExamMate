"""Subject-scoped question-bank loading without the cross-paper report cap.

The analytics endpoints intentionally cap their reports for speed. A practice
paper must not inherit that cap or the question-family aggregation rules, so this
service lists all of the student's currently eligible subject papers first and
then loads each active extraction directly, retaining item-level MCQs.
"""
from __future__ import annotations

from collections import defaultdict
import logging
from typing import Any

from fastapi import HTTPException
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.models.chapter import Chapter
from app.models.document import Document
from app.models.document_processing_run import DocumentProcessingRun
from app.models.extracted_question import ExtractedQuestion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.student import Student
from app.models.subject import Subject
from app.models.syllabus_version import SyllabusVersion
from app.models.topic import Topic
from app.services.cross_paper_analytics import build_question_item_metrics
from app.services.subject_inference import (
    SUBJECT_ALIASES,
    infer_documents_for_subjects,
    load_syllabus_profiles,
    normalize_for_matching,
    paper_subject_code_hint,
)

MAX_QUESTION_BANK_RECORDS = 20000
logger = logging.getLogger(__name__)


def _filename_identifies_subject(filename: str, subject: Subject) -> bool:
    hint = paper_subject_code_hint(filename)
    if hint:
        return hint[0] == (subject.code or "").upper()
    haystack = normalize_for_matching(filename)
    aliases = set(SUBJECT_ALIASES.get((subject.code or "").upper(), ()))
    aliases.update({subject.name, subject.code or ""})
    return any(
        alias and f" {normalize_for_matching(alias)} " in f" {haystack} "
        for alias in aliases
    )


def _document_subject_source(
    document: Document,
    selected_subject: Subject,
    mapped_subjects: set[int],
    accepted_subjects: set[int],
    inferred: dict[int, dict[str, Any]],
) -> tuple[str | None, list[str]]:
    """Return an explicit, explainable subject attribution for one document."""
    # A subject chosen by the student at upload is the authoritative scope.
    if document.subject_id is not None:
        if int(document.subject_id) == int(selected_subject.id):
            return "user_selected", ["subject explicitly selected during upload"]
        return None, []

    if mapped_subjects:
        if selected_subject.id in accepted_subjects:
            return "syllabus_mapping", ["active question-to-topic mapping"]
        # Conflicting reviewed mapping evidence must never be silently overridden.
        return None, []

    if _filename_identifies_subject(document.original_filename, selected_subject):
        hint = paper_subject_code_hint(document.original_filename)
        return "paper_code_inference" if hint else "filename_inference", [hint[1] if hint else document.original_filename]

    candidates = inferred.get(document.id, {})
    candidate = candidates.get(selected_subject.id)
    highest = max(candidates.values(), key=lambda item: float(item.get("score", 0)), default=None)
    if (
        candidate
        and highest
        and int(highest.get("subject_id", -1)) == selected_subject.id
        and float(candidate.get("confidence", 0)) >= 0.62
    ):
        return str(candidate.get("source") or "content_inference"), list(candidate.get("matched_terms") or [])[:8]
    return None, []


def load_subject_question_bank(
    db: Session,
    student: Student,
    subject_id: int,
    document_ids: list[int] | None = None,
    search: str | None = None,
) -> dict[str, Any]:
    selected_subject = db.get(Subject, subject_id)
    if selected_subject is None or not selected_subject.is_active:
        raise HTTPException(status_code=404, detail="Selected subject was not found or is inactive.")

    selected_ids = list(dict.fromkeys(int(value) for value in (document_ids or [])))
    statement = select(Document).where(
        Document.student_id == student.id,
        Document.status == "processed",
        Document.active_processing_run_id.is_not(None),
    ).order_by(Document.created_at.desc())
    if selected_ids:
        owned_ids = set(db.scalars(
            select(Document.id).where(
                Document.student_id == student.id,
                Document.id.in_(selected_ids),
            )
        ).all())
        if owned_ids != set(selected_ids):
            raise HTTPException(status_code=404, detail="One or more selected papers were not found in your account.")
        statement = statement.where(Document.id.in_(selected_ids))

    documents = list(db.scalars(statement).all())
    if not documents:
        return {
            "subject_id": selected_subject.id,
            "subject_name": selected_subject.name,
            "documents_scanned": 0,
            "question_count": 0,
            "documents": [],
            "questions": [],
            "truncated": False,
            "status": "no_eligible_papers",
            "note": "No processed uploads are available for this student and subject selection.",
        }

    # First read existing mapping attribution. Documents already mapped to a
    # syllabus subject do not need content inference, and explicit ICSE paper
    # codes are resolved from the filename. This keeps the practice bank fast
    # and avoids making an optional inference pass a single point of failure.
    profiles: dict[int, dict[str, Any]] = {}
    try:
        profiles = load_syllabus_profiles(db)
    except Exception:
        # PostgreSQL marks the current transaction as failed after a DBAPI
        # exception. Roll it back before attempting safe filename/mapping
        # fallbacks, otherwise the next SELECT will fail with 25P02.
        db.rollback()
        logger.exception("Unable to load syllabus profiles for question bank subject_id=%s", subject_id)

    active_question_documents = [doc for doc in documents if doc.active_question_run_id is not None]
    active_pairs = [(doc.id, doc.active_question_run_id) for doc in active_question_documents]
    pair_predicates = [
        and_(
            QuestionTopicMapping.document_id == document_id,
            QuestionTopicMapping.processing_run_id == run_id,
        )
        for document_id, run_id in active_pairs
    ]
    mapped_subjects_by_document: dict[int, set[int]] = defaultdict(set)
    accepted_subjects_by_document: dict[int, set[int]] = defaultdict(set)
    mapping_rows: list[tuple[int, int, str]] = []
    if pair_predicates:
        mapping_rows = db.execute(
            select(
                QuestionTopicMapping.document_id,
                SyllabusVersion.subject_id,
                QuestionTopicMapping.review_status,
            )
            .join(SyllabusVersion, SyllabusVersion.id == QuestionTopicMapping.syllabus_version_id)
            .where(or_(*pair_predicates))
        ).all()
    for document_id, mapped_subject_id, status in mapping_rows:
        mapped_subjects_by_document[int(document_id)].add(int(mapped_subject_id))
        if status != "rejected":
            accepted_subjects_by_document[int(document_id)].add(int(mapped_subject_id))

    documents_for_inference = [
        document for document in documents
        if document.subject_id is None
        and not mapped_subjects_by_document.get(document.id)
        and not _filename_identifies_subject(document.original_filename, selected_subject)
    ]
    inferred_by_document: dict[int, dict[int, dict[str, Any]]] = {}
    if documents_for_inference and profiles:
        try:
            inferred_by_document, _ = infer_documents_for_subjects(
                db, documents_for_inference, profiles=profiles
            )
        except Exception:
            # A PostgreSQL statement error aborts the transaction until a
            # rollback. Restore the read session before continuing with the
            # authoritative filename/mapping-only path.
            db.rollback()
            # Filename and approved mapping attribution must still work when
            # text inference is unavailable. Do not turn this into a false
            # "no subject papers" state for an official ICSE filename.
            logger.exception(
                "Content inference failed for subject question bank student_id=%s subject_id=%s",
                student.id,
                subject_id,
            )

    source_by_document: dict[int, tuple[str, list[str]]] = {}
    eligible_documents: list[Document] = []
    for document in documents:
        source, evidence = _document_subject_source(
            document,
            selected_subject,
            mapped_subjects_by_document.get(document.id, set()),
            accepted_subjects_by_document.get(document.id, set()),
            inferred_by_document.get(document.id, {}),
        )
        if source:
            eligible_documents.append(document)
            source_by_document[document.id] = (source, evidence)

    question_predicates = [
        and_(
            ExtractedQuestion.document_id == document_id,
            ExtractedQuestion.processing_run_id == run_id,
        )
        for document_id, run_id in active_pairs
        if document_id in source_by_document
    ]
    question_rows: list[tuple[ExtractedQuestion, Document]] = []
    if question_predicates:
        question_rows = db.execute(
            select(ExtractedQuestion, Document)
            .join(Document, Document.id == ExtractedQuestion.document_id)
            .where(or_(*question_predicates), Document.student_id == student.id)
            .order_by(ExtractedQuestion.document_id, ExtractedQuestion.page_number, ExtractedQuestion.id)
            .limit(MAX_QUESTION_BANK_RECORDS + 1)
        ).all()
    truncated = len(question_rows) > MAX_QUESTION_BANK_RECORDS
    question_rows = question_rows[:MAX_QUESTION_BANK_RECORDS]

    question_counts: dict[int, int] = defaultdict(int)
    qids = []
    for question, document in question_rows:
        question_counts[document.id] += 1
        qids.append(question.id)

    topic_by_question: dict[int, tuple[int, str, str, str]] = {}
    if qids:
        topic_rows = db.execute(
            select(
                QuestionTopicMapping.extracted_question_id,
                Topic.id,
                Topic.title,
                Chapter.title,
                QuestionTopicMapping.review_status,
                SyllabusVersion.subject_id,
            )
            .join(Topic, Topic.id == QuestionTopicMapping.topic_id)
            .join(Chapter, Chapter.id == Topic.chapter_id)
            .join(SyllabusVersion, SyllabusVersion.id == QuestionTopicMapping.syllabus_version_id)
            .where(
                QuestionTopicMapping.extracted_question_id.in_(qids),
                QuestionTopicMapping.review_status != "rejected",
                SyllabusVersion.subject_id == selected_subject.id,
            )
        ).all()
        for question_id, topic_id, topic_title, chapter_title, review_status, _subject_id in topic_rows:
            topic_by_question[int(question_id)] = (
                int(topic_id), str(topic_title), str(chapter_title), str(review_status)
            )

    query = " ".join((search or "").casefold().split())
    questions: list[dict[str, Any]] = []
    matched_document_ids: set[int] = set()
    for question, document in question_rows:
        topic = topic_by_question.get(question.id)
        source, _evidence = source_by_document[document.id]
        record = {
            "question_id": int(question.id),
            "document_id": int(document.id),
            "filename": document.original_filename,
            "page_number": int(question.page_number),
            "question_number": question.question_number,
            "parent_question_number": question.parent_question_number,
            "family_question_number": question.parent_question_number or question.question_number,
            "marks": question.marks,
            "question_type": question.question_type,
            "question_text": question.question_text,
            "topic_id": topic[0] if topic else None,
            "topic_title": topic[1] if topic else None,
            "chapter_title": topic[2] if topic else None,
            "mapping_review_status": topic[3] if topic else ("unmapped" if source != "syllabus_mapping" else None),
            "subject_classification_source": source,
            "subject_name": selected_subject.name,
        }
        if query and query not in " ".join((
            str(record["question_text"] or ""), str(record["filename"] or ""),
            str(record["topic_title"] or ""), str(record["chapter_title"] or ""),
            str(record["question_number"] or ""),
        )).casefold():
            continue
        questions.append(record)
        matched_document_ids.add(document.id)

    output_documents = eligible_documents if not query else [doc for doc in eligible_documents if doc.id in matched_document_ids]
    run_ids_for_metadata = [
        int(document.active_question_run_id)
        for document in output_documents
        if document.active_question_run_id is not None
    ]
    parser_version_by_run: dict[int, str] = {}
    if run_ids_for_metadata:
        parser_rows = db.execute(
            select(DocumentProcessingRun.id, DocumentProcessingRun.pipeline_version)
            .where(DocumentProcessingRun.id.in_(run_ids_for_metadata))
        ).all()
        parser_version_by_run = {int(run_id): str(version) for run_id, version in parser_rows}

    mcq_counts: dict[int, int] = defaultdict(int)
    for question, document in question_rows:
        if str(question.question_type or "").casefold() == "mcq":
            mcq_counts[document.id] += 1

    docs_response = []
    for document in output_documents:
        source, evidence = source_by_document[document.id]
        record_count = question_counts.get(document.id, 0)
        if document.active_question_run_id is None:
            extraction_state = "needs_question_extraction"
        elif record_count == 0:
            extraction_state = "active_extraction_empty"
        else:
            extraction_state = "ready"
        docs_response.append({
            "document_id": int(document.id),
            "filename": document.original_filename,
            "page_count": int(document.page_count or 0),
            "file_type": document.file_type,
            "active_question_run_id": document.active_question_run_id,
            "parser_version": parser_version_by_run.get(int(document.active_question_run_id)) if document.active_question_run_id is not None else None,
            "question_record_count": record_count,
            "mcq_item_count": mcq_counts.get(document.id, 0),
            "extraction_state": extraction_state,
            "subject_classification_source": source,
            "subject_evidence": evidence,
        })

    item_metrics = build_question_item_metrics(questions)
    return {
        "subject_id": selected_subject.id,
        "subject_name": selected_subject.name,
        "documents_scanned": len(output_documents),
        "question_count": len(questions),
        **item_metrics,
        "documents": docs_response,
        "questions": questions,
        "truncated": truncated,
        "status": "ready" if output_documents else "no_eligible_papers",
        "note": (
            "Papers are classified before questions are loaded. Each MCQ remains an individual answerable item; question-group headings are excluded. Documents without an active question extraction remain listed with a clear state."
            + (f" Only the first {MAX_QUESTION_BANK_RECORDS} active question records are returned; narrow the selection for a complete export." if truncated else "")
        ),
    }
