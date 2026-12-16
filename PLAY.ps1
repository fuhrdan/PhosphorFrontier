# Optional PowerShell launcher. No packages or administrative rights are needed.
$game = Join-Path $PSScriptRoot 'frontier.py'
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 --version *> $null
    if ($LASTEXITCODE -eq 0) {
        & py -3 $game @args
        exit $LASTEXITCODE
    }
}
if (Get-Command python -ErrorAction SilentlyContinue) {
    & python $game @args
    exit $LASTEXITCODE
}
Write-Host 'Python 3.9 or newer is required. Install Python or run PLAY.cmd.'
exit 1
