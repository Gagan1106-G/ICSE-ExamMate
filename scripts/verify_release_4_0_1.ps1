$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$backend = Join-Path $projectRoot "backend"
$frontend = Join-Path $projectRoot "frontend"
$python = Join-Path $backend "venv\Scripts\python.exe"

Write-Host "`nICSE ExamMate 4.0.1 - Integration Repair Verification" -ForegroundColor Cyan
Write-Host "Checks Python source, backend regression tests and frontend production build."
Write-Host "Does not run migrations, reset/seed the database, reprocess papers, or contact AI/YouTube providers."

if (!(Test-Path $python)) { throw "Existing backend venv not found at backend\venv. No dependencies will be installed automatically." }
if (!(Test-Path (Join-Path $backend ".env"))) { throw "backend\.env is missing. Restore your local configuration file; never paste its contents into chat." }
if (!(Test-Path (Join-Path $frontend "node_modules"))) { throw "frontend\node_modules is missing. Restore dependencies locally before building." }

Push-Location $backend
try {
    Write-Host "`n[1/3] Python compilation" -ForegroundColor Cyan
    & $python -m compileall -q app tests
    if ($LASTEXITCODE -ne 0) { throw "Python source compilation failed." }

    Write-Host "`n[2/3] Backend regression suite" -ForegroundColor Cyan
    $modules = @(Get-ChildItem (Join-Path $backend "tests") -Filter "test_*.py" -File | Sort-Object Name | ForEach-Object { "tests." + $_.BaseName })
    if ($modules.Count -eq 0) { throw "No backend test modules were found." }
    & $python -m unittest @modules -v
    if ($LASTEXITCODE -ne 0) { throw "Backend regression tests failed." }
}
finally { Pop-Location }

Push-Location $frontend
try {
    Write-Host "`n[3/3] Frontend production build" -ForegroundColor Cyan
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "Frontend production build failed." }
}
finally { Pop-Location }

Write-Host "`nICSE ExamMate 4.0.1 verification passed." -ForegroundColor Green
Write-Host "No database migration or data reset was performed."
