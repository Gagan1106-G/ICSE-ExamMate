$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$backend = Join-Path $projectRoot "backend"
$frontend = Join-Path $projectRoot "frontend"
$python = Join-Path $backend "venv\Scripts\python.exe"

if (!(Test-Path $python)) {
    throw "Backend virtual environment not found at $python. Recreate backend\venv and install backend\requirements.txt first."
}

Write-Host "`n[1/3] Python syntax compilation" -ForegroundColor Cyan
Push-Location $backend
try {
    & $python -m compileall .\app
    if ($LASTEXITCODE -ne 0) { throw "Python compilation failed." }

    Write-Host "`n[2/3] Backend regression suite (74 tests expected)" -ForegroundColor Cyan
    $testModules = @(
        "tests.test_tutor_prompt",
        "tests.test_tutor_chat_schema",
        "tests.test_tutor_histogram_relevance",
        "tests.test_tutor_query_relevance",
        "tests.test_tutor_relevance_filter",
        "tests.test_tutor_query_expansion",
        "tests.test_tutor_semantic_search",
        "tests.test_cross_paper_analytics",
        "tests.test_tutor_insights_routes"
    )
    & $python -m unittest @testModules -v
    if ($LASTEXITCODE -ne 0) { throw "Backend regression tests failed." }
}
finally {
    Pop-Location
}

Write-Host "`n[3/3] Frontend production build" -ForegroundColor Cyan
Push-Location $frontend
try {
    if (!(Test-Path ".\node_modules")) {
        Write-Host "Frontend dependencies are missing. Running npm ci..." -ForegroundColor Yellow
        npm ci
        if ($LASTEXITCODE -ne 0) { throw "npm ci failed. Stop Vite/Node processes and retry." }
    }
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "Frontend production build failed." }
}
finally {
    Pop-Location
}

Write-Host "`nIntegrated subject-intelligence verification completed successfully." -ForegroundColor Green
Write-Host "No application database migration or data reset was performed."
Write-Host "For a concise live data report after starting the servers, run: .\scripts\test_subject_intelligence.ps1"
