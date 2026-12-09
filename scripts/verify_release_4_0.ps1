$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$backend = Join-Path $projectRoot "backend"
$frontend = Join-Path $projectRoot "frontend"
$python = Join-Path $backend "venv\Scripts\python.exe"

Write-Host "`nICSE ExamMate 4.0 - Local Verification" -ForegroundColor Cyan
Write-Host "This checks source, regression tests and frontend build only."
Write-Host "It does not migrate, reset, seed, or write to your application database."

if (!(Test-Path $python)) {
    throw "Existing backend virtual environment not found at backend\venv. This verification script will not recreate it or change installed packages."
}
if (!(Test-Path (Join-Path $backend ".env"))) {
    throw "backend\.env is missing. Restore your own configuration file locally before running verification. Never paste its contents into chat."
}
if (!(Test-Path (Join-Path $frontend "node_modules"))) {
    throw "frontend\node_modules is missing. Install frontend dependencies with npm ci from the frontend folder, then rerun this verification."
}

Push-Location $backend
try {
    Write-Host "`n[1/3] Python syntax compilation" -ForegroundColor Cyan
    & $python -m compileall -q app tests
    if ($LASTEXITCODE -ne 0) { throw "Python syntax compilation failed." }

    Write-Host "`n[2/3] Backend regression tests" -ForegroundColor Cyan
    $testModules = @(
        Get-ChildItem (Join-Path $backend "tests") -Filter "test_*.py" -File |
            Sort-Object Name |
            ForEach-Object { "tests." + $_.BaseName }
    )
    if ($testModules.Count -eq 0) { throw "No backend test modules were found." }
    & $python -m unittest @testModules -v
    if ($LASTEXITCODE -ne 0) { throw "Backend regression tests failed." }
}
finally {
    Pop-Location
}

Push-Location $frontend
try {
    Write-Host "`n[3/3] Frontend production build" -ForegroundColor Cyan
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "Frontend production build failed." }
}
finally {
    Pop-Location
}

Write-Host "`nICSE ExamMate 4.0 verification passed." -ForegroundColor Green
Write-Host "No database migration or data reset was performed."
