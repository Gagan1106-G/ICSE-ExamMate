ICSE ExamMate - Tutor Retrieval Milestone 2.4
============================================

Purpose
-------
Correct the observed low-precision paraphrase retrieval case:
"What is the size of the output array after multiplying two arrays of numbers?"

Changes
-------
1. Context-gated maths alias: array(s) + multiplication/order/dimension context
   adds the matrix concept. Ordinary programming array questions are not mapped
   automatically to matrices.
2. Removes generic "number", "size", and "output" terms from lexical matching
   only for that array/multiplication pattern. This prevents unrelated
   statistics questions from being boosted by the word "number".
3. Normalizes singular/plural query forms and uses complete-word matching to
   avoid accidental substring matches.
4. Adds a short maths context explanation to the local embedding query when the
   array-to-matrix alias is active.
5. Updates the retrieval-method label and includes offline unit tests.

Files to overlay
----------------
backend/app/services/tutor_retrieval.py
backend/app/api/tutor.py
backend/app/schemas/tutor.py
backend/tests/test_tutor_query_expansion.py
backend/tests/test_tutor_semantic_search.py

No database models, migrations, uploaded documents, question extractions,
question mappings, or student records are changed.

Important threshold note
------------------------
The current user configuration used TUTOR_SEMANTIC_MIN_SCORE=0.35. The supplied
paraphrase test returned several unrelated candidates with cosine similarities
between 0.6376 and 0.6748. For a precision-first retest of this query, change the
existing setting to:

TUTOR_SEMANTIC_MIN_SCORE=0.68

This is a provisional cutoff based on the observed false positives, not a
universal calibration for every subject or question style. The new maths alias
also creates a direct lexical/topic match for the intended Matrix question, so
that result does not depend solely on the embedding score.

Apply
-----
1. Back up the three existing application files.
2. Extract this ZIP into the existing ICSE-ExamMate project root.
3. Update TUTOR_SEMANTIC_MIN_SCORE in backend/.env as shown above.
4. Restart the backend.
5. Run the included tests from backend:

   python -m compileall .\\app
   python -m unittest tests.test_tutor_query_expansion tests.test_tutor_semantic_search -v

6. Retest the same /api/tutor/retrieve-preview query with document_ids=[7].

The semantic model remains local. No OpenAI or YouTube request is made by the
retrieve-preview endpoint.
