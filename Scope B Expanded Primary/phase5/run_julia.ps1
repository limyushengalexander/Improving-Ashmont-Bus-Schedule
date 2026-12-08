<#
Run all six expanded primary cases using the installed Julia packages. For a
repeat run, pass -OutputDirectory pointing to a new workspace directory.
#>
[CmdletBinding()]
param(
    [string]$JuliaExe = 'julia',
    [string]$JuliaProject = $PSScriptRoot,
    [string]$OutputDirectory = $PSScriptRoot
)
$ErrorActionPreference = 'Stop'
$inputDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'inputs'
$manifest = Get-Content -LiteralPath (Join-Path $inputDir 'freeze_manifest.json') -Raw | ConvertFrom-Json
foreach ($name in 'historical_training_scenarios.csv','approach_a_candidate_boxes.csv') {
    $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $inputDir $name)).Hash
    if ($actual -ne $manifest.csv_sha256.$name) { throw "Frozen input mismatch for $name" }
}
$runDir = [IO.Path]::GetFullPath($OutputDirectory)
$logDir = Join-Path $runDir 'logs'
$resultDir = Join-Path $runDir 'results'
foreach ($dir in $logDir,$resultDir) {
    [void][IO.Directory]::CreateDirectory($dir)
    if (Get-ChildItem -LiteralPath $dir -Filter 'jump_*' -File | Select-Object -First 1) {
        throw "Existing Julia outputs in $dir. Use a new -OutputDirectory."
    }
}
$logFile = Join-Path $logDir 'primary_execution.log'
if (Test-Path -LiteralPath $logFile) { throw "Existing execution log at $logFile" }
$originalOutput = $env:MBTA_EXPANDED_SOLVER_OUTPUT
$originalOffline = $env:JULIA_PKG_OFFLINE
try {
    $env:MBTA_EXPANDED_SOLVER_OUTPUT = $runDir
    $env:JULIA_PKG_OFFLINE = 'true'
    $program = Join-Path $PSScriptRoot 'solve_phase5.jl'
    # Windows PowerShell wraps native stderr messages as error records.
    # Record the stream and let Julia's exit code determine success.
    $ErrorActionPreference = 'Continue'
    & $JuliaExe --startup-file=no --history-file=no --compiled-modules=existing "--project=$JuliaProject" $program all 2>&1 | ForEach-Object { "$_" } | Out-File -Encoding utf8 -LiteralPath $logFile
    $ErrorActionPreference = 'Stop'
    if ($LASTEXITCODE -ne 0) { throw "Julia exited with code $LASTEXITCODE. See $logFile" }
} finally {
    $env:MBTA_EXPANDED_SOLVER_OUTPUT = $originalOutput
    $env:JULIA_PKG_OFFLINE = $originalOffline
}
