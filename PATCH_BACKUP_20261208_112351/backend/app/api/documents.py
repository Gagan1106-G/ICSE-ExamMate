from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4
import hashlib
import shutil
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.auth import get_current_student
from app.database.connection import get_db
from app.models.student import Student
from app.models.document import Document, DocumentPage
from app.models.document_processing_run import DocumentProcessingRun
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
from app.schemas.document import DocumentResponse, DocumentPageResponse
from app.services.document_extractor import extract_document
from app.services.visual_asset_service import generate_visual_assets
from app.services.document_region_extractor import extract_page_regions
router = APIRouter(prefix="/api/documents", tags=["Documents"])
STORAGE_ROOT = Path(__file__).resolve().parents[2] / "storage" / "documents"
MAX_FILE_SIZE = 20 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}
MAX_PAGES = 200
PIPELINE_VERSION = "upload-v1"
def _detect_file_type(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Supported files: PDF, DOCX, TXT, PNG and JPG.",
        )
    valid = False
    if suffix == ".pdf":
        valid = content.startswith(b"%PDF-")
    elif suffix == ".docx":
        valid = content.startswith(b"PK")
    elif suffix == ".txt":
        try:
            content.decode("utf-8-sig")
            valid = True
        except UnicodeDecodeError:
            valid = False
    elif suffix == ".png":
        valid = content.startswith(b"\x89PNG\r\n\x1a\n")
    elif suffix in {".jpg", ".jpeg"}:
        valid = content.startswith(b"\xff\xd8\xff")
    if not valid:
        raise HTTPException(
            status_code=415,
            detail="The file contents do not match the selected file type.",
        )
    return suffix.lstrip(".")
def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()
@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form("unclassified"),
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    if document_type not in {
        "unclassified",
        "textbook",
        "question_paper",
        "other",
    }:
        raise HTTPException(
            status_code=422,
            detail="Invalid document_type.",
        )
    content = await file.read(MAX_FILE_SIZE + 1)
    if not content:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty.",
        )
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum upload size is 20 MB.",
        )
    original_name = Path(file.filename or "upload").name
    file_type = _detect_file_type(original_name, content)
    content_hash = _sha256(content)
    stored_name = f"{uuid4().hex}.{file_type}"
    student_dir = STORAGE_ROOT / str(current_student.id)
    student_dir.mkdir(parents=True, exist_ok=True)
    destination = student_dir / stored_name
    destination.write_bytes(content)
    # Detect identical content without merging or exposing other documents.
    existing_duplicate = db.scalar(
        select(Document.id)
        .where(Document.content_hash == content_hash)
        .limit(1)
    ) is not None
    document = Document(
        student_id=current_student.id,
        original_filename=original_name[:255],
        stored_filename=stored_name,
        storage_path=str(destination),
        file_type=file_type,
        document_type=document_type,
        status="processing",
        file_size=len(content),
        page_count=0,
        content_hash=content_hash,
    )
    try:
        db.add(document)
        db.flush()
        processing_run = DocumentProcessingRun(
            document_id=document.id,
            pipeline_version=PIPELINE_VERSION,
            trigger="upload",
            status="running",
            config_json={
                "duplicate_detected": existing_duplicate,
                "file_type": file_type,
            },
        )
        db.add(processing_run)
        db.flush()
        document_id = document.id
        run_id = processing_run.id
        # Persist the document and running record before extraction.
        db.commit()
    except Exception as exc:
        db.rollback()
        destination.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Could not initialize document processing.",
        ) from exc
    asset_dir = student_dir / "visual_assets" / str(document_id)
    try:
        # 1. Extract page text.
        extracted_pages, processing_status = extract_document(
            destination,
            file_type,
        )
        if len(extracted_pages) > MAX_PAGES:
            raise ValueError(
                f"Document exceeds the {MAX_PAGES}-page processing limit."
            )
        document = db.get(Document, document_id)
        processing_run = db.get(DocumentProcessingRun, run_id)
        if document is None or processing_run is None:
            raise RuntimeError("Processing records could not be retrieved.")
        document.page_count = len(extracted_pages)
        document.status = processing_status
        # 2. Generate page-level visual assets.
        visual_assets = generate_visual_assets(
            destination,
            file_type,
            student_dir,
            document_id,
        )
        for asset in visual_assets:
            db.add(
                DocumentVisualAsset(
                    document_id=document_id,
                    processing_run_id=run_id,
                    page_number=asset["page_number"],
                    asset_type=asset["asset_type"],
                    file_path=asset["file_path"],
                    mime_type=asset["mime_type"],
                    width=asset["width"],
                    height=asset["height"],
                )
            )
        db.flush()
        # 3. Extract PDF layout regions.
        if file_type == "pdf":
            asset_ids_by_page = {
                asset.page_number: asset.id
                for asset in db.scalars(
                    select(DocumentVisualAsset).where(
                        DocumentVisualAsset.document_id == document_id,
                        DocumentVisualAsset.processing_run_id == run_id,
                    )
                ).all()
            }
            regions = extract_page_regions(destination)
            for region in regions:
                x0, y0, x1, y1 = region["bbox"]
                db.add(
                    DocumentRegion(
                        document_id=document_id,
                        processing_run_id=run_id,
                        visual_asset_id=asset_ids_by_page.get(
                            region["page_number"]
                        ),
                        page_number=region["page_number"],
                        region_type=region["region_type"],
                        source_type=region["source_type"],
                        x0=x0,
                        y0=y0,
                        x1=x1,
                        y1=y1,
                        page_width=region["page_width"],
                        page_height=region["page_height"],
                        extracted_text=region["extracted_text"],
                    )
                )
        # 4. Save extracted pages.
        for page in extracted_pages:
            page_text = page["extracted_text"]
            db.add(
                DocumentPage(
                    document_id=document_id,
                    processing_run_id=run_id,
                    page_number=page["page_number"],
                    extracted_text=page_text,
                    extraction_method=page["extraction_method"],
                    character_count=len(page_text),
                )
            )
        # 5. Activate the run only after all outputs are ready.
        processing_run.status = "succeeded"
        processing_run.completed_at = datetime.now(timezone.utc)
        document.active_processing_run_id = run_id
        db.commit()
        db.refresh(document)
        return document
    except Exception as exc:
        db.rollback()
        # Preserve the document and its failed processing history.
        failed_document = db.get(Document, document_id)
        failed_run = db.get(DocumentProcessingRun, run_id)
        if failed_document is not None:
            failed_document.status = "failed"
        if failed_run is not None:
            failed_run.status = "failed"
            failed_run.error_message = str(exc)[:5000]
            failed_run.completed_at = datetime.now(timezone.utc)
        db.commit()
        # Remove incomplete visual output, but retain the original upload.
        shutil.rmtree(asset_dir, ignore_errors=True)
        if isinstance(exc, HTTPException):
            raise
        if isinstance(exc, ValueError):
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            ) from exc
        raise HTTPException(
            status_code=422,
            detail="The file could not be processed. Check that it is valid and readable.",
        ) from exc
