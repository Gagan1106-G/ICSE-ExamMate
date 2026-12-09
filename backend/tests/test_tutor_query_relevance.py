"""Regression tests for detailed-query relevance versus topic-only matches."""
import unittest

from app.services.tutor_retrieval import (
    _expanded_terms,
    _has_sufficient_question_anchors,
    _is_topic_browse_query,
    _matched_strong_terms,
    _query_counts,
)


class DetailedQueryRelevanceTests(unittest.TestCase):
    def _check(self, query: str, candidate: str) -> bool:
        counts = _query_counts(query)
        return _has_sufficient_question_anchors(
            candidate,
            counts,
            _expanded_terms(list(counts.keys())),
        )

    def test_probability_question_matches_specific_family_and_child_details(self):
        query = "What is the probability of selecting a family with two girl children?"
        candidate = (
            "A survey was conducted on 300 families having 2 children each. "
            "If one family is selected at random, find the probability that it will have two girl children."
        )
        self.assertTrue(self._check(query, candidate))

    def test_probability_query_rejects_quadratic_question_with_topic_only_mapping(self):
        query = "What is the probability of selecting a family with two girl children?"
        candidate = "Solve the quadratic equation and find its roots."
        self.assertFalse(self._check(query, candidate))

    def test_coordinate_query_requires_line_intersection_evidence(self):
        query = "Find the ratio in which the x-axis intersects the line segment joining two points."
        correct = "A and B are two end points of a line segment. If AB intersects the x-axis at P, find the ratio."
        self.assertTrue(self._check(query, correct))

    def test_coordinate_query_rejects_coordinate_topic_without_requested_relation(self):
        query = "Find the ratio in which the x-axis intersects the line segment joining two points."
        unrelated = "Graphically represent a parallelogram and reflect it in the coordinate axes."
        self.assertFalse(self._check(query, unrelated))

    def test_coordinate_query_rejects_similarity_question_with_generic_ratio_words(self):
        query = "Find the ratio in which the x-axis intersects the line segment joining two points."
        unrelated = "In two similar triangles, compare the ratio of their corresponding sides."
        self.assertFalse(self._check(query, unrelated))

    def test_histogram_query_matches_frequency_distribution_evidence(self):
        query = "How do I calculate the area or frequency distribution represented by a histogram?"
        candidate = "Draw a histogram for the following frequency distribution of marks."
        self.assertTrue(self._check(query, candidate))

    def test_histogram_query_rejects_mensuration_area_only(self):
        query = "How do I calculate the area or frequency distribution represented by a histogram?"
        candidate = "Find the total surface area of the cone."
        self.assertFalse(self._check(query, candidate))

    def test_topic_only_prompt_can_use_syllabus_mapping(self):
        counts = _query_counts("Explain probability")
        self.assertTrue(_is_topic_browse_query(counts))
        self.assertEqual(_matched_strong_terms("A random experiment is performed", counts, _expanded_terms(list(counts))), set())

    def test_detailed_prompt_is_not_treated_as_topic_browse(self):
        counts = _query_counts("What is the probability of selecting a family with two girl children?")
        self.assertFalse(_is_topic_browse_query(counts))

    def test_matrix_array_multiplication_alias_has_two_question_anchors(self):
        query = "What is the size of the output array after multiplying two arrays of numbers?"
        candidate = "Given matrix A and matrix B. Product AB is a matrix of order."
        self.assertTrue(self._check(query, candidate))


if __name__ == "__main__":
    unittest.main()
