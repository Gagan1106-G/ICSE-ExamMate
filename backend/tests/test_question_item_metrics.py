import unittest

from app.services.cross_paper_analytics import build_question_item_metrics


def mcq(document_id: int, number: str, text: str, parent: str = "1") -> dict:
    return {
        "document_id": document_id,
        "question_number": number,
        "parent_question_number": parent,
        "question_type": "mcq",
        "marks": 1,
        "question_text": text,
    }


class QuestionItemMetricTests(unittest.TestCase):
    def test_two_twenty_item_mcq_blocks_are_forty_items_not_two_wrappers(self):
        records = []
        for document_id in (10, 11):
            records.append({
                "document_id": document_id,
                "question_number": "1",
                "parent_question_number": None,
                "question_type": "mcq_group",
                "marks": 20,
                "question_text": "Choose the correct answer from the following options for each item in this section.",
            })
            for index in range(1, 21):
                roman = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx"][index - 1]
                records.append(mcq(document_id, f"1({roman})", f"Which statement correctly describes the distinct programming or subject concept number {index} in this sample question?"))

        result = build_question_item_metrics(records)

        self.assertEqual(40, result["question_item_count"])
        self.assertEqual(40, result["mcq_item_count"])
        self.assertEqual(40, result["question_item_marks_distribution"][0]["count"])
        self.assertEqual("1 marks", result["question_item_marks_distribution"][0]["label"])
        self.assertEqual(2, result["question_group_count"])
        self.assertEqual([{"label": "20 marks", "count": 2}], result["question_group_marks_distribution"])

    def test_parent_prompt_is_not_counted_twice_when_child_items_exist(self):
        records = [
            {
                "document_id": 1,
                "question_number": "2",
                "parent_question_number": None,
                "question_type": "short_answer",
                "marks": 4,
                "question_text": "Explain the following topic carefully and include two relevant examples in your answer.",
            },
            {
                "document_id": 1,
                "question_number": "2(i)",
                "parent_question_number": "2",
                "question_type": "short_answer",
                "marks": 2,
                "question_text": "Describe the first component and explain its purpose with a suitable example.",
            },
            {
                "document_id": 1,
                "question_number": "2(ii)",
                "parent_question_number": "2",
                "question_type": "short_answer",
                "marks": 2,
                "question_text": "Describe the second component and explain how it differs from the first.",
            },
        ]
        result = build_question_item_metrics(records)
        self.assertEqual(2, result["question_item_count"])
        self.assertEqual([{"label": "2 marks", "count": 2}], result["question_item_marks_distribution"])


if __name__ == "__main__":
    unittest.main()
