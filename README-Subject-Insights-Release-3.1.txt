ICSE EXAMMATE — SUBJECT-SCOPED INSIGHTS FIX (RELEASE 3.1)
Incremental patch for the existing ICSE-ExamMate project. Apply over Integrated Learning Release 3.0.

WHY THIS UPDATE EXISTS
- Release 3.0 did not register the new tutor router in app/main.py, so the insight endpoints did not appear in OpenAPI.
- Repeated Questions did not let the student select a subject and analysed records across all subjects.
- Important Questions displayed only high-mark records, without explaining cross-paper evidence.

WHAT THIS UPDATE CHANGES
1. Registers app.api.tutor.router in backend/app/main.py.
2. Adds GET /api/tutor/insights/subject-coverage.
3. Adds subject_id filtering to:
   - GET /api/tutor/insights/repeated-questions?subject_id=<id>
   - GET /api/tutor/insights/paper-analysis?subject_id=<id>
4. Subject membership prefers the stored mapping chain:
   question_topic_mapping -> syllabus_version -> subject, with topic/chapter consistency checks.
   If a document has no accepted mappings at all, a clear subject code/name in the filename may
   include it as filename-inferred, with all its questions explicitly labelled unmapped. A mapping
   to another subject always prevents filename fallback from overriding that classification.
5. Proposed and approved mappings are retained and visibly labelled; rejected mappings are excluded.
6. Repeated Questions now has a subject dropdown (Mathematics is the initial selection when available), and reports exact repeats plus related/similar cross-paper candidates for that subject only.
7. Paper Analysis and Important Questions are subject-filtered too.
8. Important Questions are now evidence-based review priorities with reasons based on recorded marks, exact repeats, similar question candidates and topic coverage. Their score is not an exam prediction.
9. Adds route-registration, subject-isolation, coverage and important-question tests.

SUBJECT CLASSIFICATION RULE
Preferred subject attribution uses a non-rejected topic mapping whose syllabus_version belongs to the selected subject and whose chapter belongs to the same syllabus version. If the document has no accepted subject mappings at all, a clear subject name/code in the filename (for example, a separate MAT or Mathematics token) can include its extracted questions as filename-inferred and unmapped. If any question in a document has an accepted mapping to another subject, filename fallback is not used to override it. Such inferred questions can participate in repeats and related-question analysis, but they are not counted as syllabus-mapped topics and need topic mapping for full chapter/topic analysis.

FILES INCLUDED
backend/app/main.py
backend/app/api/tutor.py
backend/app/schemas/tutor.py
backend/app/services/cross_paper_analytics.py
backend/tests/test_cross_paper_analytics.py
backend/tests/test_tutor_insights_routes.py
frontend/src/components/WorkspacePages.tsx
frontend/src/index.css
scripts/verify_subject_insights_release.ps1

APPLY
1. Stop the backend and frontend servers with Ctrl+C.
2. Back up the corresponding files, especially backend/app/main.py.
3. Extract this ZIP into the existing project root, e.g. C:\Users\admin\Downloads\ICSE-ExamMate.
4. Allow the included files to overwrite the existing versions.
5. Do not extract into a second nested project folder.

VERIFY (ONE COMMAND)
Run from PowerShell at the project root:
  .\scripts\verify_subject_insights_release.ps1

The script runs Python compilation, 66 backend tests, and the frontend production build. It only runs npm ci if frontend/node_modules is absent. Stop Vite/Node first to avoid Windows file locks.

AFTER APPLYING
1. Start backend and frontend.
2. Open /openapi.json and check that these are listed:
   /api/tutor/insights/subject-coverage
   /api/tutor/insights/repeated-questions
   /api/tutor/insights/paper-analysis
3. Open Repeated Questions. Choose Mathematics or another subject. The page automatically scans all of the signed-in student's active extracted question records mapped to that subject.
4. Open Important Questions and choose the same subject to view questions prioritised with reasons.

DATABASE, SECURITY AND LIMITATIONS
- No Alembic migration, table creation, database reset, document modification or deletion is included.
- All analytics remain read-only and scoped to the authenticated student's own documents.
- Only each document's active question-extraction run is analysed.
- Subject membership prefers existing topic mappings. A no-mapping document with a clear subject label in the filename can be included as filename-inferred and unmapped; a conflicting subject mapping is never overridden.
- Proposed mappings are usable for discovery but remain labelled proposed. Rejected mappings are excluded.
- Question collection is limited to 500 records per report for predictable runtime.
- Exact repeats require matching normalized text in at least two different papers.
- Similar-question scores are text-similarity indicators, not probabilities or proof of identical meaning.
- Exam years are inferred from filenames only and are labelled as inferred.
- Important-question priority is a transparent review heuristic based on observed marks, exact repeats, similar candidates and topic coverage. It is not a prediction of future examination questions.
- The frontend production build is expected to run on the student's Windows installation; no new npm or Python dependency is added.
