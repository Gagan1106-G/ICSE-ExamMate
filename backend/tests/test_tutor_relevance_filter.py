"""Tests for precision gating on matrix-intent semantic retrieval."""

import unittest
from collections import Counter

from app.services.tutor_retrieval import (
    _filter_matrix_intent_candidates,
    _query_counts,
)


class MatrixIntentRelevanceFilterTests(unittest.TestCase):
    def _candidate(self, text, topic=None):
        context = f" Syllabus context: {topic}" if topic else ""
        return {
            "embedding_text": text + context,
            "result": {"excerpt": text, "topic_title": topic},
        }

    def test_array_multiplication_paraphrase_keeps_matrix_evidence_only(self):
        query = "What is the size of the output array after multiplying two arrays of numbers?"
        counts = _query_counts(query)
        lexical = {
            (7, 7): (5.0, {"excerpt": "Product AB is a matrix of order", "topic_title": "Matrices"}),
            (7, 11): (1.0, {"excerpt": "A and B are two end points", "topic_title": "Coordinate Geometry"}),
        }
        semantic = [
            self._candidate("Product AB is a matrix of order", "Matrices"),
            self._candidate("A and B are two end points", "Coordinate Geometry"),
            self._candidate("Survey conducted on 300 families", "Probability"),
            self._candidate("Scale and number of students", "Histograms and Ogives"),
        ]

        filtered_lexical, filtered_semantic = _filter_matrix_intent_candidates(
            counts, lexical, semantic
        )

        self.assertEqual(list(filtered_lexical.keys()), [(7, 7)])
        self.assertEqual(len(filtered_semantic), 1)
        self.assertIn("matrix", filtered_semantic[0]["embedding_text"].lower())

    def test_proposed_matrices_topic_is_allowed_as_context_anchor(self):
        counts = _query_counts("Matrices")
        candidate = self._candidate("Find the order of product AB", "Matrices")
        filtered_lexical, filtered_semantic = _filter_matrix_intent_candidates(
            counts, {}, [candidate]
        )
        self.assertEqual(filtered_lexical, {})
        self.assertEqual(filtered_semantic, [candidate])

    def test_plural_and_singular_matrix_forms_are_both_anchors(self):
        counts = _query_counts("matrix multiplication")
        singular = self._candidate("Given matrix A and matrix B")
        plural = self._candidate("Properties of matrices")
        filtered_lexical, filtered_semantic = _filter_matrix_intent_candidates(
            counts, {}, [singular, plural]
        )
        self.assertEqual(filtered_semantic, [singular, plural])

    def test_non_matrix_query_is_not_filtered(self):
        counts = _query_counts("Find the midpoint of two coordinate points")
        candidates = [
            self._candidate("Two points A and B on a line", "Coordinate Geometry"),
            self._candidate("A survey of families", "Probability"),
        ]
        lexical = {(7, 11): (1.0, {"excerpt": "Two points A and B", "topic_title": "Coordinate Geometry"})}
        filtered_lexical, filtered_semantic = _filter_matrix_intent_candidates(
            counts, lexical, candidates
        )
        self.assertEqual(filtered_lexical, lexical)
        self.assertEqual(filtered_semantic, candidates)

    def test_empty_matrix_anchor_returns_no_semantic_evidence(self):
        counts = _query_counts("What is the size of the output array after multiplying two arrays of numbers?")
        candidates = [self._candidate("A survey on number of families", "Probability")]
        filtered_lexical, filtered_semantic = _filter_matrix_intent_candidates(
            counts, {}, candidates
        )
        self.assertEqual(filtered_lexical, {})
        self.assertEqual(filtered_semantic, [])


if __name__ == "__main__":
    unittest.main()
