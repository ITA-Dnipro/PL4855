# Run the backend test suite with coverage.
# Usage: .\scripts\run_coverage.ps1 [extra pytest args]
# Reports: terminal summary, coverage.xml (Codecov) and htmlcov/index.html.
$ErrorActionPreference = "Stop"

Set-Location (Join-Path $PSScriptRoot "..")
if (-not $env:DJANGO_SECRET_KEY) {
    $env:DJANGO_SECRET_KEY = "local-test-secret-key"
}

python -m pytest `
    --cov `
    --cov-report=term-missing `
    --cov-report=xml `
    --cov-report=html `
    @args
exit $LASTEXITCODE
