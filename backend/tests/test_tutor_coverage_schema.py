import unittest

from app.schemas.tutor import SubjectCoverageResponse, PaperAnalysisResponse


class TutorCoverageSchemaTests(unittest.TestCase):
    def test_subject_coverage_preserves_identified_documents_and_reasons(self):
        response = SubjectCoverageResponse.model_validate({
            "total_active_papers": 1,
            "total_uploaded_documents": 2,
            "total_processed_documents": 2,
            "subjects": [{
                "subject_id": 1,
                "subject_code": "MAT",
                "subject_name": "Mathematics",
                "included_document_count": 1,
                "included_documents": [{
                    "document_id": 7,
                    "filename": "511 MAT - QP.pdf",
                    "classification_source": "filename_inference",
                }],
                "identified_upload_document_count": 2,
                "pending_question_extraction_count": 1,
                "excluded_document_count": 1,
                "excluded_documents": [{
                    "document_id": 8,
                    "filename": "math-textbook.pdf",
                    "reason": "Question extraction is pending.",
                    "likely_subjects": [{
                        "subject_id": 1,
                        "subject_name": "Mathematics",
                        "confidence": 0.94,
                        "source": "content_inference",
                        "matched_terms": ["chapter:algebra"],
                    }],
                }],
            }],
            "notes": [],
        })
        subject = response.subjects[0]
        self.assertEqual(subject.included_documents[0].document_id, 7)
        self.assertEqual(subject.excluded_documents[0].likely_subjects[0].source, "content_inference")
        self.assertEqual(subject.pending_question_extraction_count, 1)

    def test_paper_analysis_preserves_topic_id_for_topic_navigation(self):
        response = PaperAnalysisResponse.model_validate({
            "document_count": 1,
            "total_question_records": 1,
            "documents": [],
            "topic_frequency": [{
                "topic_id": 123,
                "topic_title": "Matrices",
                "chapter_title": "Algebra",
                "mapping_review_status": "inferred",
                "question_count": 1,
            }],
            "marks_distribution": [],
            "question_type_distribution": [],
            "filename_year_distribution": [],
            "high_mark_questions": [],
            "important_questions": [],
            "notes": [],
        })
        self.assertEqual(response.topic_frequency[0].topic_id, 123)


if __name__ == "__main__":
    unittest.main()
