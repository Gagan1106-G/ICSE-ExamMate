"""Regression tests for explicit histogram-intent retrieval."""
import unittest

from app.services.tutor_retrieval import (
    _has_histogram_evidence,
    _is_histogram_intent,
    _query_counts,
    _required_anchor_count,
)


class HistogramIntentTests(unittest.TestCase):
    def test_explicit_histogram_query_is_detected(self):
        query = "How do I calculate the area or frequency distribution represented by a histogram?"
        self.assertTrue(_is_histogram_intent(query))

    def test_frequency_distribution_alone_is_not_histogram_intent(self):
        self.assertFalse(_is_histogram_intent("Find the mean of the frequency distribution."))

    def test_histogram_question_is_accepted_with_direct_anchor(self):
        question = (
            "The histogram drawn on the graph represents the number of students "
            "of different heights. Using the graph, answer the following."
        )
        self.assertTrue(_has_histogram_evidence(question))

    def test_step_deviation_mean_question_is_not_histogram_evidence(self):
        question = (
            "Find the mean of the following frequency distribution using "
            "step-deviation method. Take assumed mean = 28."
        )
        self.assertFalse(_has_histogram_evidence(question))

    def test_ogive_question_is_not_mislabelled_as_histogram(self):
        question = "Using a graph paper, draw an ogive for the following distribution."
        self.assertFalse(_has_histogram_evidence(question))

    def test_histogram_query_does_not_need_two_generic_anchors(self):
        query = "How do I calculate the area or frequency distribution represented by a histogram?"
        counts = _query_counts(query)
        self.assertGreaterEqual(_required_anchor_count(counts), 2)
        candidate = "The histogram drawn on the graph represents the number of students."
        self.assertTrue(_has_histogram_evidence(candidate))

    def test_histogram_plural_is_recognized(self):
        self.assertTrue(_is_histogram_intent("Explain histograms."))
        self.assertTrue(_has_histogram_evidence("Compare two histograms."))


if __name__ == "__main__":
    unittest.main()
