from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.auth import (
    get_current_student,
    get_current_reviewer,
)
from app.database.connection import get_db
from app.models.student import Student
from app.models.document import Document
from app.models.extracted_question import ExtractedQuestion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.paper_learning_selection import PaperLearningSelection
from app.models.learning_example import LearningExample
from app.models.practice_question import PracticeQuestion
from app.models.topic import Topic
from app.models.chapter import Chapter
from app.schemas.learning_solution import (
    LearningSolutionPreparation,
    LearningSolutionReview,
    LearningSolutionWorkflowResponse,
)
router = APIRouter(
    prefix="/api/documents",
    tags=["Learning Solution Workflow"],
)
def _load_selection_context(
    document_id: int,
    selection_id: int,
    db: Session,
    lock: bool = False,
):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )
    statement = select(PaperLearningSelection).where(
        PaperLearningSelection.id == selection_id,
        PaperLearningSelection.source_document_id == document.id,
    )
    if lock:
        statement = statement.with_for_update()
    selection = db.scalar(statement)
    if selection is None:
        raise HTTPException(
            status_code=404,
            detail="Learning selection not found for this document.",
        )
    mapping = db.get(
        QuestionTopicMapping,
        selection.source_mapping_id,
    )
    question = db.get(
        ExtractedQuestion,
        selection.source_extracted_question_id,
    )
    if (
        mapping is None
        or question is None
        or mapping.document_id != document.id
        or mapping.processing_run_id != selection.source_processing_run_id
        or mapping.extracted_question_id != question.id
        or mapping.syllabus_version_id != selection.source_syllabus_version_id
        or mapping.topic_id != selection.topic_id
        or mapping.review_status != "approved"
        or question.document_id != document.id
        or question.processing_run_id != selection.source_processing_run_id
    ):
        raise HTTPException(
            status_code=409,
            detail="The selected question or its approved topic mapping is no longer valid.",
        )
    topic = db.get(Topic, selection.topic_id)
    if topic is None:
        raise HTTPException(
            status_code=409,
            detail="The selected syllabus topic no longer exists.",
        )
    chapter = db.get(Chapter, topic.chapter_id)
    if (
        chapter is None
        or chapter.syllabus_version_id != selection.source_syllabus_version_id
    ):
        raise HTTPException(
            status_code=409,
            detail="The selected topic does not match the original syllabus version.",
        )
    if selection.purpose == "solved_example":
        if (
            selection.learning_example_id is None
            or selection.practice_question_id is not None
        ):
            raise HTTPException(
                status_code=409,
                detail="The solved-example selection has an invalid target.",
            )
        statement = select(LearningExample).where(
            LearningExample.id == selection.learning_example_id
        )
    elif selection.purpose == "practice":
        if (
            selection.practice_question_id is None
            or selection.learning_example_id is not None
        ):
            raise HTTPException(
                status_code=409,
                detail="The practice selection has an invalid target.",
            )
        statement = select(PracticeQuestion).where(
            PracticeQuestion.id == selection.practice_question_id
        )
    else:
        raise HTTPException(
            status_code=409,
            detail="Unknown learning selection purpose.",
        )
    if lock:
        statement = statement.with_for_update()
    item = db.scalar(statement)
    if item is None:
        raise HTTPException(
            status_code=409,
            detail="The selected learning item no longer exists.",
        )
    # Confirm that the target item still has the original provenance.
    expected_source = (
        item.topic_id == selection.topic_id
        and item.source_document_id == selection.source_document_id
        and item.source_processing_run_id == selection.source_processing_run_id
        and item.source_extracted_question_id == selection.source_extracted_question_id
        and item.source_mapping_id == selection.source_mapping_id
        and item.source_syllabus_version_id == selection.source_syllabus_version_id
    )
    if not expected_source:
        raise HTTPException(
            status_code=409,
            detail="The learning item no longer matches its source selection.",
        )
    return document, selection, mapping, question, topic, chapter, item
def _workflow_response(selection, item):
    return {
        "selection_id": selection.id,
        "purpose": selection.purpose,
        "topic_id": selection.topic_id,
        "solution_status": item.solution_status,
        "review_status": item.review_status,
        "solution_prepared_by_student_id": (
            item.solution_prepared_by_student_id
        ),
        "solution_prepared_at": item.solution_prepared_at,
        "reviewed_by_student_id": item.reviewed_by_student_id,
        "reviewed_at": item.reviewed_at,
        "review_note": item.review_note,
    }
