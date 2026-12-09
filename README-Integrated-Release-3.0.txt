ICSE EXAMMATE — INTEGRATED LEARNING RELEASE 3.0
Incremental patch for the EXISTING ICSE-ExamMate project.

PURPOSE
This release bundles several connected workspace features so they can be applied
and checked together instead of installing a separate ZIP for each small feature.
It builds on the previously applied Milestones 2.7 and 2.8. It is not a separate app.

INCLUDED
1. AI Tutor source context
   - Select one or more of the student's own uploaded documents or search all.
   - Select a subject context.
   - Pass source IDs and subject into the existing Explain/Solve/Hint/Revise chat API.
   - Keep follow-up conversation history and citation-status display.

2. Document Library
   - List the signed-in student's uploaded documents.
   - Show processing state, file size, page count and question-extraction status.
   - Open active extracted page text for review.

3. Cross-paper repeated-question analysis
   - Use only documents owned by the signed-in student.
   - Use only each document's active question-extraction run.
   - Report exact normalized matches that occur in different documents.
   - Report high text-similarity question pairs as candidates for human review.
   - Show question number, page, marks, topic and mapping review status.
   - Exam years are inferred from filenames only and labelled as such.

4. Paper Analysis and Important Questions
   - Summarize extracted question records, mapped topic frequency, marks and question types.
   - Show stored higher-mark questions (4+ marks) with their document/page references.
   - Topic mapping status is displayed; proposed mappings are not treated as approved.

5. Test Yourself
   - Select the existing 2027 subject/chapter/topic hierarchy.
   - Load existing approved practice questions from the current topic-learning API.
   - Submit answers through the existing automatic-check endpoint.
   - Questions that are not configured for automatic marking remain clearly identified.

6. My Performance
   - Display saved topic-progress records from the existing progress API.

7. One verification script
   - scripts/verify_integrated_release.ps1 runs Python compilation, 56 backend tests,
     and the frontend production build (running npm ci only when node_modules is absent).

FILES INCLUDED IN THIS PATCH
backend/app/api/tutor.py
backend/app/schemas/tutor.py
backend/app/services/cross_paper_analytics.py (new)
backend/tests/test_cross_paper_analytics.py (new)
frontend/src/components/WorkspacePages.tsx
frontend/src/Dashboard.tsx
frontend/src/index.css
scripts/verify_integrated_release.ps1 (new)

APPLY
1. Stop the backend Uvicorn server and frontend Vite server with Ctrl+C.
2. Back up these existing files, especially tutor.py, tutor.py schema, WorkspacePages.tsx,
   Dashboard.tsx and index.css.
3. Extract this ZIP into the existing project root, e.g.:
   C:\Users\admin\Downloads\ICSE-ExamMate
4. Allow the listed files to overwrite their existing versions.
5. Do not extract into a new nested ICSE-ExamMate folder.

VALIDATE (ONE COMMAND)
From PowerShell at the existing project root:
  .\scripts\verify_integrated_release.ps1

The script expects the existing backend\venv and frontend\node_modules. If frontend
node_modules is absent, it attempts npm ci. It does not edit .env or start servers.

API ROUTES ADDED
GET /api/tutor/insights/repeated-questions
GET /api/tutor/insights/paper-analysis
Both require the existing student bearer token.

DATABASE AND PRIVACY
- No Alembic migration is included.
- No table, column, database record or uploaded file is created, updated or deleted by
  the new analytics endpoints; they are read-only.
- Queries are scoped to the authenticated student's own documents.
- Question analysis reads only active question-extraction runs.
- Exact repeats require matches across at least two different documents.
- Similar-question scores are text-similarity indicators, not probabilities or proof.
- Filename-derived years are unverified hints, not official exam metadata.
- The test suite uses an isolated in-memory SQLite database for the new ownership/run tests.

EXTERNAL SERVICES
- No new Python or npm dependency is required by this release.
- OpenAI and YouTube keys remain optional and are not configured by this patch.
- Actual AI-generated tutor answers still require OPENAI_API_KEY and incur provider usage.
- YouTube lookup still requires YOUTUBE_API_KEY.
- No live OpenAI or YouTube request is made by the verification script.

LIMITATIONS
- Similar question candidates require human review; fuzzy text matching can produce false
  positives and false negatives.
- The 2027 year in the app UI does not verify the year of an uploaded paper. Analytics
  infer a year from a filename only when a four-digit 20xx year is present.
- Question counts include extracted parent/child records and should not be summed as
  official paper totals.
- The practice workspace can auto-check only questions supported by the existing exact
  grading endpoint. Other question types require a reviewed/manual marking workflow.
- This release does not yet persist tutor conversations server-side, implement graph-image
  interpretation, or replace the existing AI provider configuration flow.
- Dashboard topic and mark statistics describe uploaded/extracted data; they do not predict
  what will appear in a future examination.
