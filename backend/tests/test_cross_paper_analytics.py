import unittest

from app.services.cross_paper_analytics import (
    build_paper_analysis_report,
    build_repeated_question_report,
    infer_year_from_filename,
    normalize_question_text,
)


def record(document_id, filename, number, text, topic="Matrices"):
    return {
        "question_id": document_id * 100 + len(number),
        "document_id": document_id,
        "filename": filename,
        "document_type": "question_paper",
        "page_number": 3,
        "question_number": number,
        "question_type": "calculation",
        "marks": 3,
        "question_text": text,
        "topic_title": topic,
        "chapter_title": "Algebra",
        "mapping_review_status": "proposed",
        "mapping_kind": "direct",
        "exam_year": infer_year_from_filename(filename),
        "exam_year_source": "filename_inference" if infer_year_from_filename(filename) else None,
    }


class CrossPaperAnalyticsTests(unittest.TestCase):
    def test_normalization_ignores_layout_and_case(self):
        self.assertEqual(
            normalize_question_text("Find the PRODUCT  AB.\n  Explain."),
            normalize_question_text("find the product ab explain"),
        )

    def test_year_is_only_inferred_when_present_in_filename(self):
        self.assertEqual(infer_year_from_filename("ICSE 2024 Mathematics.pdf"), 2024)
        self.assertIsNone(infer_year_from_filename("My Maths Notes.pdf"))

    def test_exact_repeats_require_two_different_documents(self):
        text = "Find the order of the product AB for the two given matrices A and B."
        rows = [
            record(7, "ICSE 2024 Mathematics.pdf", "1(xiv)", text),
            record(7, "ICSE 2024 Mathematics.pdf", "1(xv)", text),
            record(8, "ICSE 2023 Mathematics.pdf", "2(ii)", text),
        ]
        report = build_repeated_question_report(rows)
        self.assertEqual(len(report["exact_repeat_groups"]), 1)
        self.assertEqual(report["exact_repeat_groups"][0]["document_count"], 2)
        self.assertEqual(len(report["exact_repeat_groups"][0]["occurrences"]), 2)

    def test_same_paper_duplicate_is_not_cross_paper_repeat(self):
        text = "Find the order of the product AB for the two given matrices A and B."
        report = build_repeated_question_report([
            record(7, "ICSE 2024 Mathematics.pdf", "1(xiv)", text),
            record(7, "ICSE 2024 Mathematics.pdf", "1(xv)", text),
        ])
        self.assertEqual(report["exact_repeat_groups"], [])

    def test_similar_pair_comes_from_different_documents(self):
        left = "Calculate the area of the triangle using the coordinates of its three vertices and show all working steps."
        right = "Calculate the area of a triangle using coordinates of the three vertices and show the working steps."
        report = build_repeated_question_report([
            record(7, "ICSE 2024 Mathematics.pdf", "4(i)", left, "Coordinate Geometry"),
            record(8, "ICSE 2023 Mathematics.pdf", "3(ii)", right, "Coordinate Geometry"),
        ])
        self.assertTrue(report["similar_question_pairs"])
        pair = report["similar_question_pairs"][0]
        self.assertEqual(pair["left"]["document_id"], 7)
        self.assertEqual(pair["right"]["document_id"], 8)
        self.assertTrue(pair["same_mapped_topic"])
        self.assertGreaterEqual(pair["similarity_score"], 0.80)

    def test_short_generic_fragments_are_not_fuzzy_matches(self):
        report = build_repeated_question_report([
            record(7, "ICSE 2024 Mathematics.pdf", "1(a)", "Find the value."),
            record(8, "ICSE 2023 Mathematics.pdf", "2(b)", "Find the value."),
        ])
        self.assertEqual(report["similar_question_pairs"], [])

    def test_paper_analysis_includes_high_mark_questions_and_topics(self):
        from types import SimpleNamespace
        rows = [
            record(7, "ICSE 2024 Mathematics.pdf", "4(i)", "Calculate the area of a triangle using its coordinates and show all working steps.", "Coordinate Geometry"),
            record(7, "ICSE 2024 Mathematics.pdf", "4(ii)", "Find the order of product AB for two given matrices A and B.", "Matrices"),
        ]
        rows[0]["marks"] = 5
        rows[1]["marks"] = 3
        document = SimpleNamespace(id=7, original_filename="ICSE 2024 Mathematics.pdf", document_type="question_paper", page_count=16)
        report = build_paper_analysis_report([document], rows)
        self.assertEqual(report["document_count"], 1)
        self.assertEqual(report["total_question_records"], 2)
        self.assertEqual(len(report["high_mark_questions"]), 1)
        self.assertEqual(report["high_mark_questions"][0]["question_number"], "4(i)")
        self.assertEqual(report["topic_frequency"][0]["topic_title"], "Coordinate Geometry")

    def test_paper_analysis_notes_filename_year_inference(self):
        from types import SimpleNamespace
        document = SimpleNamespace(id=9, original_filename="ICSE 2023 Maths.pdf", document_type="question_paper", page_count=10)
        report = build_paper_analysis_report([document], [])
        self.assertEqual(report["filename_year_distribution"], [])
        self.assertIn("Exam-year groupings are inferred from document filenames", " ".join(report["notes"]))

    def test_important_questions_explain_their_review_reasons(self):
        from types import SimpleNamespace
        row = record(7, "ICSE 2024 Mathematics.pdf", "4(i)", "Prove the given statement using the properties of similar triangles and show all required working steps.", "Similarity")
        row["marks"] = 5
        report = build_paper_analysis_report([
            SimpleNamespace(id=7, original_filename="ICSE 2024 Mathematics.pdf", document_type="question_paper", page_count=16)
        ], [row], subject_id=1, subject_name="Mathematics")
        self.assertEqual(report["subject_name"], "Mathematics")
        self.assertTrue(report["important_questions"])
        self.assertTrue(any("5 marks" in reason for reason in report["important_questions"][0]["reasons"]))

    def test_filename_inference_alone_does_not_make_question_important(self):
        from types import SimpleNamespace
        row = record(5, "ICSE 2023 - 511 MAT.pdf", "5(i)(b)", "Find total bill amount including GST from the given values.", None)
        row["marks"] = 3
        row["subject_classification_source"] = "filename_inference"
        row["mapping_review_status"] = "unmapped"
        report = build_paper_analysis_report([
            SimpleNamespace(id=5, original_filename="ICSE 2023 - 511 MAT.pdf", document_type="question_paper", page_count=11)
        ], [row], subject_id=1, subject_name="Mathematics")
        self.assertEqual(report["important_questions"], [])

    def test_short_filename_inferred_fragments_are_excluded_from_priorities(self):
        from types import SimpleNamespace
        row = record(5, "ICSE 2023 - 511 MAT.pdf", "1(c)", "60o", None)
        row["marks"] = 5
        row["subject_classification_source"] = "filename_inference"
        report = build_paper_analysis_report([
            SimpleNamespace(id=5, original_filename="ICSE 2023 - 511 MAT.pdf", document_type="question_paper", page_count=11)
        ], [row], subject_id=1, subject_name="Mathematics")
        self.assertEqual(report["important_questions"], [])
        self.assertEqual(report["eligible_question_records"], 0)
        self.assertEqual(report["excluded_fragment_records"], 1)

    def test_filename_inferred_high_mark_substantive_question_remains_visible_but_unmapped(self):
        from types import SimpleNamespace
        row = record(5, "ICSE 2023 - 511 MAT.pdf", "6(i)", "Draw a histogram for the given daily wage frequency distribution and hence find the mode.", None)
        row["marks"] = 5
        row["subject_classification_source"] = "filename_inference"
        row["mapping_review_status"] = "unmapped"
        report = build_paper_analysis_report([
            SimpleNamespace(id=5, original_filename="ICSE 2023 - 511 MAT.pdf", document_type="question_paper", page_count=11)
        ], [row], subject_id=1, subject_name="Mathematics")
        self.assertEqual(len(report["important_questions"]), 1)
        item = report["important_questions"][0]
        self.assertIsNone(item["topic_title"])
        self.assertEqual(item["subject_classification_source"], "filename_inference")
        self.assertTrue(any("5 marks" in reason for reason in item["reasons"]))
        self.assertTrue(any("still needs syllabus-topic mapping" in reason for reason in item["reasons"]))

    def test_parent_prompt_is_combined_with_short_child_for_analysis(self):
        from types import SimpleNamespace
        parent = record(5, "ICSE 2023 Mathematics.pdf", "5(i)", "The following distribution gives daily wages of workers. Draw a histogram and find the mode.", None)
        child = record(5, "ICSE 2023 Mathematics.pdf", "5(i)(a)", "find the mode", None)
        child["parent_question_number"] = "5(i)"
        child["analysis_text"] = parent["question_text"] + " " + child["question_text"]
        child["marks"] = 3
        report = build_paper_analysis_report([
            SimpleNamespace(id=5, original_filename="ICSE 2023 Mathematics.pdf", document_type="question_paper", page_count=11)
        ], [parent, child])
        self.assertGreaterEqual(report["eligible_question_records"], 2)

    def test_repeated_report_reports_excluded_fragments(self):
        long_question = "Find the area of the triangle using the coordinates of its three vertices and show all working steps."
        report = build_repeated_question_report([
            record(7, "ICSE 2024 Mathematics.pdf", "4(i)", long_question),
            record(8, "ICSE 2023 Mathematics.pdf", "1(c)", "60o", None),
        ])
        self.assertEqual(report["total_question_records"], 2)
        self.assertEqual(report["eligible_question_records"], 1)
        self.assertEqual(report["excluded_fragment_records"], 1)

    def test_semantic_related_pair_uses_local_embeddings_when_available(self):
        from unittest.mock import patch
        left = record(7, "ICSE 2024 Mathematics.pdf", "4(i)", "Determine the dimensions of the resulting product after multiplying two given matrices A and B.", "Matrices")
        right = record(8, "ICSE 2023 Mathematics.pdf", "3(ii)", "Work out the resulting order when matrix A is multiplied by matrix B.", "Matrices")
        fake_vectors = [(1.0, 0.0), (0.0, 1.0)]
        with patch("app.services.cross_paper_analytics.embed_passages_locally", return_value=(fake_vectors, "enabled", None)), \
             patch("app.services.cross_paper_analytics.cosine_similarity", return_value=0.84):
            report = build_repeated_question_report([left, right])
        self.assertEqual(len(report["similar_question_pairs"]), 1)
        self.assertEqual(report["similar_question_pairs"][0]["similarity_method"], "local_semantic")


    def test_semantic_graph_questions_can_pair_with_limited_word_overlap(self):
        from unittest.mock import patch
        left = record(7, "ICSE 2024 Mathematics.pdf", "5(i)", "The histogram on the graph represents students of different heights. Use it to find the modal height and total students.", None)
        right = record(8, "ICSE 2023 Mathematics.pdf", "6(i)", "The wage distribution is provided in the table. Draw a histogram and hence determine the mode.", None)
        left["question_type"] = "graph"
        right["question_type"] = "graph"
        with patch("app.services.cross_paper_analytics.embed_passages_locally", return_value=([(1.0, 0.0), (0.0, 1.0)], "enabled", None)), \
             patch("app.services.cross_paper_analytics.cosine_similarity", return_value=0.81):
            report = build_repeated_question_report([left, right])
        self.assertEqual(len(report["similar_question_pairs"]), 1)
        self.assertEqual(report["similar_question_pairs"][0]["similarity_method"], "local_semantic")

    def test_semantic_unavailable_falls_back_to_lexical_comparison(self):
        from unittest.mock import patch
        left = "Calculate the area of the triangle using the coordinates of its three vertices and show all working steps."
        right = "Calculate the area of a triangle using coordinates of the three vertices and show the working steps."
        with patch("app.services.cross_paper_analytics.embed_passages_locally", return_value=([], "model_unavailable", "Model unavailable")):
            report = build_repeated_question_report([
                record(7, "ICSE 2024 Mathematics.pdf", "4(i)", left, "Coordinate Geometry"),
                record(8, "ICSE 2023 Mathematics.pdf", "3(ii)", right, "Coordinate Geometry"),
            ])
        self.assertTrue(report["similar_question_pairs"])
        self.assertEqual(report["similar_question_pairs"][0]["similarity_method"], "lexical")
        self.assertEqual(report["semantic_search_status"], "model_unavailable")


