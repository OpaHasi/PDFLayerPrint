$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (!(Test-Path $Python)) {
    $BundledPython = "C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
    if (Test-Path $BundledPython) {
        & $BundledPython -m venv (Join-Path $ProjectRoot ".venv")
    } else {
        python -m venv (Join-Path $ProjectRoot ".venv")
    }
    & $Python -m pip install -r (Join-Path $ProjectRoot "requirements.txt")
}

& $Python (Join-Path $ProjectRoot "app.py")
