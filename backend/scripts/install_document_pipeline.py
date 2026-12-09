from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"

FILES = {
    APP / "models" / "document.py": '''from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    storage_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_type: Mapped[str] = mapped_column(String(20), nullable=False)
    document_type: Mapped[str] = mapped_column(String(30), nullable=False, default="unclassified")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="processing")
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class DocumentPage(Base):
    __tablename__ = "document_pages"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    extraction_method: Mapped[str] = mapped_column(String(30), nullable=False)
    character_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
''',
    APP / "services" / "document_extractor.py": '''from pathlib import Path
import shutil

import fitz
from docx import Document as DocxDocument
from PIL import Image
import pytesseract


MAX_PDF_PAGES = 200


def _ocr_image(image: Image.Image) -> str | None:
    if not shutil.which("tesseract"):
        return None
    return pytesseract.image_to_string(image)


def extract_document(path: Path, file_type: str) -> tuple[list[dict], str]:
    pages: list[dict] = []

    if file_type == "pdf":
        pdf = fitz.open(path)
        if pdf.page_count > MAX_PDF_PAGES:
            raise ValueError(f"PDF exceeds the {MAX_PDF_PAGES}-page processing limit.")
        needs_ocr = False
        for index, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()
            method = "pdf_text"
            if len(text) < 20:
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                ocr_text = _ocr_image(image)
                if ocr_text is None:
                    needs_ocr = True
                    method = "ocr_unavailable"
                    text = ""
                else:
                    text = ocr_text.strip()
                    method = "ocr"
            pages.append({"page_number": index, "extracted_text": text, "extraction_method": method})
        pdf.close()
        return pages, "needs_ocr" if needs_ocr else "processed"

    if file_type == "docx":
        doc = DocxDocument(path)
        parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                if any(cells):
                    parts.append(" | ".join(cells))
        pages.append({"page_number": 1, "extracted_text": "\n".join(parts), "extraction_method": "docx_text"})
        return pages, "processed"

    if file_type == "txt":
        text = path.read_text(encoding="utf-8-sig")
        pages.append({"page_number": 1, "extracted_text": text, "extraction_method": "plain_text"})
        return pages, "processed"

    if file_type in {"png", "jpg", "jpeg"}:
        with Image.open(path) as image:
            ocr_text = _ocr_image(image.convert("RGB"))
        if ocr_text is None:
            pages.append({"page_number": 1, "extracted_text": "", "extraction_method": "ocr_unavailable"})
            return pages, "needs_ocr"
        pages.append({"page_number": 1, "extracted_text": ocr_text.strip(), "extraction_method": "ocr"})
        return pages, "processed"

    raise ValueError("Unsupported document type.")
''',
    APP / "schemas" / "document.py": '''from datetime import datetime
from pydantic import BaseModel, ConfigDict


class DocumentPageResponse(BaseModel):
    page_number: int
    extracted_text: str
    extraction_method: str
    character_count: int

    model_config = ConfigDict(from_attributes=True)


class DocumentResponse(BaseModel):
    id: int
    original_filename: str
    file_type: str
    document_type: str
    status: str
    file_size: int
    page_count: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
''',
    APP / "api" / "documents.py": '''from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import get_current_student
from app.database.connection import get_db
from app.models.student import Student
from app.models.document import Document, DocumentPage
from app.schemas.document import DocumentResponse, DocumentPageResponse
from app.services.document_extractor import extract_document


router = APIRouter(prefix="/api/documents", tags=["Documents"])
STORAGE_ROOT = Path(__file__).resolve().parents[2] / "storage" / "documents"
MAX_FILE_SIZE = 20 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}
MAX_PAGES = 200


def _detect_file_type(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Supported files: PDF, DOCX, TXT, PNG and JPG.")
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
        raise HTTPException(status_code=415, detail="The file contents do not match the selected file type.")
    return suffix.lstrip(".")


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form("unclassified"),
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    if document_type not in {"unclassified", "textbook", "question_paper", "other"}:
        raise HTTPException(status_code=422, detail="Invalid document_type.")
    content = await file.read(MAX_FILE_SIZE + 1)
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Maximum upload size is 20 MB.")

    original_name = Path(file.filename or "upload").name
    file_type = _detect_file_type(original_name, content)
    stored_name = f"{uuid4().hex}.{file_type}"
    student_dir = STORAGE_ROOT / str(current_student.id)
    student_dir.mkdir(parents=True, exist_ok=True)
    destination = student_dir / stored_name
    destination.write_bytes(content)

    try:
        extracted_pages, processing_status = extract_document(destination, file_type)
        if len(extracted_pages) > MAX_PAGES:
            raise ValueError(f"Document exceeds the {MAX_PAGES}-page processing limit.")
        document = Document(
            student_id=current_student.id,
            original_filename=original_name[:255],
            stored_filename=stored_name,
            storage_path=str(destination),
            file_type=file_type,
            document_type=document_type,
            status=processing_status,
            file_size=len(content),
            page_count=len(extracted_pages),
        )
        db.add(document)
        db.flush()
        for page in extracted_pages:
            text = page["extracted_text"]
            db.add(DocumentPage(
                document_id=document.id,
                page_number=page["page_number"],
                extracted_text=text,
                extraction_method=page["extraction_method"],
                character_count=len(text),
            ))
        db.commit()
        db.refresh(document)
        return document
    except HTTPException:
        db.rollback()
        destination.unlink(missing_ok=True)
        raise
    except Exception as exc:
        db.rollback()
        destination.unlink(missing_ok=True)
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail="The file could not be processed. Check that it is valid and readable.") from exc


@router.get("/", response_model=list[DocumentResponse])
def list_documents(current_student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    return list(db.scalars(select(Document).where(Document.student_id == current_student.id).order_by(Document.created_at.desc())).all())


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: int, current_student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    document = db.scalar(select(Document).where(Document.id == document_id, Document.student_id == current_student.id))
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    return document


@router.get("/{document_id}/pages", response_model=list[DocumentPageResponse])
def get_document_pages(document_id: int, current_student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    document = db.scalar(select(Document).where(Document.id == document_id, Document.student_id == current_student.id))
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    return list(db.scalars(select(DocumentPage).where(DocumentPage.document_id == document.id).order_by(DocumentPage.page_number)).all())


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, current_student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    document = db.scalar(select(Document).where(Document.id == document_id, Document.student_id == current_student.id))
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    storage_path = Path(document.storage_path)
    db.delete(document)
    db.commit()
    storage_path.unlink(missing_ok=True)
    return None
'''
}

