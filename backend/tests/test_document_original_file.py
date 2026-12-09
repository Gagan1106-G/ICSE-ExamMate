"""Security-focused tests for serving a student's original uploaded PDF."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from fastapi import HTTPException

try:
    import jose  # noqa: F401
except ModuleNotFoundError:
    import sys
    import types
    from fastapi import APIRouter

    auth_stub = types.ModuleType("app.api.auth")
    auth_stub.router = APIRouter(prefix="/api/auth", tags=["Authentication"])
    auth_stub.get_current_student = lambda: None
    auth_stub.get_current_reviewer = lambda: None
    sys.modules["app.api.auth"] = auth_stub

from app.api.documents import get_original_document_file


class FakeDatabase:
    def __init__(self, document):
        self.document = document

    def scalar(self, _statement):
        return self.document


class OriginalDocumentFileTests(TestCase):
    def test_original_pdf_is_streamed_inline_for_owning_student(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            student_root = root / "17"
            student_root.mkdir()
            pdf_path = student_root / "paper.pdf"
            pdf_path.write_bytes(b"%PDF-1.7 test")
            document = SimpleNamespace(
                id=9,
                student_id=17,
                file_type="pdf",
                storage_path=str(pdf_path),
                original_filename="ICSE Mathematics.pdf",
            )
            with patch("app.api.documents.STORAGE_ROOT", root):
                response = get_original_document_file(
                    document_id=9,
                    current_student=SimpleNamespace(id=17),
                    db=FakeDatabase(document),
                )
            self.assertEqual(response.media_type, "application/pdf")
            self.assertEqual(Path(response.path), pdf_path)
            self.assertIn("inline", response.headers["content-disposition"])
            self.assertEqual(response.headers["cache-control"], "private, no-store")

    def test_original_file_outside_student_storage_is_not_served(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            outsider_file = root / "other-student.pdf"
            outsider_file.write_bytes(b"%PDF-1.7 test")
            document = SimpleNamespace(
                id=9,
                student_id=17,
                file_type="pdf",
                storage_path=str(outsider_file),
                original_filename="other-student.pdf",
            )
            with patch("app.api.documents.STORAGE_ROOT", root / "documents"):
                with self.assertRaises(HTTPException) as context:
                    get_original_document_file(
                        document_id=9,
                        current_student=SimpleNamespace(id=17),
                        db=FakeDatabase(document),
                    )
            self.assertEqual(context.exception.status_code, 404)

    def test_non_pdf_preview_is_rejected(self):
        document = SimpleNamespace(
            id=9,
            student_id=17,
            file_type="docx",
            storage_path="/unused/file.docx",
            original_filename="notes.docx",
        )
        with self.assertRaises(HTTPException) as context:
            get_original_document_file(
                document_id=9,
                current_student=SimpleNamespace(id=17),
                db=FakeDatabase(document),
            )
        self.assertEqual(context.exception.status_code, 415)
