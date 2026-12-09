ICSE ExamMate — Milestone 2.6: Detailed-query relevance

Purpose
-------
Reduce false-positive retrievals surfaced by the Milestone 2.5 regression run.
The previous retrieval logic gave topic labels substantial scoring weight and
included syllabus context in semantic passage embeddings. This allowed a
question mapped to a topic, or a loosely similar question, to rank for a more
specific question even when its extracted question text did not contain the
requested details.

Changes
-------
- Detailed queries now require one or two discriminative anchors in the
  extracted question/page text before lexical retrieval can return that item.
- Topic mappings remain useful for short topic-browse prompts such as
  "Explain probability". For detailed questions, topic matches are metadata
  and a small tie-breaker only after question-text relevance exists.
- Semantic passage embeddings now use question/page text without syllabus
  labels, reducing topic-name contamination.
- Semantic-only results for detailed queries use a more conservative fallback
  floor (max(configured minimum, 0.80)) when no question-text anchor matches.
- Matrix alias detection recognizes both the concept and its operation
  (matrix + product) for the array-multiplication paraphrase.
- Existing per-student ownership filters and active processing/question-run
  filters are unchanged.
- No migrations, table changes, or database writes are introduced.

Files in this patch
-------------------
backend/app/services/tutor_retrieval.py
backend/tests/test_tutor_query_relevance.py

Apply
-----
Back up backend/app/services/tutor_retrieval.py, then extract this ZIP into
the existing ICSE-ExamMate project root. No other application file is replaced.

Checks
------
python -m compileall .\app
python -m unittest tests.test_tutor_query_relevance tests.test_tutor_relevance_filter tests.test_tutor_query_expansion tests.test_tutor_semantic_search -v

Limitations
-----------
The included tests use representative question text based on the observed
retrieval errors. They do not execute against the student's local PostgreSQL
records or downloaded embedding model. A local regression run is still needed.
