ICSE ExamMate - Live Subject Workspace Patch

This patch is intended to be extracted into the ROOT of the existing ICSE-ExamMate project.
It contains only changed source files; it does not replace the project or include node_modules,
venv, .env files, user uploads, database files, or credentials.

Changes:
- Subject upload summary now returns the actual files for each subject, their processing state,
  page count, and active extracted-question count.
- Dashboard subject indicators refresh automatically after upload/delete/extraction events and
  periodically, without requiring a browser reload.
- The selected subject's syllabus page displays only that subject's uploaded files and status.
- Explicitly selected upload subject is authoritative in topic-material retrieval and the
  subject question bank; it is not silently overridden by filename/content inference or leaked
  into another subject.
- Successful question extraction now proposes topic mappings using exact syllabus topic titles
  and curated aliases, including parent-question context for subparts. Proposals remain
  `proposed` for review and are never silently auto-approved; uncertain questions stay unclassified.
- Topic overview and uploaded question cards can open AI Tutor with subject/topic/question
  context prefilled.
- Topic Resources includes a search field.
- Desktop navigation sidebar can collapse and reopen to provide more workspace width.
- Typography and responsive subject-upload panel refinements.
- Includes focused tests for explicit subject isolation and conservative topic proposal generation.

Database:
- No new migration is included. The previous patch migration c81f2e7a91d4 must already be
  applied because this patch uses its Document.subject_id field.

Apply:
1. Back up the current project.
2. Extract this ZIP into the ICSE-ExamMate project root, preserving the backend/ and frontend/
   folder paths and allowing listed files to be replaced.
3. Run from frontend: npm run build
4. Restart the backend and frontend.
5. Test one explicitly assigned PDF in at least Mathematics, Physics, Chemistry, Biology,
   English Language, English Literature, History & Civics, Geography, Computer Applications,
   and Kannada.

Important verification notes:
- TypeScript project build (`tsc -b`) passed during patch preparation.
- Backend Python syntax checks passed.
- 34 backend tests passed, with 15 subtests passed, using SQLite in-memory test configuration.
- Vite bundling could not be executed in the Linux patch-preparation environment because the
  uploaded dependency folder contains Windows-native optional binaries. Run npm run build on
  the user's Windows machine after extraction.
- The live PostgreSQL database and all 10 real uploaded-document workflows were not available
  here; those must be verified against the user's own database and representative PDFs.
