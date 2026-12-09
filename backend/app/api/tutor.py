import logging
import re

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.auth import get_current_student
from app.database.connection import get_db, settings
from app.models.student import Student
from app.models.subject import Subject
from app.schemas.tutor import (
    TutorChatRequest, TutorChatResponse, TutorSource, TutorVideo,
    TutorRetrieveRequest, TutorRetrievalResponse,
    RepeatedQuestionsResponse, PaperAnalysisResponse, SubjectCoverageResponse,
)
from app.services.ai_provider import TutorInputBlocked, generate_tutor_answer
from app.services.tutor_retrieval import (
    retrieve_relevant_pages,
    retrieve_relevant_pages_with_diagnostics,
)
from app.services.youtube_search import search_youtube_lessons
from app.services.tutor_prompt import validate_source_citations
from app.services.cross_paper_analytics import (
    collect_active_question_records,
    build_repeated_question_report,
    build_paper_analysis_report,
    get_subject_coverage,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/tutor", tags=["AI Tutor"])
VIDEO_INTENT = re.compile(r"\b(youtube|videos?|watch|video lesson|visual explanation)\b", re.IGNORECASE)

@router.get("/status")
def tutor_service_status(
    current_student: Student = Depends(get_current_student),
):
    """Report which tutor services are configured and available."""
    answer_available = bool(
        (settings.OPENAI_API_KEY or "").strip()
    )
    video_available = bool(
        (settings.YOUTUBE_API_KEY or "").strip()
    )
    return {
        "answer_generation_available": answer_available,
        "video_search_available": video_available,
        "model": settings.OPENAI_MODEL if answer_available else None,
        "local_document_search_available": True,
    }


@router.post("/retrieve-preview", response_model=TutorRetrievalResponse)
def tutor_retrieve_preview(
    request: TutorRetrieveRequest,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """Search the current student's active uploaded pages without calling an LLM."""
    retrieved, semantic_status, semantic_note = retrieve_relevant_pages_with_diagnostics(
        db=db,
        student=current_student,
        query=request.message,
        document_ids=request.document_ids,
    )
    sources = [
        TutorSource(
            source_id=f"S{index}",
            document_id=source["document_id"],
            filename=source["filename"],
            page_number=source["page_number"],
            excerpt=source["excerpt"],
            extraction_method=source["extraction_method"],
            source_type=source.get("source_type"),
            question_number=source.get("question_number"),
            topic_title=source.get("topic_title"),
            mapping_review_status=source.get("mapping_review_status"),
            semantic_score=source.get("semantic_score"),
        )
        for index, source in enumerate(retrieved, start=1)
    ]
    if semantic_status == "enabled":
        retrieval_method = "hybrid-keyword+math-aliases+semantic+questions+topics"
    elif semantic_status in {"dependency_missing", "model_unavailable"}:
        retrieval_method = "keyword-fallback+math-aliases+word-forms+questions+topics"
    else:
        retrieval_method = "keyword+math-aliases+word-forms+questions+topics"
    return TutorRetrievalResponse(
        sources=sources,
        grounded_in_documents=bool(sources),
        retrieval_method=retrieval_method,
        semantic_search_status=semantic_status,
        semantic_search_note=semantic_note,
    )


@router.post("/chat", response_model=TutorChatResponse)
async def tutor_chat(
    request: TutorChatRequest,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    if not settings.OPENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="The AI Tutor is not configured yet. Add OPENAI_API_KEY to the backend environment and restart the API.",
        )

    retrieved = retrieve_relevant_pages(
        db=db,
        student=current_student,
        query=request.message,
        document_ids=request.document_ids,
    )
    history = [item.model_dump() for item in request.history]

    try:
        answer, model_name, safety_filtered = await generate_tutor_answer(
            history=history,
            message=request.message,
            subject=request.subject,
            sources=retrieved,
            teaching_mode=request.teaching_mode,
        )
    except TutorInputBlocked:
        return TutorChatResponse(
            answer=(
                "I’m here to help with ICSE schoolwork. I can’t help with that type of request. "
                "If this relates to your safety or wellbeing, please speak with a trusted adult."
            ),
            sources=[],
            videos=[],
            cited_source_ids=[],
            citation_status="not_applicable",
            citation_note="The response was safety-filtered and contains no document citations.",
            model=settings.OPENAI_MODEL,
            grounded_in_documents=False,
            safety_filtered=True,
        )
    except Exception as exc:
        logger.exception("AI Tutor request failed")
        if str(exc) == "AI_PROVIDER_NOT_CONFIGURED":
            raise HTTPException(status_code=503, detail="The AI Tutor provider is not configured.") from exc
        raise HTTPException(
            status_code=502,
            detail="The AI Tutor could not reach its model provider. Please try again.",
        ) from exc

    sources = [
        TutorSource(
            source_id=f"S{index}",
            document_id=source["document_id"],
            filename=source["filename"],
            page_number=source["page_number"],
            excerpt=source["excerpt"],
            extraction_method=source["extraction_method"],
            source_type=source.get("source_type"),
            question_number=source.get("question_number"),
            topic_title=source.get("topic_title"),
            mapping_review_status=source.get("mapping_review_status"),
            semantic_score=source.get("semantic_score"),
        )
        for index, source in enumerate(retrieved, start=1)
    ]

    videos: list[TutorVideo] = []
    video_search_note = None
    if VIDEO_INTENT.search(request.message):
        try:
            video_items = await search_youtube_lessons(request.message, request.subject)
            videos = [TutorVideo(**item) for item in video_items]
            if not videos:
                video_search_note = "No matching embeddable lessons were returned by YouTube."
        except RuntimeError as exc:
            if str(exc) == "YOUTUBE_NOT_CONFIGURED":
                video_search_note = "YouTube search is not configured yet. Add YOUTUBE_API_KEY to the backend environment."
            else:
                video_search_note = "YouTube search is temporarily unavailable."
        except (httpx.HTTPError, ValueError):
            logger.exception("YouTube lesson search failed")
            video_search_note = "YouTube search is temporarily unavailable."
        except Exception:
            logger.exception("Unexpected YouTube search failure")
            video_search_note = "YouTube search is temporarily unavailable."

    cited_source_ids, citation_status, citation_note = validate_source_citations(
        answer,
        len(sources),
    )
    # A retrieved page alone is not proof that the generated answer cited it.
    # Only known citation markers qualify the response as document-grounded.
    grounded_in_documents = citation_status == "valid" and bool(cited_source_ids)

    return TutorChatResponse(
        answer=answer,
        sources=sources,
        videos=videos,
        video_search_note=video_search_note,
        cited_source_ids=cited_source_ids,
        citation_status=citation_status,
        citation_note=citation_note,
        model=model_name,
        grounded_in_documents=grounded_in_documents,
        safety_filtered=safety_filtered,
    )


@router.get("/insights/subject-coverage", response_model=SubjectCoverageResponse)
def tutor_subject_coverage(
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """List subjects and the signed-in student's papers/questions mapped to each."""
    return get_subject_coverage(db, current_student)


@router.get("/insights/repeated-questions", response_model=RepeatedQuestionsResponse)
def tutor_repeated_question_insights(
    subject_id: int | None = Query(default=None, gt=0),
    document_ids: list[int] | None = Query(default=None, max_length=20),
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """Find exact repeats and similar question candidates, optionally within one subject."""
    documents, records = collect_active_question_records(
        db, current_student, document_ids=document_ids, subject_id=subject_id
    )
    subject = db.get(Subject, subject_id) if subject_id else None
    report = build_repeated_question_report(
        records,
        subject_id=subject_id,
        subject_name=subject.name if subject else None,
    )
    return {"documents_scanned": len(documents), **report}


@router.get("/insights/paper-analysis", response_model=PaperAnalysisResponse)
def tutor_paper_analysis(
    subject_id: int | None = Query(default=None, gt=0),
    document_ids: list[int] | None = Query(default=None, max_length=20),
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """Summarize only the selected subject's mapped questions when subject_id is supplied."""
    documents, records = collect_active_question_records(
        db, current_student, document_ids=document_ids, subject_id=subject_id
    )
    subject = db.get(Subject, subject_id) if subject_id else None
    return build_paper_analysis_report(
        documents, records, subject_id=subject_id, subject_name=subject.name if subject else None
    )
