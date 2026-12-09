from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.api.auth import get_current_student
from app.models.student import Student
from app.models.subject import Subject
from app.models.topic import Topic
from app.models.chapter import Chapter
from app.models.syllabus_version import SyllabusVersion
from app.models.document import Document, DocumentPage
from app.models.document_processing_run import DocumentProcessingRun
from app.models.extracted_question import ExtractedQuestion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.services.subject_inference import (
    infer_documents_for_subjects,
    load_syllabus_profiles,
    normalize_for_matching,
    paper_subject_code_hint,
)
from app.services.topic_content_matcher import (
    build_topic_match_phrases,
    focused_source_excerpt,
    match_topic_phrases,
    matched_topic_evidence,
    question_family_context,
)
import re
import logging
from app.models.subtopic import Subtopic
from app.models.learning_content import LearningContent
from app.models.learning_example import LearningExample
from app.models.practice_question import PracticeQuestion
from app.models.learning_resource import LearningResource
from app.schemas.learning import (
    TopicLearningResponse,
    PracticeAnswerSubmission,
    PracticeAnswerResult,
)
logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/topics",
    tags=["Topic Learning"],
)
@router.get(
    "/{topic_id}/learning",
    response_model=TopicLearningResponse,
)
def get_topic_learning(
    topic_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(
            status_code=404,
            detail="Topic not found.",
        )
    subtopics = db.scalars(
        select(Subtopic)
        .where(Subtopic.topic_id == topic_id)
        .order_by(Subtopic.subtopic_number)
    ).all()
    lessons = db.scalars(
        select(LearningContent)
        .where(LearningContent.topic_id == topic_id)
        .order_by(LearningContent.display_order)
    ).all()
    # Only reviewed examples are visible to students.
    examples = db.scalars(
        select(LearningExample)
        .where(
            LearningExample.topic_id == topic_id,
            LearningExample.review_status == "approved",
            LearningExample.solution_status == "ready",
        )
        .order_by(LearningExample.display_order)
    ).all()
    # Only reviewed practice questions are visible to students.
    questions = db.scalars(
        select(PracticeQuestion)
        .where(
            PracticeQuestion.topic_id == topic_id,
            PracticeQuestion.review_status == "approved",
            PracticeQuestion.solution_status == "ready",
        )
        .order_by(PracticeQuestion.id)
    ).all()
    resources = db.scalars(
        select(LearningResource)
        .where(LearningResource.topic_id == topic_id)
        .order_by(LearningResource.display_order)
    ).all()
    return {
        "id": topic.id,
        "chapter_id": topic.chapter_id,
        "topic_number": topic.topic_number,
        "title": topic.title,
        "description": topic.description,
        "subtopics": subtopics,
        "lessons": lessons,
        "examples": examples,
        "practice_questions": questions,
        "resources": resources,
    }
@router.post(
    "/{topic_id}/practice/{question_id}/submit",
    response_model=PracticeAnswerResult,
)
def submit_practice_answer(
    topic_id: int,
    question_id: int,
    submission: PracticeAnswerSubmission,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(
            status_code=404,
            detail="Topic not found.",
        )
    question = db.scalar(
        select(PracticeQuestion).where(
            PracticeQuestion.id == question_id,
            PracticeQuestion.topic_id == topic_id,
            PracticeQuestion.review_status == "approved",
        )
    )
    if not question:
        raise HTTPException(
            status_code=404,
            detail="Approved practice question not found for this topic.",
        )
    if question.grading_mode != "exact":
        raise HTTPException(
            status_code=409,
            detail="This question requires manual marking and cannot be automatically graded.",
        )
    if (
        question.correct_answer is None
        or question.solution_status != "ready"
    ):
        raise HTTPException(
            status_code=409,
            detail="The answer for this question is not ready for automatic grading.",
        )
    submitted_answer = " ".join(
        submission.answer.strip().casefold().split()
    )
    expected_answer = " ".join(
        question.correct_answer.strip().casefold().split()
    )
    return {
        "is_correct": submitted_answer == expected_answer,
        "correct_answer": question.correct_answer,
        "explanation": question.explanation,
    }

@router.get("/{topic_id}/uploaded-materials")
def get_topic_uploaded_materials(
    topic_id: int,
    subtopic_id: int | None = None,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    """Return only current-student material that is both subject- and topic-relevant.

    Study-material PDFs contribute focused page excerpts. PDFs that already have
    an active question-extraction run contribute extracted question records only;
    they are never surfaced as whole-page dumps in the topic workspace.
    Read-only lexical matches are suggestions and do not change mappings.
    """
    topic = db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Topic not found.")
    selected_subtopic = None
    if subtopic_id is not None:
        selected_subtopic = db.scalar(
            select(Subtopic).where(Subtopic.id == subtopic_id, Subtopic.topic_id == topic_id)
        )
        if selected_subtopic is None:
            raise HTTPException(status_code=404, detail="Subtopic not found for this topic.")

    chapter = db.get(Chapter, topic.chapter_id)
    syllabus_version = db.get(SyllabusVersion, chapter.syllabus_version_id) if chapter else None
    subject_id = syllabus_version.subject_id if syllabus_version else None
    if subject_id is None:
        raise HTTPException(status_code=422, detail="The selected topic is not linked to a syllabus subject.")

    subject = db.get(Subject, subject_id)
    if subject is None or not subject.is_active:
        raise HTTPException(status_code=422, detail="The selected topic's subject is not active.")

    # Do not use chapter names or arbitrary fragments from descriptions as
    # matching keywords. Those broad terms caused unrelated pages to leak into
    # topic results (for example Mathematics content matching OOP on "class").
    match_phrases = build_topic_match_phrases(
        topic_title=topic.title,
        selected_subtopic_title=selected_subtopic.title if selected_subtopic else None,
    )
    if not match_phrases:
        return {
            "topic_id": topic_id,
            "subtopic_id": subtopic_id,
            "topic_title": topic.title,
            "subject_id": subject_id,
            "materials": [],
            "note": "No specific topic phrases are available for safe matching. Add a topic-specific alias or reviewed mapping before using uploaded material here.",
        }

    documents = list(db.scalars(
        select(Document).where(
            Document.student_id == current_student.id,
            Document.active_processing_run_id.is_not(None),
            Document.status == "processed",
        ).order_by(Document.created_at.desc())
    ).all())
    if not documents:
        return {
            "topic_id": topic_id,
            "subtopic_id": subtopic_id,
            "topic_title": topic.title,
            "subject_id": subject_id,
            "materials": [],
            "note": "No processed uploads are available in this student account.",
        }

    # Build authoritative mapping evidence for each document's active question
    # run. A mapping to another subject blocks content-only fallback.
    active_question_docs = [doc for doc in documents if doc.active_question_run_id is not None]
    mapping_subjects: dict[int, set[int]] = {}
    accepted_mapping_subjects: dict[int, set[int]] = {}
    mapping_predicates = [
        and_(
            QuestionTopicMapping.document_id == doc.id,
            QuestionTopicMapping.processing_run_id == doc.active_question_run_id,
        )
        for doc in active_question_docs
    ]
    if mapping_predicates:
        mapping_rows = db.execute(
            select(
                QuestionTopicMapping.document_id,
                SyllabusVersion.subject_id,
                QuestionTopicMapping.review_status,
            )
            .join(SyllabusVersion, SyllabusVersion.id == QuestionTopicMapping.syllabus_version_id)
            .where(or_(*mapping_predicates))
        ).all()
        for document_id, mapped_subject_id, review_status in mapping_rows:
            mapping_subjects.setdefault(int(document_id), set()).add(int(mapped_subject_id))
            if review_status != "rejected":
                accepted_mapping_subjects.setdefault(int(document_id), set()).add(int(mapped_subject_id))

    profiles = {}
    inferred_by_document = {}
    try:
        profiles = load_syllabus_profiles(db)
        inferred_by_document, profiles = infer_documents_for_subjects(db, documents, profiles=profiles)
    except Exception:
        # Recover the SQLAlchemy session after an inference/query failure.
        # PostgreSQL aborts the transaction after a DBAPI error until rollback;
        # without this, later page/question lookups fail even for filename-coded
        # papers that could have been safely retained.
        db.rollback()
        # Existing subject mappings and official paper filenames can still
        # provide safe topic context if optional full-text subject inference
        # fails. This prevents the whole topic page from returning a 500.
        logger.exception(
            "Topic uploaded-material inference failed for student_id=%s topic_id=%s",
            current_student.id,
            topic_id,
        )
    document_map = {doc.id: doc for doc in documents}
    allowed_documents: dict[int, tuple[str, list[str]]] = {}
    for doc in documents:
        mapped_subject_ids = mapping_subjects.get(doc.id, set())
        accepted_subject_ids = accepted_mapping_subjects.get(doc.id, set())
        # A subject explicitly chosen at upload is authoritative and is never
        # leaked into a different subject through an inferred or stale mapping.
        if doc.subject_id is not None:
            if int(doc.subject_id) == int(subject_id):
                allowed_documents[doc.id] = ("user_selected", ["subject explicitly selected during upload"])
            continue
        if subject_id in accepted_subject_ids:
            allowed_documents[doc.id] = ("syllabus_mapping", ["active question-topic mapping"])
            continue
        if mapped_subject_ids:
            # Existing other-subject/rejected mappings block inference from
            # silently reclassifying this document under the selected subject.
            continue

        code_hint = paper_subject_code_hint(doc.original_filename)
        if code_hint and code_hint[0] == (subject.code or "").upper():
            allowed_documents[doc.id] = ("paper_code_inference", [code_hint[1]])
            continue

        candidates = inferred_by_document.get(doc.id, {})
        candidate = candidates.get(subject_id)
        if not candidate:
            continue
        highest = max(candidates.values(), key=lambda item: float(item.get("score", 0))) if candidates else None
        # Mixed/ambiguous documents do not bleed into every subject. A clear
        # best subject and a minimum confidence are required for content fallback.
        if highest and int(highest.get("subject_id", -1)) == subject_id and float(candidate.get("confidence", 0)) >= 0.62:
            allowed_documents[doc.id] = (
                str(candidate.get("source") or "content_inference"),
                list(candidate.get("matched_terms") or [])[:8],
            )

    if not allowed_documents:
        return {
            "topic_id": topic_id,
            "subtopic_id": subtopic_id,
            "topic_title": topic.title,
            "subject_id": subject_id,
            "materials": [],
            "note": f"No uploaded documents were confidently identified as {subject.name}, or existing topic mappings classify them under another subject.",
        }

    allowed_ids = set(allowed_documents)
    materials: list[dict] = []
    seen_question_ids: set[int] = set()

    question_documents = [doc for doc in active_question_docs if doc.id in allowed_ids]
    question_predicates = [
        and_(ExtractedQuestion.document_id == doc.id, ExtractedQuestion.processing_run_id == doc.active_question_run_id)
        for doc in question_documents
    ]
    extracted_rows = []
    if question_predicates:
        extracted_rows = db.execute(
            select(ExtractedQuestion, Document)
            .join(Document, Document.id == ExtractedQuestion.document_id)
            .where(or_(*question_predicates), Document.student_id == current_student.id)
            .order_by(ExtractedQuestion.document_id, ExtractedQuestion.page_number, ExtractedQuestion.id)
            .limit(5000)
        ).all()
    question_lookup = {
        (int(doc.id), str(question.question_number)): question
        for question, doc in extracted_rows
    }

    # A study/reference PDF may have been sent through question extraction but
    # produced zero usable question rows. In that case, show focused topic
    # excerpts from matched pages. If question rows exist, use question cards
    # instead and never dump the whole page into Examples.
    wrapper_types = {"mcq_group", "question_group", "section_heading", "group_heading"}
    docs_with_questions = {
        int(doc.id)
        for question, doc in extracted_rows
        if str(question.question_type or "").casefold() not in wrapper_types
        and bool(str(question.question_text or "").strip())
    }
    study_doc_ids = [
        doc.id for doc in documents
        if doc.id in allowed_ids and (
            doc.active_question_run_id is None or doc.id not in docs_with_questions
        )
    ]
    if study_doc_ids:
        study_docs = [document_map[doc_id] for doc_id in study_doc_ids]
        page_predicates = [
            and_(DocumentPage.document_id == doc.id, DocumentPage.processing_run_id == doc.active_processing_run_id)
            for doc in study_docs
        ]
        page_rows = db.execute(
            select(DocumentPage.document_id, DocumentPage.page_number, DocumentPage.extracted_text)
            .where(or_(*page_predicates))
            .order_by(DocumentPage.document_id, DocumentPage.page_number)
        ).all()
        for document_id, page_number, extracted_text in page_rows:
            page_text = str(extracted_text or "")
            matched = match_topic_phrases(page_text, match_phrases)
            if not matched:
                continue
            doc = document_map.get(int(document_id))
            if doc is None:
                continue
            materials.append({
                "material_type": "page",
                "document_id": doc.id,
                "filename": doc.original_filename,
                "file_type": doc.file_type,
                "page_number": int(page_number),
                "question_number": None,
                "title": f"{doc.original_filename} · Page {page_number}",
                "excerpt": focused_source_excerpt(page_text, matched),
                "matched_terms": matched[:8],
                "subject_id": subject_id,
                "topic_id": topic_id,
                "subtopic_id": subtopic_id,
                "classification_source": allowed_documents[doc.id][0],
            })

    if question_documents and extracted_rows:
        mapped_questions = db.execute(
            select(ExtractedQuestion, Document, QuestionTopicMapping.review_status)
            .join(Document, Document.id == ExtractedQuestion.document_id)
            .join(QuestionTopicMapping, and_(
                QuestionTopicMapping.extracted_question_id == ExtractedQuestion.id,
                QuestionTopicMapping.document_id == ExtractedQuestion.document_id,
                QuestionTopicMapping.processing_run_id == ExtractedQuestion.processing_run_id,
                QuestionTopicMapping.topic_id == topic_id,
                QuestionTopicMapping.review_status != "rejected",
            ))
            .where(or_(*question_predicates), Document.student_id == current_student.id)
            .order_by(ExtractedQuestion.document_id, ExtractedQuestion.page_number, ExtractedQuestion.id)
            .limit(5000)
        ).all()
        for question, doc, mapping_review_status in mapped_questions:
            question_context = question_family_context(
                doc.id,
                question.question_number,
                question.parent_question_number,
                question.question_text,
                question_lookup,
            )
            matched_terms = matched_topic_evidence(
                question_context,
                match_phrases,
                mapping_review_status=mapping_review_status,
                selected_subtopic=selected_subtopic is not None,
            )
            # Proposed/inferred mappings are checked against the actual question
            # family. Reviewed approved mappings remain usable at topic level,
            # but a selected subtopic always requires subtopic-specific evidence.
            if not matched_terms:
                continue
            seen_question_ids.add(int(question.id))
            materials.append({
                "material_type": "question",
                "document_id": doc.id,
                "filename": doc.original_filename,
                "file_type": doc.file_type,
                "page_number": question.page_number,
                "question_number": question.question_number,
                "title": f"{doc.original_filename} · Q{question.question_number}",
                "excerpt": question_context or question.question_text or "",
                "matched_terms": matched_terms[:8],
                "subject_id": subject_id,
                "topic_id": topic_id,
                "subtopic_id": subtopic_id,
                "classification_source": "syllabus_mapping",
            })

        # A question already linked to a different non-rejected topic should not
        # be reclassified by a loose text suggestion here.
        other_topic_rows = db.execute(
            select(QuestionTopicMapping.extracted_question_id)
            .where(
                QuestionTopicMapping.document_id.in_([doc.id for doc in question_documents]),
                QuestionTopicMapping.processing_run_id.in_([doc.active_question_run_id for doc in question_documents]),
                QuestionTopicMapping.topic_id != topic_id,
                QuestionTopicMapping.review_status != "rejected",
            )
        ).all()
        linked_elsewhere = {int(row[0]) for row in other_topic_rows}
        for question, doc in extracted_rows:
            question_id = int(question.id)
            if question_id in seen_question_ids or question_id in linked_elsewhere:
                continue
            question_text = str(question.question_text or "")
            question_context = question_family_context(
                doc.id,
                question.question_number,
                question.parent_question_number,
                question_text,
                question_lookup,
            )
            if len(question_context.strip()) < 20:
                continue
            matched = match_topic_phrases(question_context, match_phrases)
            if not matched:
                continue
            seen_question_ids.add(question_id)
            materials.append({
                "material_type": "question",
                "document_id": doc.id,
                "filename": doc.original_filename,
                "file_type": doc.file_type,
                "page_number": question.page_number,
                "question_number": question.question_number,
                "title": f"{doc.original_filename} · Q{question.question_number}",
                "excerpt": question_context[:1800],
                "matched_terms": matched[:8],
                "subject_id": subject_id,
                "topic_id": topic_id,
                "subtopic_id": subtopic_id,
                "classification_source": "content_suggestion",
            })

    materials.sort(key=lambda item: (
        item["material_type"] != "question",
        item["filename"].casefold(),
        item["page_number"],
        str(item.get("question_number") or ""),
    ))
    return {
        "topic_id": topic_id,
        "subtopic_id": subtopic_id,
        "topic_title": topic.title,
        "subject_id": subject_id,
        "materials": materials[:150],
        "note": (
            "Results are filtered by the selected syllabus subject and exact topic/subtopic phrases. "
            "Extracted question papers contribute question records only; whole-page excerpts are reserved for study-material uploads. "
            "Content matches are suggestions and do not change approved syllabus mappings."
        ),
    }

