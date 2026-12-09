ICSE ExamMate — Upload Pipeline & Subject Notification Fix
Date: 8 December 2026

WHAT THIS PATCH CHANGES
1. Upload Documents now asks whether the file is a question paper/worksheet, textbook/notes, or other study material, and sends document_type to the backend. This is important because the existing paper-to-learning-selection workflow accepts question_paper documents only.
2. If the user does not choose a subject, the backend now classifies the extracted document text using the existing ICSE syllabus profiles. It persists only a clear result (confidence >= 0.62 and >= 0.08 margin over the next candidate). Ambiguous files remain pending review; no forced subject assignment.
3. Subject cards show a recent-upload indicator only for the subject that owns the latest upload within the last 24 hours. It shows the latest filename instead of showing an upload count on every subject card indefinitely.
4. The upload event uses the backend-resolved subject_id, so auto-detected uploads refresh the correct subject indicator.
5. Subject inference failures do not fail an otherwise successful file upload.

FILES
- backend/app/api/documents.py
- frontend/src/components/WorkspacePages.tsx
- frontend/src/Dashboard.tsx

DATABASE
No migration is required. This patch uses the subject_id, subject_classification_status, subject_confidence and subject_evidence columns introduced by migration c81e2f4a9b10 in the previous patch. Ensure that migration is already applied before running this patch.

APPLY ON WINDOWS POWERSHELL
1. Close the backend and frontend dev servers.
2. From the project root, create a backup:
   $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
   Copy-Item .\backend\app\api\documents.py ".\backend\app\api\documents.py.$stamp.bak"
   Copy-Item .\frontend\src\components\WorkspacePages.tsx ".\frontend\src\components\WorkspacePages.tsx.$stamp.bak"
   Copy-Item .\frontend\src\Dashboard.tsx ".\frontend\src\Dashboard.tsx.$stamp.bak"
3. Extract this ZIP into the project root and choose overwrite/replace when prompted. The ZIP paths start with backend/ and frontend/.
4. Run:
   cd .\backend
   python -m py_compile .\app\api\documents.py
   pytest -q tests
   cd ..\frontend
   npx tsc -b
   npm run build

IMPORTANT LIMITATIONS
- This patch does not magically turn every extracted record into a worked example. Question-paper records remain source questions; textbook/notes are retained as study sources. Topic matches still need the existing review/approval process where confidence is uncertain.
- This patch does not claim that an uploaded question paper has a worked solution. A worked example requires an actual solution from a source or a reviewed solution.
- A full live PostgreSQL upload test still needs to be run in the user's Windows environment.