@router.get(
    "/",
    response_model=list[DocumentResponse],
)
def list_documents(
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(Document)
            .where(Document.student_id == current_student.id)
            .order_by(Document.created_at.desc())
        ).all()
    )
@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
)
def get_document(
    document_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.student_id == current_student.id,
        )
    )
    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )
    return document
@router.get(
    "/{document_id}/file",
    responses={404: {"description": "Document not found or original file unavailable."}},
)
def get_original_document_file(
    document_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """Stream the signed-in student's original uploaded PDF for in-app preview."""
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.student_id == current_student.id,
        )
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    if document.file_type.lower() != "pdf":
        raise HTTPException(status_code=415, detail="Original preview is currently available for PDF documents only.")

    # Resolve and constrain the path to this student's document folder. This also
    # prevents an unexpected database path or symlink from exposing another file.
    student_root = (STORAGE_ROOT / str(current_student.id)).resolve()
    file_path = Path(document.storage_path).resolve()
    try:
        file_path.relative_to(student_root)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Original document file not found.") from exc
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Original document file is unavailable.")

    safe_filename = quote(Path(document.original_filename).name.encode("utf-8"))
    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"inline; filename*=UTF-8''{safe_filename}",
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get(
    "/{document_id}/pages",
    response_model=list[DocumentPageResponse],
)
def get_document_pages(
    document_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.student_id == current_student.id,
        )
    )
    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )
    if document.active_processing_run_id is None:
        return []
    return list(
        db.scalars(
            select(DocumentPage)
            .where(
                DocumentPage.document_id == document.id,
                DocumentPage.processing_run_id
                == document.active_processing_run_id,
            )
            .order_by(DocumentPage.page_number)
        ).all()
    )

@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_document(
    document_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.student_id == current_student.id,
        )
    )
    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )
    storage_path = Path(document.storage_path)
    asset_dir = (
        storage_path.parent
        / "visual_assets"
        / str(document.id)
    )
    db.delete(document)
    db.commit()
    storage_path.unlink(missing_ok=True)
    shutil.rmtree(asset_dir, ignore_errors=True)
    return None

