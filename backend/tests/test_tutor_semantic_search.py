"""Dependency-free unit tests for the local semantic-search adapter.

Run from backend with: python -m unittest tests.test_tutor_semantic_search
The tests use a fake embedder; they do not download a model or call a provider.
"""

import unittest
from unittest.mock import patch

from app.database.connection import settings
from app.services import tutor_semantic_search


class FakeEmbeddingModel:
    """Small deterministic embedder for exercising ranking/cache plumbing."""

    def embed(self, documents, batch_size=64):
        for document in documents:
            lowered = document.lower()
            if lowered.startswith("query:"):
                # Treat the paraphrase as the same concept as matrix-product content.
                yield [1.0, 0.0, 0.0]
            elif "matrix" in lowered or "matrices" in lowered or "product ab" in lowered:
                yield [0.98, 0.02, 0.0]
            else:
                yield [0.0, 1.0, 0.0]


class TutorSemanticSearchTests(unittest.TestCase):
    def setUp(self):
        self.original_enabled = settings.TUTOR_SEMANTIC_SEARCH_ENABLED
        self.original_threshold = settings.TUTOR_SEMANTIC_MIN_SCORE
        settings.TUTOR_SEMANTIC_SEARCH_ENABLED = True
        settings.TUTOR_SEMANTIC_MIN_SCORE = 0.35
        tutor_semantic_search.clear_semantic_cache()

    def tearDown(self):
        settings.TUTOR_SEMANTIC_SEARCH_ENABLED = self.original_enabled
        settings.TUTOR_SEMANTIC_MIN_SCORE = self.original_threshold
        tutor_semantic_search.clear_semantic_cache()

    def test_semantic_candidate_is_returned_with_score(self):
        candidate = {
            "embedding_text": "Question 1(xiv): product AB is a matrix of order",
            "result": {
                "document_id": 7,
                "filename": "511 MAT - QP.pdf",
                "page_number": 7,
                "source_type": "extracted_question",
            },
        }
        with patch.object(tutor_semantic_search, "_get_model", return_value=FakeEmbeddingModel()):
            ranked, status, note = tutor_semantic_search.semantic_search_candidates(
                "What is the size of the output array after multiplication?",
                [candidate],
            )

        self.assertEqual(status, "enabled")
        self.assertIsNone(note)
        self.assertEqual(len(ranked), 1)
        self.assertGreater(ranked[0][0], 0.9)
        self.assertAlmostEqual(ranked[0][1]["semantic_score"], ranked[0][0], places=4)

    def test_prefix_is_part_of_vector_cache_key(self):
        self.assertNotEqual(
            tutor_semantic_search._cache_key("same text", "query"),
            tutor_semantic_search._cache_key("same text", "passage"),
        )

    def test_disabled_by_setting_does_not_load_model(self):
        settings.TUTOR_SEMANTIC_SEARCH_ENABLED = False
        with patch.object(tutor_semantic_search, "_get_model") as get_model:
            ranked, status, note = tutor_semantic_search.semantic_search_candidates(
                "matrix product",
                [],
            )
        self.assertEqual(ranked, [])
        self.assertEqual(status, "disabled")
        self.assertIsNone(note)
        get_model.assert_not_called()


if __name__ == "__main__":
    unittest.main()
