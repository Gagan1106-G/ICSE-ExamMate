import unittest

from types import SimpleNamespace

from app.services.topic_content_matcher import (
    build_topic_match_phrases,
    focused_source_excerpt,
    match_topic_phrases,
    matched_topic_evidence,
    question_family_context,
)


class TopicContentMatcherTests(unittest.TestCase):
    def test_generic_class_word_does_not_match_object_oriented_programming(self):
        phrases = build_topic_match_phrases("Object Oriented Programming")
        self.assertNotIn("class", {phrase.casefold() for phrase in phrases})
        self.assertNotIn("object", {phrase.casefold() for phrase in phrases})
        maths_excerpt = (
            "Find the mean of the following frequency distribution using step-deviation method. "
            "Class Interval 0-8 8-16 16-24 and Frequency 10 20 14 16."
        )
        self.assertEqual([], match_topic_phrases(maths_excerpt, phrases))

    def test_computer_applications_oop_phrase_matches(self):
        phrases = build_topic_match_phrases("Object Oriented Programming")
        self.assertTrue(match_topic_phrases(
            "Introduction to object-oriented programming: classes, objects, abstraction and inheritance.",
            phrases,
        ))

    def test_objects_and_classes_matches_specific_icse_mcq_without_matching_math_class_word(self):
        phrases = build_topic_match_phrases("Objects and classes")
        self.assertTrue(match_topic_phrases("Name the objects of the class given above.", phrases))
        self.assertEqual([], match_topic_phrases("Class Interval 0-8 8-16 16-24 Frequency 10 20 14.", phrases))

    def test_question_family_context_includes_parent_prompt_for_topic_matching(self):
        root = SimpleNamespace(question_text="Consider the following Java statements and objects of the class given below.", parent_question_number=None)
        child = SimpleNamespace(question_text="Name the objects.", parent_question_number="1")
        context = question_family_context(7, "1(i)", "1", child.question_text, {(7, "1"): root})
        self.assertIn("Java statements", context)
        self.assertIn("Name the objects", context)

    def test_question_family_context_stops_on_parent_cycles(self):
        first = SimpleNamespace(question_text="First context", parent_question_number="2")
        second = SimpleNamespace(question_text="Second context", parent_question_number="1")
        context = question_family_context(7, "1", "2", first.question_text, {(7, "1"): first, (7, "2"): second})
        self.assertEqual(2, context.count("context"))

    def test_selected_subtopic_does_not_fall_back_to_parent_topic_aliases(self):
        phrases = build_topic_match_phrases(
            "Sahitya Sangama — Short Stories",
            "Kalavida",
        )
        normalized = {phrase.casefold() for phrase in phrases}
        self.assertIn("kalavida", normalized)
        self.assertNotIn("stainless steel patregalu", normalized)
        self.assertNotIn("kathegaara manjanna", normalized)

    def test_kannada_subtopic_matches_its_own_work_only(self):
        phrases = build_topic_match_phrases("Sahitya Sangama — Short Stories", "Kalavida")
        self.assertTrue(match_topic_phrases("The story Kalavida by T. A. Ra. Subha Rao", phrases))
        self.assertFalse(match_topic_phrases("The poem Mithile by S. R. Yekkundi", phrases))

    def test_fallback_excerpt_reserves_space_for_truncation_marker(self):
        excerpt = focused_source_excerpt("x" * 100, ["missing distinctive phrase"], max_chars=20)
        self.assertLessEqual(len(excerpt), 20)
        self.assertTrue(excerpt.endswith("…"))

    def test_excerpt_is_bounded_and_centred_near_matched_term(self):
        source = ("unrelated paragraph. " * 70) + "Object Oriented Programming and inheritance are described here. " + ("tail paragraph. " * 70)
        excerpt = focused_source_excerpt(source, ["inheritance"], max_chars=150)
        self.assertLessEqual(len(excerpt), 150)
        self.assertIn("inheritance", excerpt.casefold())


    def test_proposed_topic_mapping_requires_actual_question_text_evidence(self):
        phrases = build_topic_match_phrases("Objects and Classes")
        self.assertEqual([], matched_topic_evidence("Class interval 10–20 frequency 5", phrases, mapping_review_status="proposed"))
        self.assertTrue(matched_topic_evidence("The objects of the class are created using the new operator", phrases, mapping_review_status="proposed"))

    def test_approved_topic_mapping_is_kept_for_full_topic_but_not_selected_subtopic(self):
        phrases = build_topic_match_phrases("Measures of Central Tendency")
        self.assertEqual(["approved topic mapping"], matched_topic_evidence("Find the mean of the following data", phrases, mapping_review_status="approved"))
        self.assertEqual([], matched_topic_evidence("Find the mean of the following data", build_topic_match_phrases("Arithmetic Mean" , "Weighted Mean"), mapping_review_status="approved", selected_subtopic=True))

if __name__ == "__main__":
    unittest.main()
