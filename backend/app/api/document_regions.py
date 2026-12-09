from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.auth import get_current_student
from app.database.connection import get_db
from app.models.student import Student
from app.models.document import Document
from app.models.document_region import DocumentRegion
router = APIRouter(
    prefix="/api/documents",
    tags=["Document Regions"]
)
@router.get("/{document_id}/regions")
def list_document_regions(
    document_id: int,
    page_number: int | None = Query(default=None, ge=1),
    region_type: str | None = Query(default=None),
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db)
):
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.student_id == current_student.id
        )
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    query = select(DocumentRegion).where(
        DocumentRegion.document_id == document.id
    )
    if page_number is not None:
        query = query.where(
            DocumentRegion.page_number == page_number
        )
    if region_type:
        query = query.where(
            DocumentRegion.region_type == region_type
        )
    regions = db.scalars(
        query.order_by(
            DocumentRegion.page_number,
            DocumentRegion.y0,
            DocumentRegion.x0
        )
    ).all()
    return {
        "document_id": document.id,
        "total_regions": len(regions),
        "regions": [
            {
                "id": region.id,
                "page_number": region.page_number,
                "visual_asset_id": region.visual_asset_id,
                "region_type": region.region_type,
                "source_type": region.source_type,
                "bounding_box": {
                    "x0": region.x0,
                    "y0": region.y0,
                    "x1": region.x1,
                    "y1": region.y1
                },
                "page_dimensions": {
                    "width": region.page_width,
                    "height": region.page_height
                },
                "extracted_text": region.extracted_text
            }
            for region in regions
        ]
    }
