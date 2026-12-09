from types import SimpleNamespace
import unittest

from app.services.question_extractor_v8 import extract_questions_from_pages_v8


class QuestionExtractorV8Tests(unittest.TestCase):
    def test_extracts_all_twenty_roman_numbered_mcqs(self):
        roman = [
            "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x",
            "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx",
        ]
        lines = [
            "Question 1",
            "Choose the correct answers to the questions from the given options.",
            "(Do not copy the questions, write the correct answers only.)",
        ]
        for index, label in enumerate(roman, start=1):
            lines.extend([
                f"({label}) Question prompt number {index} asks about a clearly different concept.",
                "(a) Option A", "(b) Option B", "(c) Option C", "(d) Option D",
            ])
        lines.append("[20]")
        page = SimpleNamespace(page_number=2, extracted_text="\n".join(lines))

        rows = extract_questions_from_pages_v8(1, [page])
        mcqs = [row for row in rows if row["question_type"] == "mcq"]
        group = next(row for row in rows if row["question_number"] == "1")

        self.assertEqual(20, len(mcqs))
        self.assertEqual("1(xvi)", mcqs[15]["question_number"])
        self.assertEqual("1(xx)", mcqs[-1]["question_number"])
        self.assertEqual(20, group["marks"])
        self.assertEqual({1}, {row["marks"] for row in mcqs})

    def test_does_not_treat_group_marks_as_last_mcq_marks(self):
        text = """Question 1
Choose the correct answers to the questions from the given options.
(i) First question asks for a distinct factual answer.
(a) One
(b) Two
(ii) Second question asks for a different factual answer.
(a) Three
(b) Four
[2]
"""
        page = SimpleNamespace(page_number=1, extracted_text=text)
        rows = extract_questions_from_pages_v8(1, [page])
        mcqs = [row for row in rows if row["question_type"] == "mcq"]
        self.assertEqual(2, len(mcqs))
        self.assertEqual([1, 1], [row["marks"] for row in mcqs])

    def test_group_marks_before_mcq_children_are_distributed_after_parse(self):
        text = """Question 1
Choose the correct answers to the questions from the given options.
[20]
(i) First question asks for a distinct factual answer.
(a) One
(b) Two
(ii) Second question asks for a different factual answer.
(a) Three
(b) Four
"""
        page = SimpleNamespace(page_number=1, extracted_text=text)
        rows = extract_questions_from_pages_v8(1, [page])
        group = next(row for row in rows if row["question_number"] == "1")
        mcqs = [row for row in rows if row["question_type"] == "mcq"]
        self.assertEqual(20, group["marks"])
        self.assertEqual([10, 10], [row["marks"] for row in mcqs])

    def test_program_array_indices_are_not_misread_as_marks(self):
        text = """Question 1
Choose the correct answers to the questions from the given options.
(i) What is the output of int a[] = {1, 2}; System.out.println(a[1] + a[2]); choose the answer.
(a) 3
(b) 4
(c) 5
(d) 6
"""
        page = SimpleNamespace(page_number=1, extracted_text=text)
        rows = extract_questions_from_pages_v8(1, [page])
        mcq = next(row for row in rows if row["question_type"] == "mcq")
        self.assertIsNone(mcq["marks"])

    def test_non_mcq_mark_assignment_remains_available(self):
        text = """Question 2
Solve the following equation and show all working.
(i) Solve x + 2 = 5.
[2]
"""
        page = SimpleNamespace(page_number=1, extracted_text=text)
        rows = extract_questions_from_pages_v8(1, [page])
        item = next(row for row in rows if row["question_number"] == "2(i)")
        self.assertEqual(2, item["marks"])
        self.assertNotEqual("mcq", item["question_type"])


if __name__ == "__main__":
    unittest.main()
