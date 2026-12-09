ICSE ExamMate — Milestone 2.8: Teaching Modes and Source-Citation Validation

This is an incremental patch for the EXISTING ICSE-ExamMate project.
It does not create a separate application.

WHAT CHANGES
- Adds four tutor teaching modes: explain, solve, hint, revise.
- Builds separate Class 10 teaching instructions for each mode.
- Supplies question number, topic title and mapping review status to the tutor prompt.
- Explicitly treats uploaded passages as untrusted evidence, not instructions.
- Validates that [S#] citations in an AI response refer to retrieved source IDs.
- Marks the response as document-grounded only when a valid retrieved-source marker is actually cited.
- Adds teaching-mode controls and citation-status messages to the existing AI Tutor workspace.
- Shows question/topic/mapping metadata alongside each retrieved passage.

FILES IN THIS PATCH
backend/app/services/tutor_prompt.py                 (new)
backend/app/services/ai_provider.py                  (updated)
backend/app/api/tutor.py                             (updated)
backend/app/schemas/tutor.py                         (updated)
backend/tests/test_tutor_prompt.py                   (new)
backend/tests/test_tutor_chat_schema.py              (new)
frontend/src/components/WorkspacePages.tsx           (updated)
frontend/src/index.css                               (updated)

APPLY
1. Stop Uvicorn and the frontend dev server with Ctrl+C.
2. Extract this ZIP into the existing project root:
   C:\Users\admin\Downloads\ICSE-ExamMate
   Allow the listed files to overwrite the existing versions.
3. Do not create a second project folder.

BACKEND CHECKS
From backend with the existing virtual environment activated:
  python -m compileall .\app
  python -m unittest tests.test_tutor_prompt tests.test_tutor_chat_schema tests.test_tutor_histogram_relevance tests.test_tutor_query_relevance tests.test_tutor_relevance_filter tests.test_tutor_query_expansion tests.test_tutor_semantic_search -v

EXPECTED: 48 tests pass.

FRONTEND CHECK
If node_modules was deleted during the earlier cleanup, restore it first:
  cd ..\frontend
  npm ci
  npm run build

Then restart the backend as usual:
  cd ..\backend
  .\venv\Scripts\Activate.ps1
  python -m uvicorn app.main:app --reload --port 8000

API / COST / DATABASE
- No OpenAI or YouTube request is made by these tests.
- No API key is required to run the unit tests.
- The AI chat still requires OPENAI_API_KEY at runtime; without it, /api/tutor/chat continues to return 503.
- No database schema or Alembic migration is changed.
- No student documents or existing extraction/mapping records are changed.

CITATION SEMANTICS
citation_status values:
- valid: every citation marker found in the answer points to a retrieved source ID, and at least one marker is present.
- missing: source passages were retrieved, but the answer cited none.
- invalid: the answer cited a source marker that was not supplied.
- not_applicable: no source passage was retrieved.

A valid marker confirms only that the reference ID exists in the retrieved list. It does not independently prove every sentence is entailed by the excerpt. The UI says this explicitly.
