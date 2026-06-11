$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (!(Test-Path $Python)) {
    & "$ProjectRoot\run.ps1"
}

& $Python -m pip install -r (Join-Path $ProjectRoot "requirements.txt")
& $Python -m pip install pyinstaller

& $Python -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --onefile `
    --name PDFLayerPrint `
    --distpath (Join-Path $ProjectRoot "dist") `
    --workpath (Join-Path $ProjectRoot "build") `
    (Join-Path $ProjectRoot "app.py")

$DistExe = Join-Path $ProjectRoot "dist\PDFLayerPrint.exe"
$RootExe = Join-Path $ProjectRoot "PDFLayerPrint.exe"
$FallbackExe = Join-Path $ProjectRoot "PDFLayerPrint-neu.exe"
$ReleaseDir = Join-Path $ProjectRoot "release"
$ReleaseExe = Join-Path $ReleaseDir "PDFLayerPrint.exe"

New-Item -ItemType Directory -Path $ReleaseDir -Force | Out-Null

try {
    Copy-Item -LiteralPath $DistExe -Destination $RootExe -Force
    Copy-Item -LiteralPath $DistExe -Destination $ReleaseExe -Force
    Write-Host "EXE erstellt: $RootExe"
} catch {
    Copy-Item -LiteralPath $DistExe -Destination $FallbackExe -Force
    Copy-Item -LiteralPath $DistExe -Destination $ReleaseExe -Force
    Write-Host "EXE erstellt: $FallbackExe"
    Write-Host "Hinweis: PDFLayerPrint.exe war gesperrt. Nach dem Schliessen der App kann die neue EXE umbenannt werden."
}

Write-Host "Release-Datei: $ReleaseExe"

$HashFile = Join-Path $ReleaseDir "PDFLayerPrint.exe.sha256"
$Hash = Get-FileHash -Path $ReleaseExe -Algorithm SHA256
"$($Hash.Hash)  PDFLayerPrint.exe" | Set-Content -Path $HashFile -Encoding UTF8
Write-Host "SHA256: $HashFile"
