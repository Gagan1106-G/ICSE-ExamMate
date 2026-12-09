from types import SimpleNamespace
import random
import unittest

from app.services.practice_paper_generator import build_pattern_paper, build_combined_question_paper, extract_section_map


def doc(document_id, filename):
    return SimpleNamespace(id=document_id, original_filename=filename)


def record(document_id, question_number, text, question_type="mcq", marks=1):
    return {
        "question_id": document_id * 100 + len(question_number),
        "document_id": document_id,
        "filename": f"paper-{document_id}.pdf",
        "page_number": 2,
        "question_number": question_number,
        "parent_question_number": None,
        "family_question_number": question_number,
        "question_type": question_type,
        "marks": marks,
        "question_text": text,
        "analysis_text": text,
        "topic_title": None,
        "chapter_title": None,
        "topic_id": None,
        "subject_classification_source": "filename_inference",
    }


class PracticePaperGeneratorTests(unittest.TestCase):
    def test_extracts_section_and_part_labels_from_template_pages(self):
        pages = [SimpleNamespace(page_number=1, extracted_text="SECTION A (40 Marks)\nQuestion 1"),
                 SimpleNamespace(page_number=4, extracted_text="SECTION B (60 Marks)\nQuestion 2")]
        self.assertEqual({"1": "SECTION A", "2": "SECTION B"}, extract_section_map(pages))

    def test_builds_template_length_paper_from_multiple_owned_sources(self):
        template = doc(1, "2025 MAT template.pdf")
        source = doc(2, "2024 MAT source.pdf")
        template_pages = [SimpleNamespace(page_number=1, extracted_text="SECTION A (20 Marks)\nQuestion 1")]
        records = [
            record(1, "1(i)", "Find the arithmetic mean of the following distinct numerical observations and explain the calculation."),
            record(1, "1(ii)", "Determine the median of the following ordered numerical observations and show the working."),
            record(2, "4(i)", "Calculate the mode of the following grouped frequency distribution and show the complete working."),
            record(2, "4(ii)", "Find the probability of obtaining an even number on a fair die and explain your answer."),
        ]
        result = build_pattern_paper(
            template_document=template,
            source_documents=[template, source],
            records=records,
            template_pages=template_pages,
            other_pages_by_document={2: [SimpleNamespace(page_number=1, extracted_text="SECTION A (20 Marks)\nQuestion 4")]},
            rng=random.Random(11),
        )
        self.assertEqual(2, result["template_question_family_count"])
        self.assertEqual(2, result["generated_question_count"])
        self.assertEqual(2, len({item["document_id"] for item in result["questions"]}))
        self.assertEqual(["SECTION A", "SECTION A"], [item["section"] for item in result["questions"]])
        self.assertTrue(all(item["filename"] for item in result["questions"]))

    def test_combines_two_twenty_item_mcq_papers_as_forty_items(self):
        first = doc(1, "ICSE 2025 - 861 CTA - QP.pdf")
        second = doc(2, "ICSE 2024 - 861 CTA - QP.pdf")
        records = []
        for document_id in (1, 2):
            records.append({
                "question_id": document_id * 1000,
                "document_id": document_id,
                "page_number": 1,
                "question_number": "1",
                "parent_question_number": None,
                "question_type": "mcq_group",
                "marks": 20,
                "question_text": "Choose the correct answers to all the following questions in this compulsory MCQ section.",
            })
            for index, label in enumerate([
                "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x",
                "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx",
            ], start=1):
                records.append({
                    "question_id": document_id * 1000 + index,
                    "document_id": document_id,
                    "page_number": 2 + index // 5,
                    "question_number": f"1({label})",
                    "parent_question_number": "1",
                    "family_question_number": "1",
                    "question_type": "mcq",
                    "marks": 1,
                    "question_text": f"Which of the following statements correctly identifies the Java programming concept number {index} in this test item?",
                    "analysis_text": f"Which of the following statements correctly identifies the Java programming concept number {index} in this test item?",
                    "topic_id": None,
                    "topic_title": None,
                })
        result = build_combined_question_paper(
            source_documents=[first, second],
            template_document=first,
            records=records,
            pages_by_document={
                1: [SimpleNamespace(page_number=1, extracted_text="SECTION A (20 Marks)\nQuestion 1")],
                2: [SimpleNamespace(page_number=1, extracted_text="SECTION A (20 Marks)\nQuestion 1")],
            },
            rng=random.Random(7),
        )
        mcqs = [item for item in result["questions"] if item["question_type"] == "mcq"]
        self.assertEqual(40, result["mcq_item_count"])
        self.assertEqual(40, len(mcqs))
        self.assertEqual(40, result["question_item_count"])
        self.assertEqual(2, result["group_wrapper_rows_excluded"])
        self.assertEqual({1: 40}, {1: sum(item["marks"] == 1 for item in mcqs)})
        self.assertEqual({1, 2}, {item["document_id"] for item in mcqs})

    def test_rejects_single_source_document(self):
        template = doc(1, "template.pdf")
        with self.assertRaises(ValueError):
            build_pattern_paper(
                template_document=template,
                source_documents=[template],
                records=[],
                template_pages=[],
            )

    def test_template_must_be_one_of_the_selected_sources(self):
        with self.assertRaises(ValueError):
            build_pattern_paper(
                template_document=doc(1, "template.pdf"),
                source_documents=[doc(2, "source-a.pdf"), doc(3, "source-b.pdf")],
                records=[],
                template_pages=[],
            )


if __name__ == "__main__":
    unittest.main()
