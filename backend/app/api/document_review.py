from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.auth import get_current_student
from app.database.connection import get_db
from app.models.student import Student
from app.models.document import Document
from app.models.document_region import DocumentRegion
from app.models.extracted_question import ExtractedQuestion
from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_question_visual import DocumentQuestionVisual
from app.models.document_extracted_table import DocumentExtractedTable
from app.models.document_table_cell import DocumentTableCell
from app.schemas.document_review import ReviewDecision
router = APIRouter(
    prefix="/api/documents",
    tags=["Document Review"],
)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
VALID_REVIEW_FILTERS = {
    "proposed",
    "approved",
    "rejected",
    "all",
}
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
    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )
    return document
def _apply_status_filter(statement, model, review_status: str):
    if review_status != "all":
        statement = statement.where(
            model.review_status == review_status
        )
    return statement
def _question_data(question: ExtractedQuestion):
    return {
        "id": question.id,
        "page_number": question.page_number,
        "question_number": question.question_number,
        "parent_question_number": question.parent_question_number,
        "subpart": question.subpart,
        "question_type": question.question_type,
        "marks": question.marks,
        "question_text": question.question_text,
        "confidence": question.confidence,
    }
def _review_data(item):
    return {
        "review_status": item.review_status,
        "reviewed_by_student_id": item.reviewed_by_student_id,
        "reviewed_at": item.reviewed_at,
        "review_note": item.review_note,
    }