if __name__ == "__main__":
    unittest.main()

class CrossPaperDatabaseIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib
        import os
        import pkgutil
        os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
        os.environ.setdefault("SECRET_KEY", "cross-paper-test-only")
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        import app.models
        from app.database.connection import Base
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
        from app.database.connection import Base
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)
        self.db = self.Session()
        from app.models.student import Student
        from app.models.subject import Subject
        from app.models.exam_year import ExamYear
        from app.models.syllabus_version import SyllabusVersion
        from app.models.chapter import Chapter
        from app.models.topic import Topic
        self.student = Student(full_name="Test Student", email="test@example.com", hashed_password="not-a-real-password")
        self.db.add(self.student)
        subject = Subject(code="MAT", name="Mathematics", display_order=1, is_active=True)
        physics_subject = Subject(code="PHY", name="Physics", display_order=2, is_active=True)
        exam_year = ExamYear(year=2027, name="ICSE 2027", is_active=True)
        self.db.add_all([subject, physics_subject, exam_year])
        self.db.flush()
        version = SyllabusVersion(subject_id=subject.id, exam_year_id=exam_year.id, version_number=1, version_label="2027", status="published")
        physics_version = SyllabusVersion(subject_id=physics_subject.id, exam_year_id=exam_year.id, version_number=1, version_label="2027", status="published")
        self.db.add_all([version, physics_version])
        self.db.flush()
        chapter = Chapter(syllabus_version_id=version.id, chapter_number=1, title="Algebra")
        physics_chapter = Chapter(syllabus_version_id=physics_version.id, chapter_number=1, title="Light")
        self.db.add_all([chapter, physics_chapter])
        self.db.flush()
        self.topic = Topic(chapter_id=chapter.id, topic_number=1, title="Matrices")
        self.physics_topic = Topic(chapter_id=physics_chapter.id, topic_number=1, title="Refraction")
        self.db.add_all([self.topic, self.physics_topic])
        self.math_version_id = version.id
        self.physics_version_id = physics_version.id
        self.math_subject = subject
        self.physics_subject = physics_subject
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def _add_document(self, student_id, filename, question_text, question_number, topic=None, syllabus_version_id=None, add_mapping=True):
        from app.models.document import Document
        from app.models.document_processing_run import DocumentProcessingRun
        from app.models.extracted_question import ExtractedQuestion
        from app.models.question_topic_mapping import QuestionTopicMapping
        document = Document(
            student_id=student_id,
            original_filename=filename,
            stored_filename=f"{question_number}-{filename}",
            storage_path="/test-only/not-a-real-file",
            file_type="pdf",
            document_type="question_paper",
            status="processed",
            file_size=1024,
            page_count=3,
        )
        self.db.add(document)
        self.db.flush()
        run = DocumentProcessingRun(
            document_id=document.id,
            pipeline_version="test-parser",
            trigger="question_extraction",
            status="succeeded",
            config_json={},
        )
        self.db.add(run)
        self.db.flush()
        document.active_question_run_id = run.id
        self.db.flush()
        question = ExtractedQuestion(
            document_id=document.id,
            processing_run_id=run.id,
            page_number=2,
            question_number=question_number,
            question_type="calculation",
            marks=3,
            question_text=question_text,
            confidence=0.95,
        )
        self.db.add(question)
        self.db.flush()
        if add_mapping:
            mapping = QuestionTopicMapping(
                document_id=document.id,
                processing_run_id=run.id,
                extracted_question_id=question.id,
                syllabus_version_id=syllabus_version_id or self.math_version_id,
                topic_id=(topic or self.topic).id,
                mapping_kind="direct",
                classification_method="test",
                confidence=0.9,
                evidence_text=question_text,
                review_status="proposed",
            )
            self.db.add(mapping)
        self.db.commit()
        return document, question

    def test_collection_uses_only_active_question_run_and_owner(self):
        from app.models.student import Student
        from app.models.document_processing_run import DocumentProcessingRun
        from app.models.extracted_question import ExtractedQuestion
        from app.models.document import Document
        from app.services.cross_paper_analytics import collect_active_question_records
        doc, q = self._add_document(self.student.id, "ICSE 2024 Mathematics.pdf", "Find the order of product AB for matrices A and B.", "1(i)")
        old_run = DocumentProcessingRun(document_id=doc.id, pipeline_version="old", trigger="question_extraction", status="succeeded", config_json={})
        self.db.add(old_run)
        self.db.flush()
        self.db.add(ExtractedQuestion(document_id=doc.id, processing_run_id=old_run.id, page_number=1, question_number="old", question_type="calculation", question_text="Old inactive extraction text", confidence=0.5))
        other = Student(full_name="Other Student", email="other@example.com", hashed_password="not-a-real-password")
        self.db.add(other)
        self.db.flush()
        self._add_document(other.id, "ICSE 2023 Other.pdf", "Find the order of product AB for matrices A and B.", "2(i)")
        self.db.commit()
        documents, records = collect_active_question_records(self.db, self.student)
        self.assertEqual([item.id for item in documents], [doc.id])
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["question_text"], q.question_text)
        self.assertEqual(records[0]["topic_title"], "Matrices")
        self.assertEqual(records[0]["mapping_review_status"], "proposed")

    def test_selected_foreign_document_is_not_disclosed(self):
        from fastapi import HTTPException
        from app.models.student import Student
        from app.services.cross_paper_analytics import collect_active_question_records
        doc, _ = self._add_document(self.student.id, "ICSE 2024 Mathematics.pdf", "Find the order of product AB for matrices A and B.", "1(i)")
        other = Student(full_name="Other Student", email="other@example.com", hashed_password="not-a-real-password")
        self.db.add(other)
        self.db.commit()
        with self.assertRaises(HTTPException) as context:
            collect_active_question_records(self.db, other, [doc.id])
        self.assertEqual(context.exception.status_code, 404)

    def test_subject_filter_returns_only_questions_mapped_to_selected_subject(self):
        from app.services.cross_paper_analytics import collect_active_question_records
        self._add_document(self.student.id, "ICSE 2024 Mathematics.pdf", "Find the order of product AB for matrices A and B.", "1(i)")
        self._add_document(
            self.student.id,
            "ICSE 2024 Physics.pdf",
            "A ray of light passes from air into glass. Calculate the refractive index.",
            "2(i)",
            topic=self.physics_topic,
            syllabus_version_id=self.physics_version_id,
        )
        documents, records = collect_active_question_records(self.db, self.student, subject_id=self.math_subject.id)
        self.assertEqual(len(documents), 1)
        self.assertEqual(documents[0].original_filename, "ICSE 2024 Mathematics.pdf")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["topic_title"], "Matrices")

    def test_subject_coverage_is_scoped_to_student_and_subject_mappings(self):
        from app.models.student import Student
        from app.services.cross_paper_analytics import get_subject_coverage
        self._add_document(self.student.id, "ICSE 2024 Mathematics.pdf", "Find the order of product AB for matrices A and B.", "1(i)")
        self._add_document(
            self.student.id,
            "ICSE 2023 - 511 MAT.pdf",
            "Solve the quadratic equation and show all working steps for the given expression.",
            "3(i)",
            add_mapping=False,
        )
        self._add_document(
            self.student.id,
            "ICSE 2024 Physics.pdf",
            "A ray of light passes from air into glass. Calculate the refractive index.",
            "2(i)",
            topic=self.physics_topic,
            syllabus_version_id=self.physics_version_id,
        )
        other = Student(full_name="Other Student", email="other-coverage@example.com", hashed_password="not-a-real-password")
        self.db.add(other)
        self.db.flush()
        self._add_document(other.id, "ICSE 2023 Mathematics.pdf", "Find the order of product AB for matrices A and B.", "3(i)")
        self.db.commit()
        report = get_subject_coverage(self.db, self.student)
        math = next(item for item in report["subjects"] if item["subject_code"] == "MAT")
        physics = next(item for item in report["subjects"] if item["subject_code"] == "PHY")
        self.assertEqual(math["mapped_document_count"], 1)
        self.assertEqual(math["mapped_question_count"], 1)
        self.assertEqual(math["filename_inferred_document_count"], 1)
        self.assertEqual(math["filename_inferred_question_count"], 1)
        self.assertEqual(math["included_document_count"], 2)
        self.assertEqual(physics["mapped_document_count"], 1)
        self.assertEqual(report["total_active_papers"], 3)

    def test_subject_coverage_explains_why_uploaded_papers_are_excluded(self):
        from app.models.document import Document
        from app.services.cross_paper_analytics import get_subject_coverage

        self._add_document(
            self.student.id,
            "ICSE 2024 Physics.pdf",
            "A ray of light passes from air into glass. Calculate the refractive index.",
            "2(i)",
            topic=self.physics_topic,
            syllabus_version_id=self.physics_version_id,
        )
        self._add_document(
            self.student.id,
            "Unclassified practice paper.pdf",
            "Solve the quadratic equation and show all working steps for the given expression.",
            "3(i)",
            add_mapping=False,
        )
        not_processed = Document(
            student_id=self.student.id,
            original_filename="Unprocessed MAT paper.pdf",
            stored_filename="unprocessed-mat.pdf",
            storage_path="/tmp/unprocessed-mat.pdf",
            file_type="pdf",
            document_type="question_paper",
            status="succeeded",
            file_size=100,
            page_count=1,
            active_question_run_id=None,
        )
        self.db.add(not_processed)
        self.db.commit()

        report = get_subject_coverage(self.db, self.student)
        math = next(item for item in report["subjects"] if item["subject_code"] == "MAT")
        reasons = {item["filename"]: item["reason"] for item in math["excluded_documents"]}
        self.assertIn("ICSE 2024 Physics.pdf", reasons)
        self.assertIn("different syllabus subject", reasons["ICSE 2024 Physics.pdf"])
        self.assertIn("Unclassified practice paper.pdf", reasons)
        self.assertIn("does not clearly identify", reasons["Unclassified practice paper.pdf"])
        self.assertIn("Unprocessed MAT paper.pdf", reasons)
        self.assertIn("no active question-extraction run", reasons["Unprocessed MAT paper.pdf"])

    def test_clear_subject_filename_fallback_includes_unmapped_questions_with_label(self):
        from app.services.cross_paper_analytics import collect_active_question_records
        self._add_document(
            self.student.id,
            "ICSE 2023 - 511 MAT.pdf",
            "Solve the quadratic equation and show all working steps for the given expression.",
            "2(i)",
            add_mapping=False,
        )
        documents, records = collect_active_question_records(self.db, self.student, subject_id=self.math_subject.id)
        self.assertEqual(len(documents), 1)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["subject_classification_source"], "filename_inference")
        self.assertEqual(records[0]["mapping_review_status"], "unmapped")
        self.assertIsNone(records[0]["topic_title"])

    def test_filename_fallback_does_not_override_conflicting_subject_mapping(self):
        from app.services.cross_paper_analytics import collect_active_question_records
        self._add_document(
            self.student.id,
            "ICSE 2024 Mathematics.pdf",
            "A ray of light passes from air into glass. Calculate the refractive index.",
            "2(i)",
            topic=self.physics_topic,
            syllabus_version_id=self.physics_version_id,
        )
        documents, records = collect_active_question_records(self.db, self.student, subject_id=self.math_subject.id)
        self.assertEqual(documents, [])
        self.assertEqual(records, [])

    def test_subject_specific_reports_exclude_rejected_mappings(self):
        from app.services.cross_paper_analytics import collect_active_question_records
        document, question = self._add_document(self.student.id, "ICSE 2024 Mathematics.pdf", "Find the order of product AB for matrices A and B.", "1(i)")
        from app.models.question_topic_mapping import QuestionTopicMapping
        mapping = self.db.query(QuestionTopicMapping).filter_by(extracted_question_id=question.id).one()
        mapping.review_status = "rejected"
        self.db.commit()
        documents, records = collect_active_question_records(self.db, self.student, subject_id=self.math_subject.id)
        self.assertEqual(documents, [])
        self.assertEqual(records, [])


    def test_subject_filter_is_applied_before_analysis_record_cap(self):
        from unittest.mock import patch
        from app.services.cross_paper_analytics import collect_active_question_records

        # The unrelated Physics paper is inserted last and therefore sorts first
        # by created_at. A global LIMIT-before-filter would lose the Mathematics
        # question when the report cap is small.
        math_doc, _ = self._add_document(
            self.student.id,
            "ICSE 2024 - 511 MAT.pdf",
            "Find the order of the product AB for the given matrices A and B, showing the required calculation.",
            "1(xiv)",
            add_mapping=False,
        )
        self._add_document(
            self.student.id,
            "ICSE 2024 - 521 SCI1.pdf",
            "Explain electromagnetic induction and state one practical application of the principle.",
            "2(i)",
            topic=self.physics_topic,
            syllabus_version_id=self.physics_version_id,
        )
        with patch("app.services.cross_paper_analytics.MAX_ANALYSIS_RECORDS", 1):
            documents, records = collect_active_question_records(
                self.db,
                self.student,
                subject_id=self.math_subject.id,
                include_empty_documents=True,
            )
        self.assertEqual([doc.id for doc in documents], [math_doc.id])
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["subject_classification_source"], "filename_inference")

    def test_question_bank_can_list_subject_paper_with_empty_active_extraction(self):
        from app.models.document import Document
        from app.models.document_processing_run import DocumentProcessingRun
        from app.services.cross_paper_analytics import collect_active_question_records

        document = Document(
            student_id=self.student.id,
            original_filename="ICSE 2024 - 511 MAT - recheck.pdf",
            stored_filename="mat-empty-active-run.pdf",
            storage_path="/test-only/not-a-real-file",
            file_type="pdf",
            document_type="question_paper",
            status="processed",
            file_size=1024,
            page_count=3,
        )
        self.db.add(document)
        self.db.flush()
        run = DocumentProcessingRun(
            document_id=document.id,
            pipeline_version="test-parser",
            trigger="question_extraction",
            status="succeeded",
            config_json={"record_count": 0},
        )
        self.db.add(run)
        self.db.flush()
        document.active_question_run_id = run.id
        self.db.commit()

        visible_documents, visible_records = collect_active_question_records(
            self.db,
            self.student,
            subject_id=self.math_subject.id,
            include_empty_documents=True,
        )
        hidden_documents, hidden_records = collect_active_question_records(
            self.db,
            self.student,
            subject_id=self.math_subject.id,
            include_empty_documents=False,
        )
        self.assertEqual([doc.id for doc in visible_documents], [document.id])
        self.assertEqual(visible_records, [])
        self.assertEqual(hidden_documents, [])
        self.assertEqual(hidden_records, [])

