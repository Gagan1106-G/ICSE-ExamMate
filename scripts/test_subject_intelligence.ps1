$ErrorActionPreference = "Stop"
$base = "http://127.0.0.1:8000"

Write-Host "`nICSE ExamMate - Subject Intelligence Summary" -ForegroundColor Cyan
Write-Host "Question-family based report. No JSON dump and no database writes."
$null = Invoke-RestMethod "$base/api/health" -ErrorAction Stop

$email = Read-Host "Student email"
$secure = Read-Host "Student password" -AsSecureString
$ptr = [IntPtr]::Zero
$plain = $null
$loginBody = $null
try {
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    $plain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    $loginBody = @{ email = $email; password = $plain } | ConvertTo-Json
    $login = Invoke-RestMethod "$base/api/auth/login" -Method Post -ContentType "application/json" -Body $loginBody -ErrorAction Stop
}
finally {
    if ($ptr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
    $plain = $null
    $loginBody = $null
    $secure.Dispose()
}
if (!$login.access_token) { throw "Login failed; no access token received." }
$headers = @{ Authorization = "Bearer $($login.access_token)" }
$me = Invoke-RestMethod "$base/api/auth/me" -Headers $headers -ErrorAction Stop
Write-Host "`nSigned in as: $($me.email)"

$coverage = Invoke-RestMethod "$base/api/tutor/insights/subject-coverage" -Headers $headers -ErrorAction Stop
Write-Host "`nAvailable subjects with active papers:"
$coverage.subjects | Where-Object { $_.included_document_count -gt 0 } | ForEach-Object {
    Write-Host ("  {0} ({1}) - {2} papers; {3} mapped + {4} filename-inferred records" -f $_.subject_name, $_.subject_code, $_.included_document_count, $_.mapped_question_count, $_.filename_inferred_question_count)
}
$subjectCode = Read-Host "Subject code to analyse (press Enter for MAT)"
if ([string]::IsNullOrWhiteSpace($subjectCode)) { $subjectCode = "MAT" }
$selected = $coverage.subjects | Where-Object { $_.subject_code -eq $subjectCode.Trim().ToUpperInvariant() } | Select-Object -First 1
if (!$selected) { throw "Subject code '$subjectCode' was not found in the active syllabus." }
if ($selected.included_document_count -eq 0) { throw "No active extracted papers are currently included for $($selected.subject_name)." }

$subjectId = [int]$selected.subject_id
$repeated = Invoke-RestMethod "$base/api/tutor/insights/repeated-questions?subject_id=$subjectId" -Headers $headers -ErrorAction Stop
$analysis = Invoke-RestMethod "$base/api/tutor/insights/paper-analysis?subject_id=$subjectId" -Headers $headers -ErrorAction Stop

Write-Host "`n========== $($selected.subject_name.ToUpperInvariant()) SUMMARY ==========" -ForegroundColor Cyan
Write-Host ("Papers scanned: {0}" -f $repeated.documents_scanned)
Write-Host ("Raw question records: {0}" -f $repeated.total_question_records)
Write-Host ("Usable question records: {0}" -f $repeated.eligible_question_records)
Write-Host ("Short/incomplete fragments excluded: {0}" -f $repeated.excluded_fragment_records)
Write-Host ("Complete question families: {0}" -f $repeated.question_family_count)
Write-Host ("Exact cross-paper family groups: {0}" -f @($repeated.exact_repeat_groups).Count)
Write-Host ("Related cross-paper family pairs: {0}" -f $repeated.similar_question_family_pairs)
Write-Host ("Local semantic search: {0}" -f $repeated.semantic_search_status)

Write-Host "`nPAPERS INCLUDED"
foreach ($document in $analysis.documents) {
    $classification = if ($document.subject_classification_source -eq "filename_inference") { "filename-inferred; mappings needed" } else { "syllabus-mapped" }
    Write-Host ("  {0} | {1} | {2} families | {3} usable / {4} records | {5}" -f $document.filename, $document.exam_year, $document.question_family_count, $document.eligible_question_count, $document.question_count, $classification)
}

Write-Host "`nTOP MAPPED TOPICS (family counts)"
$analysis.topic_frequency | Select-Object -First 8 | ForEach-Object {
    Write-Host ("  {0}: {1} families ({2})" -f $_.topic_title, $_.question_count, $_.mapping_review_status)
}
if (@($analysis.topic_frequency).Count -eq 0) { Write-Host "  No syllabus topic mappings available yet." }

Write-Host "`nIMPORTANT-QUESTION REVIEW CANDIDATES"
$analysis.important_questions | Select-Object -First 8 | ForEach-Object {
    Write-Host ("  {0} | {1} | p.{2} | {3} marks | priority {4} | {5}" -f $_.filename, $_.family_question_number, $_.page_number, $_.marks, $_.review_priority_score, $_.topic_title)
    if ($_.family_member_count -gt 1) { Write-Host ("    Family parts: {0}" -f ($_.family_member_question_numbers -join ", ")) }
    if ($_.reasons.Count -gt 0) { Write-Host ("    Evidence: {0}" -f ($_.reasons -join " ")) }
}
if (@($analysis.important_questions).Count -eq 0) { Write-Host "  No question currently meets the review-priority rules." }

Write-Host "`nTOP RELATED QUESTION-FAMILY PAIRS"
$repeated.similar_question_pairs | Select-Object -First 5 | ForEach-Object {
    Write-Host ("  {0}% ({1})" -f ([math]::Round($_.similarity_score * 100, 1)), $_.similarity_method)
    Write-Host ("    A: {0} p.{1} Q{2}" -f $_.left.filename, $_.left.page_number, $_.left.family_question_number)
    Write-Host ("    B: {0} p.{1} Q{2}" -f $_.right.filename, $_.right.page_number, $_.right.family_question_number)
    Write-Host ("    Reason: {0}" -f $_.match_reason)
}
if (@($repeated.similar_question_pairs).Count -eq 0) {
    Write-Host "  No related family pairs cleared the content and similarity checks. This is not proof that no related questions exist."
}

Write-Host "`nNotes: exam years are inferred from filenames. Similarity scores and priority scores are review aids, not probabilities or exam predictions."
Write-Host "Summary complete. No database changes were made."