@router.get("/{document_id}/review-queue")
def get_document_review_queue(
    document_id: int,
    review_status: str = Query(default="proposed"),
    page_number: int | None = Query(default=None, ge=1),
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """
    List visual crops, visual associations and tables belonging
    to the document's currently active source and question runs.
    """
    if review_status not in VALID_REVIEW_FILTERS:
        raise HTTPException(
            status_code=422,
            detail=(
                "review_status must be proposed, approved, "
                "rejected or all."
            ),
        )
    document = _get_owned_document(
        document_id,
        current_student.id,
        db,
    )
    crop_items = []
    association_items = []
    table_items = []
    # ---------------------------------------------------------
    # 1. Visual crops belong to active_processing_run_id.
    # ---------------------------------------------------------
    if document.active_processing_run_id is not None:
        statement = (
            select(DocumentVisualCrop, DocumentRegion)
            .join(
                DocumentRegion,
                DocumentVisualCrop.source_region_id == DocumentRegion.id,
            )
            .where(
                DocumentVisualCrop.document_id == document.id,
                DocumentVisualCrop.processing_run_id
                == document.active_processing_run_id,
            )
        )
        statement = _apply_status_filter(
            statement,
            DocumentVisualCrop,
            review_status,
        )
        if page_number is not None:
            statement = statement.where(
                DocumentVisualCrop.page_number == page_number
            )
        crop_rows = db.execute(
            statement.order_by(
                DocumentVisualCrop.page_number,
                DocumentVisualCrop.id,
            )
        ).all()
        for crop, region in crop_rows:
            crop_items.append({
                "id": crop.id,
                "page_number": crop.page_number,
                "source_region_id": crop.source_region_id,
                "source_visual_asset_id": crop.source_visual_asset_id,
                "crop_type": crop.crop_type,
                "crop_bbox": crop.crop_bbox_json,
                "width": crop.width,
                "height": crop.height,
                "crop_version": crop.crop_version,
                "file_available": Path(crop.file_path).is_file(),
                "preview_url": (
                    f"/api/documents/{document.id}"
                    f"/review/crops/{crop.id}/file"
                ),
                "source_region": {
                    "region_type": region.region_type,
                    "source_type": region.source_type,
                    "extracted_text": region.extracted_text[:500],
                },
                **_review_data(crop),
            })
    # ---------------------------------------------------------
    # 2. Associations belong to active_question_run_id.
    # ---------------------------------------------------------
    if document.active_question_run_id is not None:
        statement = (
            select(
                DocumentQuestionVisual,
                ExtractedQuestion,
                DocumentRegion,
            )
            .join(
                ExtractedQuestion,
                DocumentQuestionVisual.extracted_question_id
                == ExtractedQuestion.id,
            )
            .join(
                DocumentRegion,
                DocumentQuestionVisual.source_region_id
                == DocumentRegion.id,
            )
            .where(
                DocumentQuestionVisual.document_id == document.id,
                DocumentQuestionVisual.processing_run_id
                == document.active_question_run_id,
            )
        )
        statement = _apply_status_filter(
            statement,
            DocumentQuestionVisual,
            review_status,
        )
        if page_number is not None:
            statement = statement.where(
                DocumentQuestionVisual.page_number == page_number
            )
        association_rows = db.execute(
            statement.order_by(
                DocumentQuestionVisual.page_number,
                DocumentQuestionVisual.id,
            )
        ).all()
        for association, question, region in association_rows:
            association_items.append({
                "id": association.id,
                "page_number": association.page_number,
                "extracted_question_id": association.extracted_question_id,
                "source_region_id": association.source_region_id,
                "visual_crop_id": association.visual_crop_id,
                "crop_preview_url": (
                    f"/api/documents/{document.id}"
                    f"/review/crops/{association.visual_crop_id}/file"
                    if association.visual_crop_id is not None
                    else None
                ),
                "role": association.role,
                "association_method": association.association_method,
                "confidence": association.confidence,
                "source_region": {
                    "region_type": region.region_type,
                    "source_type": region.source_type,
                    "extracted_text": region.extracted_text[:500],
                },
                "question": _question_data(question),
                **_review_data(association),
            })
    # ---------------------------------------------------------
    # 3. Tables belong to active_question_run_id.
    # ---------------------------------------------------------
    if document.active_question_run_id is not None:
        statement = (
            select(DocumentExtractedTable, ExtractedQuestion)
            .join(
                ExtractedQuestion,
                DocumentExtractedTable.extracted_question_id
                == ExtractedQuestion.id,
            )
            .where(
                DocumentExtractedTable.document_id == document.id,
                DocumentExtractedTable.processing_run_id
                == document.active_question_run_id,
            )
        )
        statement = _apply_status_filter(
            statement,
            DocumentExtractedTable,
            review_status,
        )
        if page_number is not None:
            statement = statement.where(
                DocumentExtractedTable.page_number == page_number
            )
        table_rows = db.execute(
            statement.order_by(
                DocumentExtractedTable.page_number,
                DocumentExtractedTable.id,
            )
        ).all()
        table_ids = [table.id for table, _ in table_rows]
        cells_by_table = {}
        if table_ids:
            cells = db.scalars(
                select(DocumentTableCell)
                .where(
                    DocumentTableCell.extracted_table_id.in_(table_ids)
                )
                .order_by(
                    DocumentTableCell.extracted_table_id,
                    DocumentTableCell.row_index,
                    DocumentTableCell.column_index,
                )
            ).all()
            for cell in cells:
                cells_by_table.setdefault(
                    cell.extracted_table_id,
                    [],
                ).append({
                    "id": cell.id,
                    "row_index": cell.row_index,
                    "column_index": cell.column_index,
                    "cell_text": cell.cell_text,
                    "is_header": cell.is_header,
                    "source_region_ids": cell.source_region_ids,
                    "confidence": cell.confidence,
                })
        for table, question in table_rows:
            table_items.append({
                "id": table.id,
                "page_number": table.page_number,
                "table_key": table.table_key,
                "table_type": table.table_type,
                "title": table.title,
                "row_count": table.row_count,
                "column_count": table.column_count,
                "source_region_ids": table.source_region_ids,
                "confidence": table.confidence,
                "cells": cells_by_table.get(table.id, []),
                "question": _question_data(question),
                **_review_data(table),
            })
    return {
        "document_id": document.id,
        "document_name": document.original_filename,
        "review_status_filter": review_status,
        "active_processing_run_id": document.active_processing_run_id,
        "active_question_run_id": document.active_question_run_id,
        "counts": {
            "visual_crops": len(crop_items),
            "question_visual_associations": len(association_items),
            "structured_tables": len(table_items),
            "total": (
                len(crop_items)
                + len(association_items)
                + len(table_items)
            ),
        },
        "visual_crops": crop_items,
        "question_visual_associations": association_items,
        "structured_tables": table_items,
    }
@router.get("/{document_id}/review/crops/{crop_id}/file")
def get_review_crop_file(
    document_id: int,
    crop_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """Serve a crop belonging to the document's active source run."""
    document = _get_owned_document(
        document_id,
        current_student.id,
        db,
    )
    if document.active_processing_run_id is None:
        raise HTTPException(
            status_code=409,
            detail="Document has no active processing run.",
        )
    crop = db.scalar(
        select(DocumentVisualCrop).where(
            DocumentVisualCrop.id == crop_id,
            DocumentVisualCrop.document_id == document.id,
            DocumentVisualCrop.processing_run_id
            == document.active_processing_run_id,
        )
    )
    if crop is None:
        raise HTTPException(
            status_code=404,
            detail="Visual crop not found.",
        )
    file_path = Path(crop.file_path).resolve()
    project_root = PROJECT_ROOT.resolve()
    # Do not allow file paths outside the backend project directory.
    if not file_path.is_relative_to(project_root):
        raise HTTPException(
            status_code=404,
            detail="Crop file is unavailable.",
        )
    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Crop file is missing.",
        )
    return FileResponse(
        path=file_path,
        media_type=crop.mime_type,
        filename=file_path.name,
    )
@router.patch(
    "/{document_id}/review-items/{item_type}/{item_id}"
)
def decide_document_review_item(
    document_id: int,
    item_type: Literal["crop", "association", "table"],
    item_id: int,
    decision_data: ReviewDecision,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """
    Approve or reject one crop, association or structured table.
    Every decision records the reviewer, time and optional note.
    A new decision replaces the previous current decision metadata.
    """
    # Lock the document so its active run pointers cannot change
    # while the review decision is being applied.
    document = _get_owned_document(
        document_id,
        current_student.id,
        db,
        for_update=True,
    )
    if item_type == "crop":
        active_run_id = document.active_processing_run_id
        model = DocumentVisualCrop
    elif item_type == "association":
        active_run_id = document.active_question_run_id
        model = DocumentQuestionVisual
    else:
        active_run_id = document.active_question_run_id
        model = DocumentExtractedTable
    if active_run_id is None:
        raise HTTPException(
            status_code=409,
            detail="The required active processing run is unavailable.",
        )
    item = db.scalar(
        select(model)
        .where(
            model.id == item_id,
            model.document_id == document.id,
            model.processing_run_id == active_run_id,
        )
        .with_for_update()
    )
    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Review item not found in the active document version.",
        )
    note = (decision_data.note or "").strip() or None
    item.review_status = decision_data.decision
    item.reviewed_by_student_id = current_student.id
    item.reviewed_at = datetime.now(timezone.utc)
    item.review_note = note
    response = {
        "document_id": document.id,
        "item_type": item_type,
        "item_id": item.id,
        "review_status": item.review_status,
        "reviewed_by_student_id": item.reviewed_by_student_id,
        "reviewed_at": item.reviewed_at,
        "review_note": item.review_note,
    }
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save the review decision.",
        )
    return response
