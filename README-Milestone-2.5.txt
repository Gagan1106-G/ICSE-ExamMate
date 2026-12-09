ICSE ExamMate - Milestone 2.5: Matrix-intent retrieval precision

Purpose
-------
The Milestone 2.4 output ranked the expected Matrix question first but also
returned unrelated Coordinate Geometry, Probability, Statistics, and Algebra
items with similar embedding scores. This patch applies a narrow concept-anchor
filter only when the query has matrix intent (the word matrix/matrices or the
existing context-gated array + multiplication alias).

When matrix intent is detected, both lexical and semantic evidence candidates
must contain the whole-word term matrix/matrices in the extracted evidence or
in the mapped syllabus topic context. The source's mapping review status is
preserved; proposed mappings are not promoted to approved.

Files
-----
backend/app/services/tutor_retrieval.py
backend/tests/test_tutor_relevance_filter.py

No database schema, data, migrations, API request/response schema, or settings
are changed. Keyword and semantic retrieval for non-matrix queries remain
unchanged.

Apply
-----
Extract this ZIP into the existing ICSE-ExamMate project root, preserving the
folder structure. Back up backend/app/services/tutor_retrieval.py first.

Test from backend with the project's virtual environment activated:

  python -m compileall .\app
  python -m unittest tests.test_tutor_relevance_filter tests.test_tutor_query_expansion tests.test_tutor_semantic_search -v

Then restart Uvicorn and rerun the same authenticated POST /api/tutor/retrieve-preview
query. The expected Matrix item is page 7, question 1(xiv), topic Matrices.
Unrelated topics should no longer appear for this matrix-intent query. This is a
precision guard for the tested matrix intent, not a claim that every subject's
semantic ranking is fully calibrated.
