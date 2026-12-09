from pathlib import Path
import shutil
import fitz
import pytesseract
from PIL import Image
from docx import Document as WordDocument
MAX_PAGES = 200
def _ocr_available() -> bool:
    return bool(shutil.which("tesseract"))
def _extract_pdf(path: Path):
    pages = []
    status = "processed"
    ocr_available = _ocr_available()
    with fitz.open(path) as pdf:
        if len(pdf) > MAX_PAGES:
            raise ValueError(f"PDF exceeds the {MAX_PAGES}-page limit.")
        for index, page in enumerate(pdf):
            text = page.get_text("text").strip()
            method = "text"
            if len(text) < 20:
                if ocr_available:
                    try:
                        pixmap = page.get_pixmap(
                            matrix=fitz.Matrix(2, 2),
                            alpha=False
                        )
                        image = Image.frombytes(
                            "RGB",
                            [pixmap.width, pixmap.height],
                            pixmap.samples
                        )
                        text = pytesseract.image_to_string(image).strip()
                        method = "ocr"
                        if not text:
                            method = "ocr_empty"
                            status = "needs_ocr"
                    except Exception:
                        text = ""
                        method = "ocr_failed"
                        status = "needs_ocr"
                else:
                    method = "needs_ocr"
                    status = "needs_ocr"
            pages.append({
                "page_number": index + 1,
                "extracted_text": text,
                "extraction_method": method,
                "character_count": len(text)
            })
    return pages, status
def _extract_docx(path: Path):
    document = WordDocument(path)
    parts = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)
    for table in document.tables:
        for row in table.rows:
            cells = [
                cell.text.strip().replace("\n", " ")
                for cell in row.cells
            ]
            parts.append(" | ".join(cells))
    text = "\n".join(parts).strip()
    return [{
        "page_number": 1,
        "extracted_text": text,
        "extraction_method": "docx",
        "character_count": len(text)
    }], "processed"
def _extract_txt(path: Path):
    text = path.read_text(encoding="utf-8-sig").strip()
    return [{
        "page_number": 1,
        "extracted_text": text,
        "extraction_method": "text",
        "character_count": len(text)
    }], "processed"
def _extract_image(path: Path):
    if not _ocr_available():
        return [{
            "page_number": 1,
            "extracted_text": "",
            "extraction_method": "ocr_unavailable",
            "character_count": 0
        }], "needs_ocr"
    try:
        with Image.open(path) as image:
            image = image.convert("RGB")
            text = pytesseract.image_to_string(image).strip()
    except Exception as exc:
        raise ValueError(f"Could not process image: {exc}") from exc
    if not text:
        return [{
            "page_number": 1,
            "extracted_text": "",
            "extraction_method": "ocr_empty",
            "character_count": 0
        }], "needs_ocr"
    return [{
        "page_number": 1,
        "extracted_text": text,
        "extraction_method": "ocr",
        "character_count": len(text)
    }], "processed"
def extract_document(path: Path, file_type: str):
    path = Path(path)
    file_type = file_type.lower().lstrip(".")
    if file_type == "pdf":
        return _extract_pdf(path)
    if file_type == "docx":
        return _extract_docx(path)
    if file_type == "txt":
        return _extract_txt(path)
    if file_type in {"png", "jpg", "jpeg"}:
        return _extract_image(path)
    raise ValueError(f"Unsupported document type: {file_type}")
