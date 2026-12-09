from types import SimpleNamespace
from unittest import TestCase

from app.services.subject_inference import infer_subject_candidates, infer_topic_for_question, paper_subject_code_hint
from app.services.cross_paper_analytics import _subject_filename_matches


class SubjectInferenceTests(TestCase):
    def setUp(self):
        self.profiles = {
            10: {
                "subject_id": 10,
                "code": "HIS",
                "name": "History and Civics",
                "aliases": {"history and civics", "history civics", "hcg", "civics"},
                "chapters": {"The Union Legislature", "The Judiciary"},
                "topics": {
                    101: {"topic_id": 101, "title": "Lok Sabha", "description": "Powers and functions of Lok Sabha", "chapter_title": "The Union Legislature"},
                    102: {"topic_id": 102, "title": "The Supreme Court", "description": "Judicial functions", "chapter_title": "The Judiciary"},
                },
            },
            11: {
                "subject_id": 11,
                "code": "ENG-L",
                "name": "English Language",
                "aliases": {"english language"},
                "chapters": {"Letter Writing", "Unseen Comprehension"},
                "topics": {
                    111: {"topic_id": 111, "title": "Formal Letter Writing", "description": "Write a formal letter", "chapter_title": "Letter Writing"},
                },
            },
            12: {
                "subject_id": 12,
                "code": "ENG-LIT",
                "name": "English Literature",
                "aliases": {"english literature"},
                "chapters": {"Julius Caesar - William Shakespeare", "Treasure Chest - Poetry"},
                "topics": {
                    121: {"topic_id": 121, "title": "Act III", "description": "Julius Caesar", "chapter_title": "Julius Caesar - William Shakespeare"},
                },
            },
            13: {
                "subject_id": 13,
                "code": "MAT",
                "name": "Mathematics",
                "aliases": {"mathematics", "maths", "math", "mat"},
                "chapters": {"Commercial Mathematics"},
                "topics": {
                    131: {"topic_id": 131, "title": "Matrices", "description": "Matrix operations", "chapter_title": "Algebra"},
                },
            },
            14: {"subject_id": 14, "code": "PHY", "name": "Physics", "aliases": {"physics", "phy"}, "chapters": set(), "topics": {}},
            15: {"subject_id": 15, "code": "CHE", "name": "Chemistry", "aliases": {"chemistry", "che"}, "chapters": set(), "topics": {}},
            16: {"subject_id": 16, "code": "BIO", "name": "Biology", "aliases": {"biology", "bio"}, "chapters": set(), "topics": {}},
            17: {"subject_id": 17, "code": "GEO", "name": "Geography", "aliases": {"geography", "geo"}, "chapters": set(), "topics": {}},
            18: {"subject_id": 18, "code": "COMP", "name": "Computer Applications", "aliases": {"computer applications", "comp"}, "chapters": set(), "topics": {}},
            19: {"subject_id": 19, "code": "KAN", "name": "Kannada", "aliases": {"kannada", "kan"}, "chapters": set(), "topics": {}},
        }

    def test_short_syllabus_subject_code_in_filename_is_recognized(self):
        document = SimpleNamespace(original_filename="ICSE 2024 MAT Paper.pdf")
        results = infer_subject_candidates(document, "", self.profiles)
        self.assertIn(13, results)
        self.assertEqual(results[13]["source"], "filename_inference")

    def test_science_geography_and_computer_applications_content_is_classified(self):
        samples = [
            (14, "Explain electromagnetic induction in a household circuit."),
            (15, "Describe electrolysis of copper sulphate and the electrodes."),
            (16, "Explain photosynthesis and transpiration in green plants."),
            (17, "Describe soil resources and topographical map interpretation."),
            (18, "Explain object oriented programming using Java classes and objects."),
        ]
        for expected_subject_id, text in samples:
            with self.subTest(subject_id=expected_subject_id):
                results = infer_subject_candidates(SimpleNamespace(original_filename="Class X study material.pdf"), text, self.profiles)
                self.assertIn(expected_subject_id, results)
                self.assertEqual(results[expected_subject_id]["source"], "content_inference")

    def test_history_civics_document_is_inferred_from_hcg_and_topic_evidence(self):
        document = SimpleNamespace(original_filename="ICSE HCG Paper.pdf")
        text = "The Union Legislature consists of Lok Sabha and Rajya Sabha. Explain the powers and functions of the Lok Sabha."
        results = infer_subject_candidates(document, text, self.profiles)
        self.assertIn(10, results)
        self.assertEqual(results[10]["subject_code"], "HIS")
        self.assertEqual(results[10]["source"], "filename_inference")

    def test_english_language_document_uses_distinctive_writing_evidence(self):
        document = SimpleNamespace(original_filename="Class X practice worksheet.pdf")
        text = "Write a formal letter to the municipal commissioner. Prepare an email and a notice for the school event."
        results = infer_subject_candidates(document, text, self.profiles)
        self.assertIn(11, results)
        self.assertEqual(results[11]["source"], "content_inference")

    def test_english_literature_document_uses_syllabus_textual_evidence(self):
        document = SimpleNamespace(original_filename="Drama and poetry notes.pdf")
        text = "Julius Caesar by William Shakespeare. Read Act III and discuss Mark Antony's speech."
        results = infer_subject_candidates(document, text, self.profiles)
        self.assertIn(12, results)

    def test_generic_text_does_not_get_classified_as_history_only_for_using_the_word(self):
        document = SimpleNamespace(original_filename="General notes.pdf")
        text = "This is a history of our school and its mathematics club. Students enjoy reading books."
        results = infer_subject_candidates(document, text, self.profiles)
        self.assertNotIn(10, results)

    def test_generic_poetry_mention_does_not_by_itself_classify_english_literature(self):
        document = SimpleNamespace(original_filename="General school activities.pdf")
        text = "The school held a poetry recital and a drama club meeting during the annual day."
        results = infer_subject_candidates(document, text, self.profiles)
        self.assertNotIn(12, results)

    def test_hcg_filename_is_recognized_but_bare_world_history_is_not_forced_to_hcg(self):
        history_subject = SimpleNamespace(code="HIS", name="History and Civics")
        self.assertTrue(_subject_filename_matches("ICSE HCG Specimen Paper.pdf", history_subject))
        self.assertFalse(_subject_filename_matches("World History Reading Notes.pdf", history_subject))

    def test_official_icse_paper_codes_classify_all_supplied_subject_papers(self):
        samples = [
            ("011 ENG1 - QP.pdf", "ENG-L"),
            ("012 ENG2 - QP.pdf", "ENG-LIT"),
            ("061 KAN - QP.pdf", "KAN"),
            ("501 HCG1 - QP.pdf", "HIS"),
            ("502 HCG2 - QP.pdf", "GEO"),
            ("511 MAT - QP.pdf", "MAT"),
            ("521 SCI1 - QP.pdf", "PHY"),
            ("522 SCI2 - QP.pdf", "CHE"),
            ("523 SCI3 - QP.pdf", "BIO"),
            ("861 CTA - QP.pdf", "COMP"),
        ]
        profile_ids = {profile["code"]: subject_id for subject_id, profile in self.profiles.items()}
        for filename, expected_code in samples:
            with self.subTest(filename=filename):
                result = infer_subject_candidates(SimpleNamespace(original_filename=filename), "", self.profiles)
                self.assertIn(profile_ids[expected_code], result)
                self.assertEqual(result[profile_ids[expected_code]]["source"], "paper_code_inference")
                self.assertEqual(result[profile_ids[expected_code]]["confidence"], 0.99)

    def test_official_paper_code_in_first_page_text_is_recognised(self):
        document = SimpleNamespace(original_filename="uploaded-document.pdf")
        result = infer_subject_candidates(document, "HISTORY & CIVICS (H.C.G. Paper – 1)\nT26 501", self.profiles)
        self.assertIn(10, result)
        self.assertEqual(result[10]["source"], "paper_code_inference")
        self.assertEqual(paper_subject_code_hint("uploaded-document.pdf", "T26 502"), ("GEO", "content:ICSE cover-page code 502"))

    def test_referenced_source_paper_code_does_not_reclassify_a_study_pack(self):
        document = SimpleNamespace(original_filename="cs(2).pdf")
        text = (
            "Object-oriented programming. Computer Applications study pack. "
            "Your uploaded material: 511 MAT - QP.pdf · Q6(ii). "
            "Find the mean of the following frequency distribution."
        )
        result = infer_subject_candidates(document, text, self.profiles)
        self.assertIn(18, result)
        self.assertNotIn(13, result)
        self.assertIsNone(paper_subject_code_hint(document.original_filename, text))

    def test_official_cover_header_still_recognises_content_code(self):
        self.assertEqual(
            paper_subject_code_hint("uploaded-paper.pdf", "This paper consists of 12 pages.\nT26 861\nCOMPUTER APPLICATIONS"),
            ("COMP", "content:ICSE cover-page code 861"),
        )

    def test_exam_year_and_question_numbers_do_not_trigger_subject_codes(self):
        document = SimpleNamespace(original_filename="Class X notes 2025.pdf")
        result = infer_subject_candidates(document, "Question 1, question 2 and paper printed in 2025.", self.profiles)
        self.assertEqual(result, {})

    def test_paper_codes_match_only_the_intended_analytics_subject(self):
        self.assertTrue(_subject_filename_matches("ICSE 2025 - 502 HCG2 - QP.pdf", SimpleNamespace(code="GEO", name="Geography")))
        self.assertFalse(_subject_filename_matches("ICSE 2025 - 502 HCG2 - QP.pdf", SimpleNamespace(code="HIS", name="History and Civics")))
        self.assertTrue(_subject_filename_matches("ICSE 2025 - 521 SCI1 - QP.pdf", SimpleNamespace(code="PHY", name="Physics")))
        self.assertFalse(_subject_filename_matches("ICSE 2025 - 521 SCI1 - QP.pdf", SimpleNamespace(code="CHE", name="Chemistry")))

    def test_question_topic_suggestion_is_read_only_and_returns_topic_provenance(self):
        profiles = {
            1: {
                "subject_id": 1,
                "code": "MAT",
                "name": "Mathematics",
                "aliases": {"mathematics"},
                "chapters": {"Commercial Mathematics"},
                "topics": {
                    5: {"topic_id": 5, "title": "Goods and Services Tax (GST)", "description": "Tax calculation with CGST and SGST", "chapter_title": "Commercial Mathematics"},
                    6: {"topic_id": 6, "title": "Banking", "description": "Recurring deposit account", "chapter_title": "Commercial Mathematics"},
                },
            }
        }
        result = infer_topic_for_question("Calculate GST using CGST and SGST on the bill amount.", 1, profiles)
        self.assertIsNotNone(result)
        self.assertEqual(result["topic_id"], 5)
        self.assertEqual(result["mapping_kind"], "content_inference")
        self.assertEqual(result["mapping_review_status"], "inferred")
