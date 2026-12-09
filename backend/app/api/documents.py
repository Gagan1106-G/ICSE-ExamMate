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
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.api.auth import get_current_student
from app.database.connection import get_db
from app.models.student import Student
from app.models.subject import Subject
from app.models.document import Document, DocumentPage
from app.models.document_processing_run import DocumentProcessingRun
from app.models.extracted_question import ExtractedQuestion
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
from app.models.learning_example import LearningExample
from app.models.practice_question import PracticeQuestion
from app.schemas.document import DocumentResponse, DocumentPageResponse
from app.services.document_extractor import extract_document
from app.services.visual_asset_service import generate_visual_assets
from app.services.document_region_extractor import extract_page_regions
from app.services.subject_inference import infer_subject_candidates, load_syllabus_profiles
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
    subject_id: int | None = Form(None),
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
    selected_subject = None
    if subject_id is not None:
        selected_subject = db.scalar(select(Subject).where(Subject.id == subject_id, Subject.is_active.is_(True)))
        if selected_subject is None:
            raise HTTPException(status_code=422, detail="Select a valid active ICSE subject.")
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
        subject_id=selected_subject.id if selected_subject else None,
        subject_classification_source="user_selected" if selected_subject else "unclassified",
        subject_classification_status="confirmed" if selected_subject else "pending_review",
        subject_confidence=1.0 if selected_subject else None,
        subject_evidence={"source": "user_selected", "subject_name": selected_subject.name} if selected_subject else None,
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
                "subject_id": selected_subject.id if selected_subject else None,
                "subject_classification_source": "user_selected" if selected_subject else "auto_detect",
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
        # Persist a conservative subject inference from the extracted document text.
        # Ambiguous documents stay unassigned and can be confirmed in the library.
        if document.subject_id is None and processing_status == "processed":
            extracted_text = "\n".join(
                str(page.get("extracted_text") or "") for page in extracted_pages
            )
            try:
                profiles = load_syllabus_profiles(db)
                candidates = infer_subject_candidates(document, extracted_text, profiles)
                ranked = sorted(
                    candidates.values(),
                    key=lambda item: float(item.get("score", 0)),
                    reverse=True,
                )
                best = ranked[0] if ranked else None
                runner_up = ranked[1] if len(ranked) > 1 else None
                clear_margin = runner_up is None or (
                    float(best.get("confidence", 0)) - float(runner_up.get("confidence", 0)) >= 0.08
                )
                if best and float(best.get("confidence", 0)) >= 0.62 and clear_margin:
                    document.subject_id = int(best["subject_id"])
                    document.subject_classification_status = "classified"
                    document.subject_confidence = float(best["confidence"])
                    classification_source = str(best.get("source") or "content_inference")
                    document.subject_classification_source = classification_source
                    document.subject_evidence = {
                        "source": classification_source,
                        "matched_terms": list(best.get("matched_terms") or [])[:12],
                        "subject_code": best.get("subject_code"),
                    }
                else:
                    document.subject_classification_status = "pending_review"
                    document.subject_classification_source = "unclassified"
                    document.subject_confidence = float(best.get("confidence")) if best else None
                    document.subject_evidence = {
                        "source": "ambiguous_or_insufficient_evidence",
                        "candidates": [
                            {"subject_id": int(item["subject_id"]), "subject_code": item.get("subject_code"),
                             "confidence": item.get("confidence"), "matched_terms": list(item.get("matched_terms") or [])[:8]}
                            for item in ranked[:3]
                        ],
                    }
            except Exception:
                # Subject inference is optional; preserve successful extraction.
                db.rollback()
                document = db.get(Document, document_id)
                processing_run = db.get(DocumentProcessingRun, run_id)
                if document is None or processing_run is None:
                    raise RuntimeError(
                        "Document records could not be restored after subject inference."
                    )
                # Restore extraction results lost during rollback.
                document.page_count = len(extracted_pages)
                document.status = processing_status
                # Keep classification pending for reviewer confirmation.
                document.subject_id = None
                document.subject_classification_status = "pending_review"
                document.subject_classification_source = "unclassified"
                document.subject_confidence = None
                document.subject_evidence = {
                    "source": "inference_unavailable"
                }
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
@router.get("/subject-summary")
def get_document_subject_summary(
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    """Return subject-specific upload and processing indicators for the signed-in student."""
    subjects = list(db.scalars(select(Subject).where(Subject.is_active.is_(True)).order_by(Subject.display_order, Subject.name)).all())
    documents = list(db.scalars(select(Document).where(Document.student_id == current_student.id).order_by(Document.created_at.desc())).all())
    by_subject: dict[int, list[Document]] = {}
    for document in documents:
        if document.subject_id is not None:
            by_subject.setdefault(document.subject_id, []).append(document)
    now_utc = datetime.now(timezone.utc)
    subject_rows = []
    for subject in subjects:
        subject_documents = by_subject.get(subject.id, [])
        latest_document = max(subject_documents, key=lambda doc: doc.created_at, default=None)
        latest_created_at = latest_document.created_at if latest_document else None
        if latest_created_at is not None and latest_created_at.tzinfo is None:
            latest_created_at = latest_created_at.replace(tzinfo=timezone.utc)
        has_recent_upload = bool(latest_created_at and (now_utc - latest_created_at).total_seconds() <= 24 * 60 * 60)
        document_rows = []
        for doc in subject_documents:
            question_count = 0
            if doc.active_question_run_id is not None:
                question_count = int(db.scalar(select(func.count(ExtractedQuestion.id)).where(
                    ExtractedQuestion.document_id == doc.id,
                    ExtractedQuestion.processing_run_id == doc.active_question_run_id,
                )) or 0)
            document_rows.append({
                "id": doc.id, "filename": doc.original_filename, "status": doc.status,
                "page_count": doc.page_count, "question_count": question_count,
                "active_question_run_id": doc.active_question_run_id,
                "created_at": doc.created_at,
                "classification_source": doc.subject_classification_source if doc.subject_classification_source and doc.subject_classification_source != "unclassified" else "unclassified",
            })
        subject_rows.append({
            "subject_id": subject.id, "subject_code": subject.code, "subject_name": subject.name,
            "upload_count": len(subject_documents),
            "new_upload_count": 1 if has_recent_upload else 0,
            "latest_filename": latest_document.original_filename if latest_document else None,
            "latest_document_id": latest_document.id if latest_document else None,
            "latest_upload_at": latest_document.created_at if latest_document else None,
            "analysed_count": sum(1 for doc in subject_documents if doc.active_question_run_id is not None),
            "processing_count": sum(1 for doc in subject_documents if doc.status == "processing"),
            "failed_count": sum(1 for doc in subject_documents if doc.status == "failed"),
            "latest_upload_at": max((doc.created_at for doc in subject_documents), default=None),
            "latest_status": max(subject_documents, key=lambda doc: doc.created_at).status if subject_documents else None,
            "documents": document_rows,
        })
    return {"subjects": subject_rows}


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
    # These learning-bank rows were created from this exact source document.
    # Remove only those source-derived rows; shared syllabus topics/lessons stay intact.
    db.query(LearningExample).filter(LearningExample.source_document_id == document.id).delete(synchronize_session=False)
    db.query(PracticeQuestion).filter(PracticeQuestion.source_document_id == document.id).delete(synchronize_session=False)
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