@router.put(
    "/{document_id}/learning-selections/{selection_id}/solution",
    response_model=LearningSolutionWorkflowResponse,
)
def prepare_learning_solution(
    document_id: int,
    selection_id: int,
    payload: LearningSolutionPreparation,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    (
        document,
        selection,
        mapping,
        question,
        topic,
        chapter,
        item,
    ) = _load_selection_context(
        document_id,
        selection_id,
        db,
        lock=True,
    )
    # Students may prepare solutions only for their own uploaded papers.
    # Admins may assist with any document.
    if (
        current_student.role != "admin"
        and document.student_id != current_student.id
    ):
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )
    if current_student.role not in ("student", "admin"):
        raise HTTPException(
            status_code=403,
            detail="This account cannot prepare learning solutions.",
        )
    if item.review_status == "approved":
        raise HTTPException(
            status_code=409,
            detail="Approved learning content cannot be edited through preparation. A revision workflow is required.",
        )
    if selection.purpose == "solved_example":
        if not payload.solution or not payload.solution.strip():
            raise HTTPException(
                status_code=422,
                detail="A worked solution is required for a solved example.",
            )
        if (
            payload.correct_answer is not None
            or payload.explanation is not None
        ):
            raise HTTPException(
                status_code=422,
                detail="Solved examples accept the solution field only.",
            )
        item.solution = payload.solution.strip()
    else:
        if not payload.correct_answer or not payload.correct_answer.strip():
            raise HTTPException(
                status_code=422,
                detail="A correct answer or marking rubric is required.",
            )
        if not payload.explanation or not payload.explanation.strip():
            raise HTTPException(
                status_code=422,
                detail="A worked explanation is required for a practice question.",
            )
        if payload.solution is not None:
            raise HTTPException(
                status_code=422,
                detail="Practice questions use correct_answer and explanation fields.",
            )
        item.correct_answer = payload.correct_answer.strip()
        item.explanation = payload.explanation.strip()
        # Paper questions use manual marking by default.
        item.grading_mode = "manual_review"
    item.solution_status = "ready"
    item.review_status = "pending_review"
    item.solution_prepared_by_student_id = current_student.id
    item.solution_prepared_at = datetime.now(timezone.utc)
    # A new submission requires another independent review.
    item.reviewed_by_student_id = None
    item.reviewed_at = None
    # Keep any previous review_note as feedback for a revision.
    try:
        db.commit()
        db.refresh(item)
    except Exception:
        db.rollback()
        raise
    return _workflow_response(selection, item)
@router.get(
    "/{document_id}/learning-selections/{selection_id}/solution",
)
def get_solution_for_review(
    document_id: int,
    selection_id: int,
    current_student: Student = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    (
        document,
        selection,
        mapping,
        question,
        topic,
        chapter,
        item,
    ) = _load_selection_context(
        document_id,
        selection_id,
        db,
    )
    if item.solution_status != "ready":
        raise HTTPException(
            status_code=409,
            detail="This learning item does not have a prepared solution.",
        )
    if selection.purpose == "solved_example":
        solution = item.solution
        correct_answer = None
        explanation = None
    else:
        solution = None
        correct_answer = item.correct_answer
        explanation = item.explanation
    return {
        **_workflow_response(selection, item),
        "document_id": document.id,
        "question_number": question.question_number,
        "parent_question_number": question.parent_question_number,
        "subpart": question.subpart,
        "page_number": question.page_number,
        "question_type": question.question_type,
        "marks": question.marks,
        "question_text": question.question_text,
        "topic_title": topic.title,
        "chapter_title": chapter.title,
        "solution": solution,
        "correct_answer": correct_answer,
        "explanation": explanation,
    }
@router.put(
    "/{document_id}/learning-selections/{selection_id}/review",
    response_model=LearningSolutionWorkflowResponse,
)
def review_learning_solution(
    document_id: int,
    selection_id: int,
    payload: LearningSolutionReview,
    current_student: Student = Depends(get_current_reviewer),
    db: Session = Depends(get_db),
):
    (
        document,
        selection,
        mapping,
        question,
        topic,
        chapter,
        item,
    ) = _load_selection_context(
        document_id,
        selection_id,
        db,
        lock=True,
    )
    if item.solution_status != "ready":
        raise HTTPException(
            status_code=409,
            detail="Only prepared solutions can be reviewed.",
        )
    if item.review_status != "pending_review":
        raise HTTPException(
            status_code=409,
            detail="This item is not currently awaiting review.",
        )
    # Prevent the selector or solution author from approving their own work.
    if (
        selection.selected_by_student_id == current_student.id
        or item.solution_prepared_by_student_id == current_student.id
    ):
        raise HTTPException(
            status_code=403,
            detail="Independent review is required. You cannot review your own selection or solution.",
        )
    if selection.purpose == "solved_example":
        if not item.solution or not item.solution.strip():
            raise HTTPException(
                status_code=409,
                detail="The worked solution is missing.",
            )
    else:
        if (
            not item.correct_answer
            or not item.correct_answer.strip()
            or not item.explanation
            or not item.explanation.strip()
        ):
            raise HTTPException(
                status_code=409,
                detail="The practice answer and explanation must both be prepared.",
            )
    review_note = (payload.note or "").strip() or None
    if payload.decision == "rejected" and review_note is None:
        raise HTTPException(
            status_code=422,
            detail="A review note explaining the required corrections is mandatory when rejecting a solution.",
        )
    item.review_status = payload.decision
    item.reviewed_by_student_id = current_student.id
    item.reviewed_at = datetime.now(timezone.utc)
    item.review_note = review_note
    try:
        db.commit()
        db.refresh(item)
    except Exception:
        db.rollback()
        raise
    return _workflow_response(selection, item)
