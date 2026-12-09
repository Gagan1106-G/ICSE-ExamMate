ICSE ExamMate — Milestone 2.7: Histogram-intent retrieval precision

What this corrects
------------------
The live retrieval test showed that the query
"How do I calculate the area or frequency distribution represented by a histogram?"
returned question 6(ii), page 11: a mean calculation using the step-deviation
method. That question contains the words "frequency distribution", but it is
not a histogram question.

The active question extraction already contains the intended histogram item:
- page 10, question 5(i): explicitly says "The histogram drawn on the graph..."

It also contains a related but different graph question:
- page 12, question 7(ii): asks the student to draw an ogive.

Changes
-------
- Detect explicit histogram/histograms intent in the user's query.
- For a detailed query explicitly about a histogram, require extracted page or
  question evidence to explicitly contain the whole word "histogram" or
  "histograms".
- Apply the same requirement to semantic candidates so a mean-from-frequency-
  table question cannot enter solely because its embedding is nearby.
- Preserve ordinary detailed-query behavior for other topics.
- Preserve topic-browse behavior (for example, "Explain histogram") and
  generic frequency-distribution queries that do not explicitly ask about a
  histogram.
- No database changes, migrations, document updates, or external API calls.

Files
-----
backend/app/services/tutor_retrieval.py
backend/tests/test_tutor_histogram_relevance.py

Apply
-----
Back up backend/app/services/tutor_retrieval.py, then extract this ZIP into
ICSE-ExamMate project root.

Checks
------
python -m compileall .\app
python -m unittest tests.test_tutor_histogram_relevance tests.test_tutor_query_relevance tests.test_tutor_relevance_filter tests.test_tutor_query_expansion tests.test_tutor_semantic_search -v

Expected live test for the supplied histogram query
--------------------------------------------------
Should retain page 10, question 5(i), whose extracted wording explicitly
identifies a histogram. It should exclude page 11, question 6(ii), which is a
mean/step-deviation question, and page 12, question 7(ii), which is an ogive
question (a related graph concept, but not a histogram).

This patch does not claim that the histogram image itself is OCR-readable. It
retrieves the extracted question text and its page citation. The visual graph
and graph-specific answers require the document's visual asset pipeline.
