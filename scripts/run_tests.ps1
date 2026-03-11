param(
    [switch]$Reinstall
)

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

$pythonCandidates = @(
    "C:\Users\tranhieunknd\AppData\Local\Programs\Python\Python310\python.exe",
    (Get-Command py -ErrorAction SilentlyContinue | ForEach-Object { $_.Source })
) | Where-Object { $_ -and (Test-Path $_) }

if (-not $pythonCandidates) {
    throw "Khong tim thay Python interpreter. Hay cai Python 3.10+ truoc."
}

$systemPython = $pythonCandidates[0]
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

if ($Reinstall -or -not (Test-Path $venvPython)) {
    & $systemPython -m venv .venv
}

& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r requirements.txt
& $venvPython -m unittest discover -s tests -v