class QuestionFamilyAnalyticsTests(unittest.TestCase):
    """Regression tests for family-level comparison and boilerplate rejection."""

    def _family_record(self, document_id, filename, number, text, *, parent=None, family=None, marks=3, topic=None):
        row = record(document_id, filename, number, text, topic)
        row["parent_question_number"] = parent
        row["family_question_number"] = family or number
        row["marks"] = marks
        return row

    def test_common_mcq_instructions_do_not_create_a_similar_pair(self):
        from unittest.mock import patch
        left = self._family_record(
            5, "ICSE 2023 - 511 MAT.pdf", "1(i)",
            "Choose the correct answers to the questions from the given options. "
            "Do not copy the questions, write the correct answers only. [15] "
            "If the given matrix equation is satisfied, find the values of x and y respectively.",
            topic=None,
        )
        right = self._family_record(
            7, "511 MAT - QP.pdf", "1(i)",
            "Choose the correct answers to the questions from the given options. "
            "Do not copy the questions, write the correct answers only. [15] "
            "The numbers are in proportion. Find the value of x from the given terms.",
            topic=None,
        )
        with patch("app.services.cross_paper_analytics.embed_passages_locally", return_value=([(1.0, 0.0), (0.0, 1.0)], "enabled", None)), \
             patch("app.services.cross_paper_analytics.cosine_similarity", return_value=0.99):
            report = build_repeated_question_report([left, right])
        self.assertEqual(report["similar_question_pairs"], [])
        self.assertNotIn("choose the correct answers", report["exact_repeat_groups"])

    def test_question_family_combines_parent_and_children_once(self):
        from unittest.mock import patch
        left_stem = "In the given figure O is the centre of a circle. PQ is a tangent to the circle and chord AB meets the tangent. Find the required angles."
        right_stem = "In the given figure O is the centre of a circle. PQ is tangent to the circle and AB equals AC. Find the unknown angles."
        rows = [
            self._family_record(5, "ICSE 2023 - 511 MAT.pdf", "4(iii)", left_stem, family="4(iii)"),
            self._family_record(5, "ICSE 2023 - 511 MAT.pdf", "4(iii)(a)", "Find the angle at the point of contact.", parent="4(iii)", family="4(iii)", marks=None),
            self._family_record(5, "ICSE 2023 - 511 MAT.pdf", "4(iii)(b)", "Find the angle subtended by the chord.", parent="4(iii)", family="4(iii)", marks=None),
            self._family_record(7, "511 MAT - QP.pdf", "10(iii)", right_stem, family="10(iii)"),
            self._family_record(7, "511 MAT - QP.pdf", "10(iii)(a)", "Find the angle at B.", parent="10(iii)", family="10(iii)", marks=None),
        ]
        for child in rows:
            if child.get("parent_question_number"):
                child["analysis_text"] = (
                    left_stem + " " + child["question_text"]
                    if child["document_id"] == 5
                    else right_stem + " " + child["question_text"]
                )
        with patch("app.services.cross_paper_analytics.embed_passages_locally", return_value=([(1.0, 0.0), (0.0, 1.0)], "enabled", None)), \
             patch("app.services.cross_paper_analytics.cosine_similarity", return_value=0.91):
            report = build_repeated_question_report(rows)
        self.assertEqual(report["question_family_count"], 2)
        self.assertEqual(report["similar_question_family_pairs"], 1)
        self.assertEqual(len(report["similar_question_pairs"]), 1)
        pair = report["similar_question_pairs"][0]
        self.assertEqual(pair["left"]["question_number"], "4(iii)")
        self.assertIn("4(iii)(b)", pair["left"]["family_member_question_numbers"])
        self.assertEqual(pair["left"]["family_member_count"], 3)
        self.assertTrue(pair["match_reason"])

    def test_inequation_questions_are_compared_as_complete_families(self):
        left = self._family_record(
            5, "ICSE 2023 - 511 MAT.pdf", "5(ii)",
            "Solve the following inequation. Write down the solution set and represent it on the real number line.",
            family="5(ii)",
        )
        right = self._family_record(
            7, "511 MAT - QP.pdf", "9(i)",
            "Solve the following inequation, write the solution set and represent it on the real number line.",
            family="9(i)",
        )
        from unittest.mock import patch
        with patch("app.services.cross_paper_analytics.embed_passages_locally", return_value=([], "disabled", None)):
            report = build_repeated_question_report([left, right])
        self.assertEqual(len(report["similar_question_pairs"]), 1)
        self.assertIn("inequation solving", report["similar_question_pairs"][0]["match_reason"])

    def test_ogive_questions_are_related_at_family_level(self):
        from unittest.mock import patch
        left = self._family_record(
            5, "ICSE 2023 - 511 MAT.pdf", "10(ii)",
            "Use graph paper to answer this question. Draw an ogive for the distribution of weights of students. Use the ogive to find the median and percentage.",
            family="10(ii)", topic=None,
        )
        right = self._family_record(
            7, "511 MAT - QP.pdf", "7(ii)",
            "Using graph paper, draw an ogive for the distribution of weight in kilograms of students. Use the ogive to estimate the median weight and percentage.",
            family="7(ii)", topic=None,
        )
        with patch("app.services.cross_paper_analytics.embed_passages_locally", return_value=([(1.0, 0.0), (0.0, 1.0)], "enabled", None)), \
             patch("app.services.cross_paper_analytics.cosine_similarity", return_value=0.89):
            report = build_repeated_question_report([left, right])
        self.assertEqual(len(report["similar_question_pairs"]), 1)
        self.assertIn("ogive", report["similar_question_pairs"][0]["shared_concept_anchors"])

    def test_family_text_does_not_repeat_parent_prompt_per_child(self):
        from app.services.cross_paper_analytics import _build_question_families
        stem = "The following distribution gives the daily wages of workers. Draw a histogram and find the mode."
        rows = [
            self._family_record(5, "ICSE 2023 Mathematics.pdf", "6(i)", stem, family="6(i)"),
            self._family_record(5, "ICSE 2023 Mathematics.pdf", "6(i)(a)", "Find the modal class.", parent="6(i)", family="6(i)", marks=None),
            self._family_record(5, "ICSE 2023 Mathematics.pdf", "6(i)(b)", "Calculate the mode.", parent="6(i)", family="6(i)", marks=None),
        ]
        rows[1]["analysis_text"] = stem + " Find the modal class."
        rows[2]["analysis_text"] = stem + " Calculate the mode."
        families = _build_question_families(rows)
        self.assertEqual(len(families), 1)
        self.assertEqual(families[0]["family_text"].count(stem), 1)
        self.assertIn("Find the modal class", families[0]["family_text"])
        self.assertIn("Calculate the mode", families[0]["family_text"])

    def test_paper_analysis_prioritizes_one_parent_family_not_each_subpart(self):
        from types import SimpleNamespace
        parent = self._family_record(
            7, "511 MAT - QP.pdf", "7(ii)",
            "Using graph paper draw an ogive for the distribution of weights of students and estimate the median weight.",
            family="7(ii)", marks=5, topic="Histograms and Ogives",
        )
        child_a = self._family_record(
            7, "511 MAT - QP.pdf", "7(ii)(a)", "Find the median weight of the students.",
            parent="7(ii)", family="7(ii)", marks=None, topic="Histograms and Ogives",
        )
        child_a["analysis_text"] = parent["question_text"] + " " + child_a["question_text"]
        child_b = self._family_record(
            7, "511 MAT - QP.pdf", "7(ii)(b)", "Find the percentage of students above the stated weight.",
            parent="7(ii)", family="7(ii)", marks=None, topic="Histograms and Ogives",
        )
        child_b["analysis_text"] = parent["question_text"] + " " + child_b["question_text"]
        document = type("DocumentStub", (), {
            "id": 7, "original_filename": "511 MAT - QP.pdf",
            "document_type": "question_paper", "page_count": 16,
        })()
        report = build_paper_analysis_report([document], [parent, child_a, child_b], subject_id=1, subject_name="Mathematics")
        self.assertEqual(report["question_family_count"], 1)
        self.assertEqual(len(report["important_questions"]), 1)
        self.assertEqual(report["important_questions"][0]["question_number"], "7(ii)")
        self.assertEqual(report["important_questions"][0]["family_member_count"], 3)
        self.assertEqual(report["important_questions"][0]["marks"], 5)

    def test_different_mcq_content_does_not_match_even_with_shared_instructions(self):
        from app.services.cross_paper_analytics import strip_exam_boilerplate
        mcq_header = "Choose the correct answers to the questions from the given options. Do not copy the questions, write the correct answers only. [15]"
        left = strip_exam_boilerplate(mcq_header + " If two matrices are multiplied, find the order of the product AB.")
        right = strip_exam_boilerplate(mcq_header + " The following four terms are in proportion. Find the value of x.")
        self.assertNotIn("choose the correct answers", left.casefold())
        self.assertNotIn("do not copy the questions", right.casefold())
        self.assertNotEqual(left, right)


    def test_repeated_family_report_validates_against_response_schema(self):
        from unittest.mock import patch
        from app.schemas.tutor import RepeatedQuestionsResponse
        left = self._family_record(
            5, "ICSE 2023 - 511 MAT.pdf", "5(ii)",
            "Solve the following inequation and represent the solution set on the real number line.",
            family="5(ii)",
        )
        right = self._family_record(
            7, "511 MAT - QP.pdf", "9(i)",
            "Solve the following inequation and represent its solution set on the real number line.",
            family="9(i)",
        )
        with patch("app.services.cross_paper_analytics.embed_passages_locally", return_value=([], "disabled", None)):
            report = build_repeated_question_report([left, right], 1, "Mathematics")
        parsed = RepeatedQuestionsResponse.model_validate(report)
        self.assertEqual(parsed.question_family_count, 2)
        self.assertEqual(parsed.similar_question_family_pairs, len(parsed.similar_question_pairs))

    def test_paper_analysis_family_report_validates_against_response_schema(self):
        from types import SimpleNamespace
        from app.schemas.tutor import PaperAnalysisResponse
        parent = self._family_record(
            7, "511 MAT - QP.pdf", "7(ii)",
            "Using graph paper, draw an ogive for the distribution of student weights and estimate the median.",
            family="7(ii)", marks=5, topic="Histograms and Ogives",
        )
        child = self._family_record(
            7, "511 MAT - QP.pdf", "7(ii)(a)",
            "Find the median weight of the students.",
            parent="7(ii)", family="7(ii)", marks=None, topic="Histograms and Ogives",
        )
        child["analysis_text"] = parent["question_text"] + " " + child["question_text"]
        document = SimpleNamespace(
            id=7, original_filename="511 MAT - QP.pdf",
            document_type="question_paper", page_count=16,
        )
        report = build_paper_analysis_report([document], [parent, child], 1, "Mathematics")
        parsed = PaperAnalysisResponse.model_validate(report)
        self.assertEqual(parsed.question_family_count, 1)
        self.assertEqual(parsed.important_questions[0].family_member_count, 2)
