"""Create reviewable subject/topic proposals for newly extracted questions.

Only exact topic-title or curated-alias matches are proposed. Proposals are
never auto-approved, and explicitly selected document subjects are authoritative.
"""
from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chapter import Chapter
from app.models.document import Document
from app.models.extracted_question import ExtractedQuestion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.syllabus_version import SyllabusVersion
from app.models.topic import Topic
from app.services.subject_inference import (
    infer_documents_for_subjects,
    infer_topic_for_question,
    load_syllabus_profiles,
)
from app.services.topic_content_matcher import question_family_context

logger = logging.getLogger(__name__)
WRAPPER_TYPES = {"mcq_group", "question_group", "section_heading", "group_heading"}


def propose_topic_mappings_for_questions(
    document: Document,
    questions: list[ExtractedQuestion],
    db: Session,
) -> int:
    """Persist exact-match mapping proposals for the document's active subject.

    Returns the number of proposals inserted. Unclear subject/topic matches stay
    unclassified for review rather than being forced into an unrelated topic.
    """
    if not questions:
        return 0

    profiles = load_syllabus_profiles(db)
    subject_id = int(document.subject_id) if document.subject_id is not None else None

    if subject_id is None:
        inferred, _ = infer_documents_for_subjects(db, [document], profiles=profiles)
        candidates = inferred.get(document.id, {})
        best = max(candidates.values(), key=lambda item: float(item.get("score", 0)), default=None)
        if not best or float(best.get("confidence", 0)) < 0.62:
            return 0
        subject_id = int(best["subject_id"])

    profile = profiles.get(subject_id)
    if not profile or not profile.get("topics"):
        return 0

    question_lookup = {
        (int(document.id), str(question.question_number)): question
        for question in questions
        if question.question_number
    }
    proposed = 0

    for question in questions:
        question_type = str(question.question_type or "").casefold()
        if question_type in WRAPPER_TYPES or not str(question.question_text or "").strip():
            continue

        context = question_family_context(
            document.id,
            question.question_number,
            question.parent_question_number,
            question.question_text,
            question_lookup,
        )
        if len(context.strip()) < 12:
            continue

        match = infer_topic_for_question(context, subject_id, profiles)
        if not match:
            continue

        topic = db.get(Topic, int(match["topic_id"]))
        if topic is None:
            continue
        chapter = db.get(Chapter, topic.chapter_id)
        if chapter is None:
            continue
        version = db.get(SyllabusVersion, chapter.syllabus_version_id)
        if version is None or int(version.subject_id) != subject_id or version.status != "published":
            continue

        mapping = QuestionTopicMapping(
            document_id=document.id,
            processing_run_id=int(question.processing_run_id),
            extracted_question_id=int(question.id),
            syllabus_version_id=int(version.id),
            topic_id=int(topic.id),
            mapping_kind="direct",
            classification_method="content_inference",
            confidence=None,
            evidence_text=(
                "Exact syllabus topic/alias match: "
                + ", ".join(match.get("matched_terms") or [])
                + "\nQuestion-family context: "
                + context[:1200]
            ),
            review_status="proposed",
        )
        db.add(mapping)
        proposed += 1

    if proposed:
        db.flush()
    return proposed
