import json
import unittest
from pathlib import Path

from app.services.subject_inference import paper_subject_code_hint


BACKEND = Path(__file__).resolve().parents[1]


class KannadaSyllabusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (BACKEND / "syllabus_data" / "icse_syllabus.json").open(encoding="utf-8") as handle:
            data = json.load(handle)
        cls.subjects = data["syllabus"][0]["subjects"]
        cls.kannada = next(item for item in cls.subjects if item["code"] == "KAN")

    def test_canonical_syllabus_has_ten_subjects_including_kannada(self):
        self.assertEqual(10, len(self.subjects))
        self.assertEqual("Kannada", self.kannada["name"])

    def test_kannada_tree_has_language_and_prescribed_texts_chapters(self):
        chapters = self.kannada["chapters"]
        self.assertEqual(["Language", "Prescribed Texts"], [chapter["title"] for chapter in chapters])
        language_titles = [topic["title"] for topic in chapters[0]["topics"]]
        self.assertEqual(["Composition", "Letter Writing", "Comprehension", "Grammar and Language Usage"], language_titles)

    def test_prescribed_text_options_match_the_2027_appendix(self):
        topics = chapters = self.kannada["chapters"][1]["topics"]
        titles = [topic["title"] for topic in topics]
        self.assertEqual([
            "Sahitya Sangama — Short Stories",
            "Sahitya Sangama — Poems",
            "Natya Mayuri — Novel",
            "Hoovi — Drama",
        ], titles)
        short_stories = [item["title"] for item in topics[0]["subtopics"]]
        self.assertEqual(5, len(short_stories))
        poems = [item["title"] for item in topics[1]["subtopics"]]
        self.assertEqual(5, len(poems))
        self.assertEqual(5, len(topics[2]["subtopics"]))
        self.assertEqual(7, len(topics[3]["subtopics"]))

    def test_kannada_official_paper_code_is_registered(self):
        self.assertEqual("KAN", paper_subject_code_hint("061 KAN - QP.pdf")[0])


if __name__ == "__main__":
    unittest.main()
