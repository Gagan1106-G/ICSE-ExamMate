from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.auth import get_current_student
from app.database.connection import get_db
from app.models.student import Student
from app.models.document import Document
from app.models.document_processing_run import DocumentProcessingRun
from app.models.extracted_question import ExtractedQuestion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.syllabus_version import SyllabusVersion
from app.models.chapter import Chapter
from app.models.topic import Topic
from app.schemas.question_topic_mapping import (
    QuestionTopicMappingDecision,
    QuestionTopicMappingQueueResponse,
)
router = APIRouter(
    prefix="/api/documents",
    tags=["Question Topic Classification"],
)
def _get_owned_document(document_id, student_id, db, for_update=False):
    statement = select(Document).where(
        Document.id == document_id,
        Document.student_id == student_id,
    )
    if for_update:
        statement = statement.with_for_update()
    document = db.scalar(statement)
    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )
    return document
def _question_dict(question):
    return {
        "id": question.id,
        "question_number": question.question_number,
        "parent_question_number": question.parent_question_number,
        "subpart": question.subpart,
        "page_number": question.page_number,
        "question_type": question.question_type,
        "marks": question.marks,
        "question_text": question.question_text,
        "confidence": question.confidence,
    }
def _mapping_dict(mapping, question, topic, chapter):
    return {
        "id": mapping.id,
        "document_id": mapping.document_id,
        "processing_run_id": mapping.processing_run_id,
        "syllabus_version_id": mapping.syllabus_version_id,
        "question": _question_dict(question),
        "topic": {
            "id": topic.id,
            "topic_number": topic.topic_number,
            "title": topic.title,
            "chapter_id": chapter.id,
            "chapter_number": chapter.chapter_number,
            "chapter_title": chapter.title,
        },
        "mapping_kind": mapping.mapping_kind,
        "classification_method": mapping.classification_method,
        "confidence": mapping.confidence,
        "evidence_text": mapping.evidence_text,
        "inherited_from_mapping_id": mapping.inherited_from_mapping_id,
        "review_status": mapping.review_status,
        "reviewed_by_student_id": mapping.reviewed_by_student_id,
        "reviewed_at": mapping.reviewed_at,
        "review_note": mapping.review_note,
    }
