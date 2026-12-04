param([string]$Python = "")
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$meta = Get-Content -Raw -Encoding UTF8 .\docs\environment.json | ConvertFrom-Json
$majorMinor = "$($meta.python[0]).$($meta.python[1])"
$exact = $meta.python -join '.'
$venv = Join-Path (Get-Location).Path 'WAAM_Validator\.venv'
if (Test-Path $venv) { throw 'Submission venv already exists. Use it or remove only this folder before rebuilding.' }
$check = 'import platform; print(platform.python_version())'
if ($Python) {
    $actual = & $Python -c $check
    if ($LASTEXITCODE -ne 0 -or $actual -ne $exact) { throw "Expected Python $exact; got $actual" }
    & $Python -m venv $venv
} else {
    $actual = & py "-$majorMinor" -c $check
    if ($LASTEXITCODE -ne 0 -or $actual -ne $exact) { throw "Expected Python $exact; got $actual. Install the exact version or pass -Python." }
    & py "-$majorMinor" -m venv $venv
}
if ($LASTEXITCODE -ne 0) { throw 'venv creation failed' }
$p = Join-Path $venv 'Scripts\python.exe'
& $p -m pip install -r .\requirements_frozen.txt
if ($LASTEXITCODE -ne 0) { throw 'Pinned dependency installation failed' }
& $p -m pip install -e .\WAAM_Validator --no-deps
if ($LASTEXITCODE -ne 0) { throw 'Validator installation failed' }
& $p -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed' }
& $p -c 'import sys; sys.path.insert(0,"tools"); from submission_common import verify; verify()'
if ($LASTEXITCODE -ne 0) { throw 'Environment verification failed' }
