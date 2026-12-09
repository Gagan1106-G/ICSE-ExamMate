from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import get_current_student
from app.database.connection import get_db
from app.models.document import Document, DocumentPage
from app.models.student import Student
from app.services.subject_question_bank import load_subject_question_bank
from app.services.practice_paper_generator import build_pattern_paper, build_combined_question_paper

router = APIRouter(prefix="/api/documents", tags=["Practice Paper Generator"])


class PracticePaperRequest(BaseModel):
    subject_id: int
    source_document_ids: list[int] = Field(min_length=2, max_length=20)
    template_document_id: int
    generation_mode: Literal["combine_all", "template_length"] = "combine_all"


@router.post("/generate-practice-paper")
def generate_practice_paper(
    request: PracticePaperRequest,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    source_ids = list(dict.fromkeys(int(item) for item in request.source_document_ids))
    if len(source_ids) < 2:
        raise HTTPException(status_code=422, detail="Select at least two different source papers.")
    if request.template_document_id not in source_ids:
        raise HTTPException(status_code=422, detail="Select a template paper from the source-paper selection.")

    owned_documents = list(db.scalars(
        select(Document).where(
            Document.student_id == current_student.id,
            Document.id.in_(source_ids),
        )
    ).all())
    if {doc.id for doc in owned_documents} != set(source_ids):
        raise HTTPException(status_code=404, detail="One or more selected papers were not found in your account.")
    owned_by_id = {doc.id: doc for doc in owned_documents}

    bank = load_subject_question_bank(
        db=db,
        student=current_student,
        subject_id=request.subject_id,
        document_ids=source_ids,
    )
    bank_documents = {int(item["document_id"]): item for item in bank["documents"]}
    eligible_ids = {
        document_id for document_id, item in bank_documents.items()
        if item.get("active_question_run_id") is not None and int(item.get("question_record_count") or 0) > 0
    }
    included_documents = [owned_by_id[item] for item in source_ids if item in eligible_ids]
    records = [record for record in bank["questions"] if int(record["document_id"]) in eligible_ids]
    included_ids = {doc.id for doc in included_documents}
    not_eligible = [
        {"document_id": doc.id, "filename": doc.original_filename,
         "reason": (
             "No active question extraction or no extracted question records are available."
             if doc.id in bank_documents
             else "This paper could not be confidently included in the selected subject."
         )}
        for doc in owned_documents if doc.id not in included_ids
    ]
    if len(included_documents) < 2:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "At least two selected papers must have active question extractions and be identifiable as the selected subject.",
                "not_eligible_documents": not_eligible,
            },
        )
    if request.template_document_id not in included_ids:
        raise HTTPException(
            status_code=422,
            detail="The selected template paper is not eligible for this subject or has no active question extraction.",
        )

    run_ids = {doc.id: doc.active_processing_run_id for doc in included_documents}
    pages_by_document: dict[int, list[DocumentPage]] = {}
    for document in included_documents:
        run_id = run_ids.get(document.id)
        if run_id is None:
            pages_by_document[document.id] = []
            continue
        pages_by_document[document.id] = list(db.scalars(
            select(DocumentPage)
            .where(
                DocumentPage.document_id == document.id,
                DocumentPage.processing_run_id == run_id,
            )
            .order_by(DocumentPage.page_number)
        ).all())

    template = owned_by_id[request.template_document_id]
    try:
        if request.generation_mode == "combine_all":
            result = build_combined_question_paper(
                template_document=template,
                source_documents=included_documents,
                records=records,
                pages_by_document=pages_by_document,
            )
        else:
            result = build_pattern_paper(
                template_document=template,
                source_documents=included_documents,
                records=records,
                template_pages=pages_by_document.get(template.id, []),
                other_pages_by_document=pages_by_document,
            )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    result["subject_id"] = request.subject_id
    result["not_eligible_documents"] = not_eligible
    return result
