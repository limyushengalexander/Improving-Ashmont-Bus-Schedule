<#
.SYNOPSIS
Rebuild the Phase 5 training-only evidence in a new sibling working folder.
.DESCRIPTION
Requires Python 3.11+ with NumPy and pandas, and Julia with CSV, DataFrames,
JuMP and HiGHS. Omit -JuliaProject to use the current default Julia environment.
The original Scope A inputs/results, current Phase 5 evidence and held-out
scenario files are never written. Each command's output is retained under logs.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$RunName,
    [string]$PythonExe = 'python',
    [string]$JuliaExe = 'julia',
    [string]$JuliaProject
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($RunName) -or $RunName -in '.', '..' -or
    $RunName -match '[<>:"/\\|?*]' -or $RunName -match '[. ]$') {
    throw 'RunName must be a single new directory name in the project root.'
}
$projectRoot = (Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$target = [IO.Path]::GetFullPath((Join-Path $projectRoot $RunName))
if ([IO.Path]::GetDirectoryName($target) -ne $projectRoot -or (Test-Path -LiteralPath $target)) {
    throw "Choose a new sibling directory. The requested target is $target"
}
$python = (Get-Command -Name $PythonExe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
$julia = (Get-Command -Name $JuliaExe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
$juliaOptions = @('--startup-file=no', '--history-file=no')
if ($JuliaProject) {
    $envDir = Get-Item -LiteralPath $JuliaProject
    if (-not $envDir.PSIsContainer -or -not (Test-Path -LiteralPath (Join-Path $envDir.FullName 'Project.toml') -PathType Leaf)) {
        throw "JuliaProject must be an existing project directory with Project.toml: $JuliaProject"
    }
    $juliaOptions += "--project=$($envDir.FullName)"
}

$model = Join-Path $projectRoot 'MBTA_All_In_One_Validated_ScopeA_2026-11-22/model'
$scripts = 'experiment_protocol.md', 'Project.toml', 'solve_phase5.jl', 'enumerate_phase5.py',
           'replay_phase5.py', 'verify_and_freeze.py', 'rerun_legacy_nominal.py', 'reproduce.ps1'
foreach ($f in $scripts) {
    if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot $f) -PathType Leaf)) {
        throw "Missing Phase 5 source: $f"
    }
}
New-Item -ItemType Directory -Path $target | Out-Null
$logs = New-Item -ItemType Directory -Path (Join-Path $target 'logs')
$results = New-Item -ItemType Directory -Path (Join-Path $target 'results')
$copy = New-Item -ItemType Directory -Path (Join-Path $target 'scope_a_copy')
$src = New-Item -ItemType Directory -Path (Join-Path $copy.FullName 'src')
foreach ($f in $scripts) { Copy-Item -LiteralPath (Join-Path $PSScriptRoot $f) -Destination $target }

$originalScript = Join-Path $model 'src/run_scope_a_reviewed.jl'
$originalFiles = @(
    Get-ChildItem -File -Recurse -LiteralPath (Join-Path $model 'inputs')
    Get-ChildItem -File -Recurse -LiteralPath (Join-Path $model 'results')
    Get-Item -LiteralPath $originalScript
)
$originalFiles | Sort-Object FullName | ForEach-Object {
    [PSCustomObject]@{
        relative = $_.FullName.Substring($model.Length + 1)
        sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName).Hash
    }
} | Export-Csv -NoTypeInformation -Encoding UTF8 -LiteralPath (Join-Path $logs.FullName 'scope_a_before.csv')
Copy-Item -LiteralPath $originalScript -Destination $src.FullName
Copy-Item -LiteralPath (Join-Path $model 'inputs') -Recurse -Destination $copy.FullName

function Invoke-Logged {
    param([string]$Executable, [string[]]$Arguments, [string]$LogName)
    $logPath = Join-Path $logs.FullName $LogName
    Write-Host "Running $LogName"
    # Windows PowerShell represents native stderr lines as nonterminating errors.
    # Capture both streams and use the process exit code to determine success.
    $ErrorActionPreference = 'Continue'
    & $Executable @Arguments 2>&1 | ForEach-Object { "$_" } | Out-File -FilePath $logPath -Encoding utf8
    $status = $LASTEXITCODE
    if ($status -ne 0) { throw "$Executable exited with status $status. See $logPath" }
}

Push-Location -LiteralPath $target
try {
    Invoke-Logged $julia ($juliaOptions + @('scope_a_copy/src/run_scope_a_reviewed.jl')) 'scope_a_jump_run.log'
    Invoke-Logged $python @('-B', 'rerun_legacy_nominal.py', '--output-dir', (Join-Path $results.FullName 'enumeration_nominal')) 'legacy_nominal_run.log'
    # The Julia 'all' command checks the nominal objective, shifts and baseline before its robust solves.
    Invoke-Logged $julia ($juliaOptions + @('solve_phase5.jl', 'all')) 'robust_jump_run.log'
    Invoke-Logged $julia ($juliaOptions + @('solve_phase5.jl', 'all-boxes', 'full-box')) 'explicit_box_jump_run.log'
    Invoke-Logged $python @('-B', 'enumerate_phase5.py') 'enumeration_run.log'
    Invoke-Logged $python @('-B', 'replay_phase5.py') 'independent_replay_run.log'
    Invoke-Logged $python @('-B', 'verify_and_freeze.py', '--freeze') 'verify_and_freeze_run.log'
    Write-Host "Verified timetables and freeze manifest: $(Join-Path $results.FullName 'freeze')"
} finally {
    Pop-Location
}
