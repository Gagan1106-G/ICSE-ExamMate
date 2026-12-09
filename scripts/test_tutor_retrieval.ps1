$ErrorActionPreference = "Stop"
$baseUrl = "http://127.0.0.1:8000"

Write-Host "ICSE ExamMate - local document retrieval test" -ForegroundColor Cyan
Write-Host "This test does not call OpenAI or YouTube and does not modify the database."

$email = Read-Host "Student email"
$securePassword = Read-Host "Student password" -AsSecureString
$passwordPtr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($securePassword)
try {
    $plainPassword = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($passwordPtr)
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($passwordPtr)
}

try {
    $loginPayload = @{ email = $email; password = $plainPassword } | ConvertTo-Json
    $login = Invoke-RestMethod -Uri "$baseUrl/api/auth/login" -Method Post `
        -ContentType "application/json" -Body $loginPayload
} finally {
    $plainPassword = $null
    $loginPayload = $null
    $securePassword.Dispose()
}

if (-not $login.access_token) {
    throw "Login did not return an access token."
}

$headers = @{ Authorization = "Bearer $($login.access_token)" }
$login.access_token = $null

$query = Read-Host "Enter a topic or distinctive phrase found in one of your uploaded documents"
$payload = @{ message = $query } | ConvertTo-Json

try {
    $result = Invoke-RestMethod -Uri "$baseUrl/api/tutor/retrieve-preview" `
        -Method Post -Headers $headers -ContentType "application/json" -Body $payload
} finally {
    $headers = $null
    $payload = $null
}

Write-Host "`nMatching pages: $($result.sources.Count)" -ForegroundColor Green
Write-Host "Grounded in uploaded documents: $($result.grounded_in_documents)"
Write-Host "Retrieval method: $($result.retrieval_method)"
foreach ($source in $result.sources) {
    Write-Host "`n[$($source.source_id)] $($source.filename) - page $($source.page_number)"
    Write-Host "Extraction: $($source.extraction_method)"
    Write-Host $source.excerpt
}
Write-Host "`n$($result.note)" -ForegroundColor DarkGray
