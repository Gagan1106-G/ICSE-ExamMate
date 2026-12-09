param(
    [Parameter(Mandatory = $true)]
    [string]$Path,
    [int]$Part = 1,
    [int]$ChunkSize = 120
)
if ($Part -lt 1 -or $ChunkSize -lt 1) {
    throw "Part and ChunkSize must be positive numbers."
}
if (-not (Test-Path -LiteralPath $Path)) {
    throw "File not found: $Path"
}
$resolvedPath = (Resolve-Path -LiteralPath $Path).Path
$lines = [System.IO.File]::ReadAllLines($resolvedPath)
$totalLines = $lines.Length
$totalParts = [Math]::Ceiling($totalLines / $ChunkSize)
$start = ($Part - 1) * $ChunkSize
if ($start -ge $totalLines) {
    throw "Part $Part does not exist. Total parts: $totalParts"
}
$end = [Math]::Min($start + $ChunkSize, $totalLines)
Write-Output ""
Write-Output "================================================"
Write-Output "FILE: $Path"
Write-Output "PART: $Part of $totalParts"
Write-Output "LINES: $($start + 1) to $end of $totalLines"
Write-Output "================================================"
Write-Output ""
for ($i = $start; $i -lt $end; $i++) {
    Write-Output ("{0,5}: {1}" -f ($i + 1), $lines[$i])
}
