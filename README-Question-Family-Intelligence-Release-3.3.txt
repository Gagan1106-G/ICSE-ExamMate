ICSE EXAMMATE - QUESTION-FAMILY INTELLIGENCE RELEASE 3.3
=======================================================

This is an incremental update for the existing ICSE-ExamMate project.
It is not a separate application.

WHAT CHANGED
------------
1. Cross-paper comparisons now operate at question-family level. A parent
   question and its extracted subparts are combined and compared once rather
   than counted as several independent repeat discoveries.
2. Repeated examination instructions and common MCQ boilerplate are removed
   from the comparison copy only. Stored extracted-question rows are not
   modified.
3. Similar-question matches require mathematical concept anchors or sufficient
   shared substantive content as well as a similarity/lexical threshold.
   A high embedding score alone cannot create a match.
4. Exact repeats are calculated from complete normalized family text and must
   occur in at least two different uploaded documents.
5. Paper-analysis topic, marks, question-type, year and importance summaries
   count families rather than every child fragment independently.
6. API responses include family question numbers, member question numbers,
   family counts and reasons for related matches. The frontend displays these.
7. The compact subject-intelligence script now reports family-level counts and
   the reason attached to each related pair.

SAFETY / DATA BEHAVIOUR
-----------------------
- Read-only analytics. No database migrations, resets, inserts or updates.
- Only the signed-in student's own documents and active extraction runs are
  included.
- Subject inference from filenames remains explicitly labelled as inferred.
- Proposed topic mappings remain proposed; they are not promoted to approved.
- Exam years found in filenames remain inferred, not verified metadata.
- Similarity and priority scores are review aids, not probabilities or exam
  predictions.
- Original question text and extraction history are preserved.

FILES IN THIS PATCH
-------------------
backend/app/services/cross_paper_analytics.py
backend/app/schemas/tutor.py
backend/tests/test_cross_paper_analytics.py
frontend/src/components/WorkspacePages.tsx
scripts/verify_question_family_release.ps1
scripts/test_subject_intelligence.ps1

APPLY
-----
1. Stop Uvicorn and Vite with Ctrl+C.
2. Extract this ZIP into the existing project root:
   C:\Users\admin\Downloads\ICSE-ExamMate
3. Run:
   .\scripts\verify_question_family_release.ps1
4. Start the backend and frontend as usual.
5. For a concise live subject report, run:
   .\scripts\test_subject_intelligence.ps1

VERIFICATION
------------
The release verification script runs Python compilation, the backend unit
suite and the frontend production build. It uses the existing backend virtual
environment and frontend package-lock. It only runs npm ci if frontend\node_modules
is missing. No API keys are required for these checks.

The development validation target for this release is 83 backend tests.
A complete Vite build should be confirmed on the user's Windows machine with
npm run build; the development container uses a different operating system and
cannot execute the archived Windows-native Vite/Rolldown binary.

The local embedding model, if already installed and enabled, is used for
semantic question-family comparisons. If unavailable, the service falls back
to lexical comparison and clearly reports semantic-search status.
