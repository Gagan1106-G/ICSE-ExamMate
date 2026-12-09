ICSE ExamMate — Milestone 2.3: Optional Local Semantic Retrieval
=================================================================

This is an incremental update for the EXISTING ICSE-ExamMate project. It is
not a separate application. Apply it to the same project folder used for
Milestones 1, 2, 2.1 and 2.2.

What changes
------------
- Keeps the current keyword + word-form + question + syllabus-topic retrieval.
- Adds optional hybrid semantic ranking using FastEmbed and the local
  BAAI/bge-small-en-v1.5 embedding model.
- Embeds document pages, extracted questions and linked topic/chapter/subject
  context locally on the backend machine.
- Uses the same student ownership and active-processing-run filters before
  generating semantic candidates.
- Returns semantic_score for evidence returned by the semantic ranker.
- Adds retrieval preview diagnostics showing whether semantic retrieval is
  disabled, enabled, missing its optional dependency, or unable to load a model.
- Adds a small in-process LRU cache of vectors keyed by model, prefix and text
  hash. It stores vectors only, not document text, and is cleared on restart.

Privacy, cost and setup
-----------------------
- Semantic retrieval is OFF by default.
- No OpenAI API key is needed for /api/tutor/retrieve-preview.
- FastEmbed runs the embedding model locally; document text is not sent to a
  hosted embedding API. Internet access is needed once to install the optional
  package and download the model files (about 67 MB for BAAI/bge-small-en-v1.5).
- The model download is stored in FastEmbed's local model cache.
- No database table, row, Alembic migration, uploaded file, or question record
  is created, changed, or deleted by this patch.
- The ordinary backend requirements.txt is not changed. Semantic retrieval is
  optional and has its own requirements-semantic.txt.

Files included
--------------
backend/app/database/connection.py
    Preserves the existing OpenAI and YouTube settings and adds four optional
    TUTOR_SEMANTIC_* settings. Existing values and defaults are retained.

backend/app/services/tutor_semantic_search.py
    Lazy local FastEmbed loader, cosine scoring, and small in-process LRU cache.

backend/app/services/tutor_retrieval.py
    Hybrid ranking over the same active, student-owned page/question/topic rows.

backend/app/api/tutor.py
backend/app/schemas/tutor.py
    Adds semantic score and local retrieval diagnostics to the preview response.

backend/requirements-semantic.txt
    Optional FastEmbed dependency only.

backend/tests/test_tutor_semantic_search.py
    Dependency-free unit tests using a fake embedder. They do not download a
    model, call OpenAI, call YouTube, or connect to the production database.

Apply to the existing project
-----------------------------
1. Back up these four existing files before overwriting them:
       backend/app/database/connection.py
       backend/app/services/tutor_retrieval.py
       backend/app/api/tutor.py
       backend/app/schemas/tutor.py
   The new tutor_semantic_search.py module is an additional file. If that path
   already exists in your project, back it up before extraction.
2. Extract this ZIP into:
       C:\Users\admin\Downloads\ICSE-ExamMate
   Allow the included files to overwrite their matching paths.
3. In a PowerShell terminal in backend, install the optional dependency:
       .\venv\Scripts\Activate.ps1
       python -m pip install -r .\requirements-semantic.txt
4. Add these lines to the EXISTING backend\.env file. Do not replace the file:
       TUTOR_SEMANTIC_SEARCH_ENABLED=true
       TUTOR_SEMANTIC_MODEL=BAAI/bge-small-en-v1.5
       TUTOR_SEMANTIC_MIN_SCORE=0.35
       TUTOR_SEMANTIC_CACHE_SIZE=3000
5. Restart the backend process. The embedding model downloads on the first
   semantic retrieval request; that first request may take longer than later
   requests. Subsequent requests use the in-process vector cache.

Verification (no OpenAI/YouTube key needed)
-------------------------------------------
From backend PowerShell:
       python -m compileall .\app
       python -m unittest tests.test_tutor_semantic_search

Restart API:
       python -m uvicorn app.main:app --reload --port 8000

Use the authenticated local retrieval test in a separate PowerShell window:

    $payload = @{
        message = "What is the size of the output array after multiplying two arrays of numbers?"
        document_ids = @(7)
    } | ConvertTo-Json

    $result = Invoke-RestMethod `
        "http://127.0.0.1:8000/api/tutor/retrieve-preview" `
        -Method Post `
        -Headers $headers `
        -ContentType "application/json" `
        -Body $payload

    $result | ConvertTo-Json -Depth 10

Expected diagnostic fields after model load:
    semantic_search_status : enabled
    retrieval_method       : hybrid-keyword+word-forms+semantic+questions+topics

Relevant results may include semantic_score. The exact score and whether the
paraphrased query passes the threshold must be checked against the student's
actual content; no semantic match is guaranteed by the software patch alone.

Fallback behaviour
------------------
- If the feature is disabled, existing keyword retrieval runs unchanged.
- If FastEmbed is missing or the local model fails to load, keyword retrieval
  continues and the response reports the fallback status and note.
- After installing the optional package or fixing a model-download issue,
  restart the API process so the lazy loader can retry.

No migrations or database maintenance commands are required.
