import importlib
import pkgutil
import unittest
from collections import Counter
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.models
from app.database.connection import Base
from app.models.chapter import Chapter
from app.models.document import Document, DocumentPage
from app.models.document_processing_run import DocumentProcessingRun
from app.models.exam_year import ExamYear
from app.models.extracted_question import ExtractedQuestion
from app.models.student import Student
from app.models.subject import Subject
from app.models.syllabus_version import SyllabusVersion
from app.models.topic import Topic
from app.services.subject_question_bank import load_subject_question_bank


class SubjectQuestionBankIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for module in pkgutil.iter_modules(app.models.__path__):
            if not module.name.startswith("__"):
                importlib.import_module(f"app.models.{module.name}")
        cls.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(cls.engine)
        cls.Session = sessionmaker(bind=cls.engine, autoflush=False, autocommit=False)

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def setUp(self):
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)
        self.db = self.Session()
        self.student = Student(full_name="Test Student", email="bank-test@example.com", hashed_password="not-real")
        self.comp = Subject(code="COMP", name="Computer Applications", description="Computer applications", display_order=1, is_active=True)
        self.mat = Subject(code="MAT", name="Mathematics", description="Mathematics", display_order=2, is_active=True)
        year = ExamYear(year=2027, name="ICSE 2027", is_active=True)
        self.db.add_all([self.student, self.comp, self.mat, year])
        self.db.flush()
        comp_version = SyllabusVersion(subject_id=self.comp.id, exam_year_id=year.id, version_number=1, version_label="2027", status="published")
        mat_version = SyllabusVersion(subject_id=self.mat.id, exam_year_id=year.id, version_number=1, version_label="2027", status="published")
        self.db.add_all([comp_version, mat_version])
        self.db.flush()
        comp_chapter = Chapter(syllabus_version_id=comp_version.id, chapter_number=1, title="Computer Applications")
        mat_chapter = Chapter(syllabus_version_id=mat_version.id, chapter_number=1, title="Statistics")
        self.db.add_all([comp_chapter, mat_chapter])
        self.db.flush()
        self.db.add_all([
            Topic(chapter_id=comp_chapter.id, topic_number=1, title="Objects and Classes"),
            Topic(chapter_id=mat_chapter.id, topic_number=1, title="Measures of Central Tendency"),
        ])
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def _add_paper(self, filename: str, doc_number: int, mcq_count: int = 20):
        document = Document(
            student_id=self.student.id,
            original_filename=filename,
            stored_filename=f"{doc_number}-{filename}",
            storage_path=f"/test-only/{doc_number}.pdf",
            file_type="pdf",
            document_type="question_paper",
            status="processed",
            file_size=1024,
            page_count=8,
        )
        self.db.add(document)
        self.db.flush()
        run = DocumentProcessingRun(
            document_id=document.id,
            pipeline_version="question-extractor-v8",
            trigger="question_extraction",
            status="succeeded",
            config_json={"parser_version": "question-extractor-v8"},
        )
        self.db.add(run)
        self.db.flush()
        document.active_processing_run_id = run.id
        document.active_question_run_id = run.id
        self.db.add(DocumentPage(
            document_id=document.id,
            processing_run_id=run.id,
            page_number=1,
            extracted_text=f"ICSE {filename} Computer Applications examination paper",
            extraction_method="text",
            character_count=75,
        ))
        self.db.add(ExtractedQuestion(
            document_id=document.id,
            processing_run_id=run.id,
            page_number=1,
            question_number="1",
            parent_question_number=None,
            question_type="mcq_group",
            marks=20,
            question_text="Choose the correct answer for each of the following items in this compulsory section.",
            confidence=0.95,
        ))
        for index in range(1, mcq_count + 1):
            labels = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx"]
            label = labels[index - 1] if index <= len(labels) else str(index)
            self.db.add(ExtractedQuestion(
                document_id=document.id,
                processing_run_id=run.id,
                page_number=2 + (index - 1) // 5,
                question_number=f"1({label})",
                parent_question_number="1",
                question_type="mcq",
                marks=1,
                question_text=f"Which option correctly answers the distinct Computer Applications question number {index} in the paper?",
                confidence=0.95,
            ))
        self.db.flush()
        return document

    def test_two_cta_papers_load_all_forty_mcq_items_and_ignore_math_paper(self):
        self._add_paper("ICSE 2025 - 861 CTA - QP.pdf", 1)
        self._add_paper("ICSE 2024 - 861 CTA - QP.pdf", 2)
        self._add_paper("ICSE 2025 - 511 MAT - QP.pdf", 3, mcq_count=5)
        self.db.commit()

        result = load_subject_question_bank(self.db, self.student, self.comp.id)
        mcqs = [item for item in result["questions"] if item["question_type"] == "mcq"]
        by_document = Counter(item["document_id"] for item in mcqs)

        self.assertEqual(2, result["documents_scanned"])
        self.assertEqual(40, result["mcq_item_count"])
        self.assertEqual(40, result["question_item_count"])
        self.assertEqual(2, result["question_group_count"])
        self.assertEqual([{"label": "20 marks", "count": 2}], result["question_group_marks_distribution"])
        self.assertEqual(40, len(mcqs))
        self.assertEqual([20, 20], sorted(by_document.values()))
        self.assertEqual(2, len({item["document_id"] for item in mcqs}))
        self.assertEqual(
            {"ICSE 2025 - 861 CTA - QP.pdf", "ICSE 2024 - 861 CTA - QP.pdf"},
            {item["filename"] for item in mcqs},
        )
        self.assertEqual(2, sum(1 for item in result["questions"] if item["question_type"] == "mcq_group"))
        self.assertEqual({"question-extractor-v8"}, {item["parser_version"] for item in result["documents"]})

    def test_filename_coded_papers_do_not_depend_on_content_inference(self):
        document = self._add_paper("ICSE 2025 - 861 CTA - QP.pdf", 11, mcq_count=1)
        self.db.commit()
        result = load_subject_question_bank(self.db, self.student, self.comp.id)
        self.assertEqual(1, len(result["documents"]))
        self.assertEqual("paper_code_inference", result["documents"][0]["subject_classification_source"])

    def test_inference_database_error_rolls_back_before_safe_fallback(self):
        self._add_paper("my-uploaded-study-material.pdf", 21, mcq_count=1)
        self.db.commit()
        with self.assertLogs("app.services.subject_question_bank", level="ERROR"):
            with patch("app.services.subject_question_bank.infer_documents_for_subjects", side_effect=RuntimeError("simulated database inference failure")), patch.object(self.db, "rollback", wraps=self.db.rollback) as rollback:
                result = load_subject_question_bank(self.db, self.student, self.comp.id)
        self.assertTrue(rollback.called)
        self.assertEqual("no_eligible_papers", result["status"])
        self.assertEqual([], result["documents"])

    def test_math_paper_cannot_become_computer_applications_paper_on_class_word(self):
        self._add_paper("ICSE 2025 - 511 MAT - QP.pdf", 12, mcq_count=1)
        self.db.commit()
        result = load_subject_question_bank(self.db, self.student, self.comp.id)
        self.assertEqual([], result["documents"])
        self.assertEqual("no_eligible_papers", result["status"])


if __name__ == "__main__":
    unittest.main()
