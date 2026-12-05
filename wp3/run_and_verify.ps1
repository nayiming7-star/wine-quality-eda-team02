[CmdletBinding()]
param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$env:PYTHONDONTWRITEBYTECODE = "1"
Set-Location -LiteralPath $PSScriptRoot

Write-Host "Running unit and submitted-result tests..."
& $Python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) {
    throw "Unit tests failed with exit code $LASTEXITCODE."
}

Write-Host "Verifying submitted data, tables, figures, values and checksums..."
& $Python verify_submitted_results.py
if ($LASTEXITCODE -ne 0) {
    throw "Result verification failed with exit code $LASTEXITCODE."
}

Write-Host "PASS: tests and submitted-result verification completed successfully."
