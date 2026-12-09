import unittest
from pydantic import ValidationError

from app.schemas.tutor import TutorChatRequest, TutorChatResponse


class TutorChatSchemaTests(unittest.TestCase):
    def test_teaching_mode_defaults_to_explain(self):
        request = TutorChatRequest(message="Explain matrices")
        self.assertEqual(request.teaching_mode, "explain")

    def test_each_supported_teaching_mode_is_accepted(self):
        for mode in ("explain", "solve", "hint", "revise"):
            with self.subTest(mode=mode):
                request = TutorChatRequest(message="Explain matrices", teaching_mode=mode)
                self.assertEqual(request.teaching_mode, mode)

    def test_unknown_teaching_mode_is_rejected(self):
        with self.assertRaises(ValidationError):
            TutorChatRequest(message="Explain matrices", teaching_mode="do_everything")

    def test_response_defaults_citation_fields(self):
        response = TutorChatResponse(
            answer="A general explanation.",
            model="test-model",
            grounded_in_documents=False,
        )
        self.assertEqual(response.cited_source_ids, [])
        self.assertEqual(response.citation_status, "not_applicable")


if __name__ == "__main__":
    unittest.main()