def write_new(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise SystemExit(f"STOP: refusing to overwrite existing file: {path}")
    path.write_text(content, encoding="utf-8")
    print(f"CREATED: {path.relative_to(ROOT)}")

for path, content in FILES.items():
    write_new(path, content)

main_path = APP / "main.py"
main_text = main_path.read_text(encoding="utf-8")
if "documents_router" in main_text:
    raise SystemExit("STOP: documents router already appears in app/main.py; inspect before rerunning.")
main_text = main_text.replace(
    "from app.api.progress import router as progress_router",
    "from app.api.progress import router as progress_router\nfrom app.api.documents import router as documents_router"
)
main_text = main_text.replace(
    "from app.models.student_progress import StudentProgress",
    "from app.models.student_progress import StudentProgress\nfrom app.models.document import Document, DocumentPage"
)
main_text = main_text.replace(
    "app.include_router(progress_router)",
    "app.include_router(progress_router)\napp.include_router(documents_router)"
)
main_path.write_text(main_text, encoding="utf-8")
print("UPDATED: app/main.py")

requirements = ROOT / "requirements.txt"
req_text = requirements.read_text(encoding="utf-8")
needed = ["PyMuPDF>=1.24,<2", "python-docx>=1.1,<2", "Pillow>=10,<13", "pytesseract>=0.3.10,<1"]
additions = [item for item in needed if not any(line.strip().lower().startswith(item.split(">")[0].lower()) for line in req_text.splitlines())]
if additions:
    with requirements.open("a", encoding="utf-8") as handle:
        handle.write("\n\n# Document upload and extraction\n" + "\n".join(additions) + "\n")
    print("UPDATED: requirements.txt")
else:
    print("UNCHANGED: extraction dependencies already listed")

print("\nINSTALLER COMPLETED.")
print("Install dependencies, then restart the API.")
