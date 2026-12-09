from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.auth import get_current_student
from app.database.connection import get_db
from app.models.student import Student
from app.models.document import Document
from app.models.document_visual_asset import DocumentVisualAsset
router = APIRouter(
    prefix="/api/documents",
    tags=["Document Visual Assets"]
)
@router.get("/{document_id}/visual-assets")
def list_visual_assets(
    document_id: int,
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
    assets = db.scalars(
        select(DocumentVisualAsset)
        .where(DocumentVisualAsset.document_id == document.id)
        .order_by(
            DocumentVisualAsset.page_number,
            DocumentVisualAsset.id
        )
    ).all()
    return [
        {
            "id": asset.id,
            "document_id": asset.document_id,
            "page_number": asset.page_number,
            "asset_type": asset.asset_type,
            "mime_type": asset.mime_type,
            "width": asset.width,
            "height": asset.height,
            "available": Path(asset.file_path).is_file()
        }
        for asset in assets
    ]
@router.get("/{document_id}/visual-assets/{asset_id}/file")
def get_visual_asset_file(
    document_id: int,
    asset_id: int,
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
    asset = db.scalar(
        select(DocumentVisualAsset).where(
            DocumentVisualAsset.id == asset_id,
            DocumentVisualAsset.document_id == document.id
        )
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="Visual asset not found.")
    file_path = Path(asset.file_path)
    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="The visual asset file is missing."
        )
    return FileResponse(
        path=file_path,
        media_type=asset.mime_type,
        filename=file_path.name
    )