@router.get(
    "/{document_id}/topic-mappings",
    response_model=QuestionTopicMappingQueueResponse,
)
def get_question_topic_mapping_queue(
    document_id: int,
    syllabus_version_id: int = Query(..., gt=0),
    review_status: Literal[
        "proposed", "approved", "rejected", "all"
    ] = Query(default="proposed"),
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """
    Return question-to-syllabus mappings for one syllabus version.
    Unclassified questions are returned separately.
    This endpoint never changes extraction or mapping records.
    """
    document = _get_owned_document(
        document_id,
        current_student.id,
        db,
    )
    if document.active_question_run_id is None:
        raise HTTPException(
            status_code=409,
            detail="Document has no active question extraction.",
        )
    run = db.scalar(
        select(DocumentProcessingRun).where(
            DocumentProcessingRun.id == document.active_question_run_id,
            DocumentProcessingRun.document_id == document.id,
            DocumentProcessingRun.status == "succeeded",
        )
    )
    if run is None:
        raise HTTPException(
            status_code=409,
            detail="Active question extraction is unavailable.",
        )
    version = db.get(SyllabusVersion, syllabus_version_id)
    if version is None:
        raise HTTPException(
            status_code=404,
            detail="Syllabus version not found.",
        )
    all_questions = list(
        db.scalars(
            select(ExtractedQuestion)
            .where(
                ExtractedQuestion.document_id == document.id,
                ExtractedQuestion.processing_run_id == run.id,
            )
            .order_by(
                ExtractedQuestion.page_number,
                ExtractedQuestion.id,
            )
        ).all()
    )
    joined_rows = db.execute(
        select(
            QuestionTopicMapping,
            ExtractedQuestion,
            Topic,
            Chapter,
        )
        .join(
            ExtractedQuestion,
            QuestionTopicMapping.extracted_question_id
            == ExtractedQuestion.id,
        )
        .join(
            Topic,
            QuestionTopicMapping.topic_id == Topic.id,
        )
        .join(
            Chapter,
            Topic.chapter_id == Chapter.id,
        )
        .where(
            QuestionTopicMapping.document_id == document.id,
            QuestionTopicMapping.processing_run_id == run.id,
            QuestionTopicMapping.syllabus_version_id
            == syllabus_version_id,
            Chapter.syllabus_version_id == syllabus_version_id,
        )
        .order_by(
            ExtractedQuestion.page_number,
            ExtractedQuestion.id,
            QuestionTopicMapping.id,
        )
    ).all()
    all_mapping_rows = [
        (mapping, question, topic, chapter)
        for mapping, question, topic, chapter in joined_rows
    ]
    mapped_question_ids = {
        mapping.extracted_question_id
        for mapping, _, _, _ in all_mapping_rows
    }
    mapping_items = []
    for mapping, question, topic, chapter in all_mapping_rows:
        if (
            review_status != "all"
            and mapping.review_status != review_status
        ):
            continue
        mapping_items.append(
            _mapping_dict(
                mapping,
                question,
                topic,
                chapter,
            )
        )
    # Topic summary counts all mappings, not only the filtered ones.
    topic_summary = {}
    for mapping, question, topic, chapter in all_mapping_rows:
        key = topic.id
        if key not in topic_summary:
            topic_summary[key] = {
                "topic_id": topic.id,
                "topic_number": topic.topic_number,
                "topic_title": topic.title,
                "chapter_id": chapter.id,
                "chapter_number": chapter.chapter_number,
                "chapter_title": chapter.title,
                "mapping_count": 0,
                "question_ids": set(),
                "direct_count": 0,
                "inherited_count": 0,
                "proposed_count": 0,
                "approved_count": 0,
                "rejected_count": 0,
            }
        item = topic_summary[key]
        item["mapping_count"] += 1
        item["question_ids"].add(question.id)
        if mapping.mapping_kind == "direct":
            item["direct_count"] += 1
        else:
            item["inherited_count"] += 1
        if mapping.review_status == "proposed":
            item["proposed_count"] += 1
        elif mapping.review_status == "approved":
            item["approved_count"] += 1
        elif mapping.review_status == "rejected":
            item["rejected_count"] += 1
    topic_breakdown = []
    for item in topic_summary.values():
        item["question_count"] = len(item.pop("question_ids"))
        topic_breakdown.append(item)
    topic_breakdown.sort(
        key=lambda item: (
            item["chapter_number"],
            item["topic_number"],
        )
    )
    unclassified_questions = []
    for question in all_questions:
        if question.id in mapped_question_ids:
            continue
        reason = (
            "container_heading"
            if question.question_type == "mcq_group"
            else "no_topic_match_yet"
        )
        unclassified_questions.append({
            **_question_dict(question),
            "classification_status": "unclassified",
            "reason": reason,
        })
    status_counts = {
        "proposed": 0,
        "approved": 0,
        "rejected": 0,
    }
    direct_count = 0
    inherited_count = 0
    for mapping, _, _, _ in all_mapping_rows:
        if mapping.review_status in status_counts:
            status_counts[mapping.review_status] += 1
        if mapping.mapping_kind == "direct":
            direct_count += 1
        else:
            inherited_count += 1
    return {
        "document_id": document.id,
        "active_question_run_id": run.id,
        "syllabus_version_id": version.id,
        "review_status_filter": review_status,
        "totals": {
            "total_questions": len(all_questions),
            "mapped_questions": len(mapped_question_ids),
            "unclassified_questions": (
                len(all_questions) - len(mapped_question_ids)
            ),
            "total_mappings": len(all_mapping_rows),
            "direct_mappings": direct_count,
            "inherited_mappings": inherited_count,
            **status_counts,
        },
        "topic_breakdown": topic_breakdown,
        "mappings": mapping_items,
        "unclassified_questions": unclassified_questions,
    }
@router.patch(
    "/{document_id}/topic-mappings/{mapping_id}"
)
def review_question_topic_mapping(
    document_id: int,
    mapping_id: int,
    decision_data: QuestionTopicMappingDecision,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """
    Approve/reject one topic mapping.
    A reviewer may optionally correct the syllabus topic.
    """
    document = _get_owned_document(
        document_id,
        current_student.id,
        db,
        for_update=True,
    )
    if document.active_question_run_id is None:
        raise HTTPException(
            status_code=409,
            detail="Document has no active question extraction.",
        )
    mapping = db.scalar(
        select(QuestionTopicMapping)
        .where(
            QuestionTopicMapping.id == mapping_id,
            QuestionTopicMapping.document_id == document.id,
            QuestionTopicMapping.processing_run_id
            == document.active_question_run_id,
        )
        .with_for_update()
    )
    if mapping is None:
        raise HTTPException(
            status_code=404,
            detail="Topic mapping not found in the active question version.",
        )
    if decision_data.topic_id is not None:
        corrected_topic = db.scalar(
            select(Topic)
            .join(
                Chapter,
                Topic.chapter_id == Chapter.id,
            )
            .where(
                Topic.id == decision_data.topic_id,
                Chapter.syllabus_version_id
                == mapping.syllabus_version_id,
            )
        )
        if corrected_topic is None:
            raise HTTPException(
                status_code=422,
                detail=(
                    "The selected topic does not belong to the mapping's "
                    "syllabus version."
                ),
            )
        duplicate = db.scalar(
            select(QuestionTopicMapping).where(
                QuestionTopicMapping.processing_run_id
                == mapping.processing_run_id,
                QuestionTopicMapping.extracted_question_id
                == mapping.extracted_question_id,
                QuestionTopicMapping.syllabus_version_id
                == mapping.syllabus_version_id,
                QuestionTopicMapping.topic_id
                == decision_data.topic_id,
                QuestionTopicMapping.id != mapping.id,
            )
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=409,
                detail="This question already has a mapping to that topic.",
            )
        if mapping.topic_id != decision_data.topic_id:
            mapping.topic_id = decision_data.topic_id
            mapping.mapping_kind = "direct"
            mapping.classification_method = "manual_review"
            mapping.inherited_from_mapping_id = None
    mapping.review_status = decision_data.decision
    mapping.reviewed_by_student_id = current_student.id
    mapping.reviewed_at = datetime.now(timezone.utc)
    mapping.review_note = (
        (decision_data.note or "").strip() or None
    )
    try:
        db.commit()
        db.refresh(mapping)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save the question-topic review decision.",
        )
    return {
        "document_id": document.id,
        "mapping_id": mapping.id,
        "extracted_question_id": mapping.extracted_question_id,
        "syllabus_version_id": mapping.syllabus_version_id,
        "topic_id": mapping.topic_id,
        "mapping_kind": mapping.mapping_kind,
        "classification_method": mapping.classification_method,
        "review_status": mapping.review_status,
        "reviewed_by_student_id": mapping.reviewed_by_student_id,
        "reviewed_at": mapping.reviewed_at,
        "review_note": mapping.review_note,
    }
