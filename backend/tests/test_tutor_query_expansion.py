"""Offline tests for context-aware tutor query normalization."""

import unittest
from collections import Counter

from app.services.tutor_retrieval import _expanded_terms, _query_counts, _score_text


class TutorQueryExpansionTests(unittest.TestCase):
    def test_array_multiplication_query_expands_to_matrix(self):
        query = "What is the size of the output array after multiplying two arrays of numbers?"
        counts = _query_counts(query)
        self.assertIn("matrix", counts)
        self.assertNotIn("number", counts)
        self.assertNotIn("size", counts)
        self.assertNotIn("output", counts)

    def test_matrix_topic_matches_array_multiplication_query(self):
        query = "What is the size of the output array after multiplying two arrays of numbers?"
        counts = _query_counts(query)
        variants = _expanded_terms(list(counts.keys()))
        score, matched = _score_text("Product AB is a matrix of order", counts, variants)
        self.assertGreater(score, 0)
        self.assertIn("matrix", matched)

    def test_generic_number_does_not_match_statistics_candidate_in_array_context(self):
        query = "What is the size of the output array after multiplying two arrays of numbers?"
        counts = _query_counts(query)
        variants = _expanded_terms(list(counts.keys()))
        score, matched = _score_text(
            "A survey was conducted on 300 families. Find the number of girls.",
            counts,
            variants,
        )
        self.assertEqual(score, 0)
        self.assertEqual(matched, set())

    def test_non_math_array_query_does_not_expand_to_matrix(self):
        counts = _query_counts("How do I sort an array of names in Python?")
        self.assertNotIn("matrix", counts)

    def test_matrix_plural_variants_still_match(self):
        counts = _query_counts("Matrices")
        variants = _expanded_terms(list(counts.keys()))
        score, matched = _score_text("This matrix has two rows.", counts, variants)
        self.assertGreater(score, 0)
        self.assertIn("matrix", matched)

    def test_whole_word_matching_avoids_substrings(self):
        counts = Counter({"array": 1})
        variants = _expanded_terms(["array"])
        score, matched = _score_text("The word arraylist is not an array.", counts, variants)
        self.assertEqual(score, 1)
        self.assertEqual(matched, {"array"})


if __name__ == "__main__":
    unittest.main()
