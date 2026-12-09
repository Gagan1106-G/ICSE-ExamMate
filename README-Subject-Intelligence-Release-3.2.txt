ICSE EXAMMATE — SUBJECT INTELLIGENCE QUALITY FIX (RELEASE 3.2)
Incremental patch for the existing ICSE-ExamMate project. Apply over Integrated Learning Release 3.1.

WHY THIS UPDATE EXISTS
The live Mathematics report confirmed that two active papers were included:
- one Mathematics paper linked through syllabus mappings;
- one 2023 Mathematics paper inferred from its filename, with its questions still unmapped.

The report returned 202 question records but no exact or similar pairs at the current comparison criteria. The attached Paper Analysis output also showed that filename-inferred records were being added to Important Questions simply because the filename fallback had been used. That caused short OCR fragments and unmapped records to appear as “important” despite having no actual priority evidence.

WHAT THIS UPDATE CHANGES
1. Filename inference remains a subject-inclusion fallback only. It is no longer treated as evidence that a question is important.
2. Important Questions now require substantive question text plus at least one actual priority signal: 4+ observed marks, an exact cross-paper repeat, a similar-question candidate, or a mapped topic present in multiple uploaded papers.
3. Short/incomplete OCR fragments are counted separately but excluded from repeat matching, high-mark highlights and Important Questions.
4. Child question text is compared together with its stored parent prompt where available, so fragments such as “find the value” can be interpreted in question context.
5. Similar cross-paper comparison uses the existing optional local FastEmbed model when enabled. It does not send document text to a hosted embedding service. If the model is unavailable or disabled, the existing lexical comparison remains as a fallback.
6. Similar pairs are deduplicated at parent-question level to avoid repeating many subparts of the same parent comparison.
7. Responses now report total records, eligible question texts and excluded fragments separately, and identify whether a similar pair came from local semantic or lexical comparison.
8. The Repeated Questions and Paper Analysis screens use clearer labels and show extraction-quality counts per paper.
9. A compact live-analysis script is included so the student can share a short summary instead of dumping hundreds of lines of JSON.

IMPORTANT INTERPRETATION FOR THE CURRENT MATHEMATICS DATA
- The 2023 paper remains filename-inferred and unmapped. This update does not invent or auto-approve syllabus mappings.
- Topic-frequency analysis still depends on real question-to-topic mappings. The unmapped 2023 paper can contribute eligible question text to cross-paper analysis but will not be counted as mapped topic frequency.
- “No exact/similar groups found” means nothing passed the current comparison rules; it is not proof that the papers contain no related material.
- A local semantic score is a similarity indicator for human review, not a probability or proof of an identical question.
- Important-question priorities are evidence-based review aids, not predictions of future examination questions.

FILES INCLUDED
backend/app/services/cross_paper_analytics.py
backend/app/services/tutor_semantic_search.py
backend/app/schemas/tutor.py
backend/tests/test_cross_paper_analytics.py
frontend/src/components/WorkspacePages.tsx
scripts/verify_subject_intelligence_release.ps1
scripts/test_subject_intelligence.ps1
README-Subject-Intelligence-Release-3.2.txt

APPLY
1. Stop Uvicorn and Vite with Ctrl+C.
2. Back up the included files if desired.
3. Extract this ZIP into the existing project root, for example:
   C:\Users\admin\Downloads\ICSE-ExamMate
4. Allow the included files to overwrite the same paths.
5. Do not extract into a second nested application folder.

VERIFY — ONE COMMAND
From PowerShell at the project root:
  .\scripts\verify_subject_intelligence_release.ps1

The script runs Python compilation, the backend regression suite (74 tests expected in the full project environment), and the Windows frontend production build. It runs npm ci only if frontend\node_modules is missing.

CONCISE LIVE REPORT — ONE COMMAND
After starting the backend, run from the project root:
  .\scripts\test_subject_intelligence.ps1

It securely prompts for the student's email and password, lets the student select a subject code (MAT by default), and prints a compact summary of papers, usable question texts, fragments excluded, repeat groups, related pairs, top mapped topics and top review candidates. It does not print the access token or full response JSON.

SAFETY AND DATABASE
- No Alembic migration, table creation, database reset or data deletion is included.
- Analytics remain read-only and limited to the signed-in student's own documents and active extraction runs.
- The existing FastEmbed model is reused locally if enabled. No additional third-party package is added.
- No OpenAI or YouTube API calls are made by the analytics endpoints or the compact report script.
