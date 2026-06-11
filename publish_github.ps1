$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Repo = "OpaHasi/PDFLayerPrint"
$Version = "1.0.0"
$Tag = "v$Version"
$ReleaseExe = Join-Path $ProjectRoot "release\PDFLayerPrint.exe"
$ReleaseHash = Join-Path $ProjectRoot "release\PDFLayerPrint.exe.sha256"
$Notes = Join-Path $ProjectRoot "RELEASE_NOTES.md"

if (!(Get-Command gh -ErrorAction SilentlyContinue)) {
    throw "GitHub CLI fehlt. Installiere sie mit: winget install --id GitHub.cli -e"
}

if (!(Get-Command git -ErrorAction SilentlyContinue)) {
    throw "Git fehlt. Installiere Git for Windows oder nutze GitHub Desktop."
}

if (!(Test-Path $ReleaseExe)) {
    & (Join-Path $ProjectRoot "build_exe.ps1")
}

gh auth status | Out-Null

if (!(Test-Path (Join-Path $ProjectRoot ".git"))) {
    git -C $ProjectRoot init
    git -C $ProjectRoot branch -M main
}

git -C $ProjectRoot add app.py winprint.py updater.py README.md RELEASE_NOTES.md requirements.txt run.ps1 build_exe.ps1 publish_github.ps1 .gitignore samples
git -C $ProjectRoot commit -m "Release PDFLayerPrint $Version" 2>$null

$repoExists = $true
try {
    gh repo view $Repo | Out-Null
} catch {
    $repoExists = $false
}

if (!$repoExists) {
    gh repo create $Repo --public --source $ProjectRoot --remote origin --push
} else {
    git -C $ProjectRoot remote remove origin 2>$null
    git -C $ProjectRoot remote add origin "https://github.com/$Repo.git"
    git -C $ProjectRoot push -u origin main
}

git -C $ProjectRoot tag -f $Tag
git -C $ProjectRoot push origin $Tag --force

gh release delete $Tag --yes 2>$null
gh release create $Tag $ReleaseExe $ReleaseHash --repo $Repo --title "PDFLayerPrint $Tag" --notes-file $Notes

Write-Host "Release erstellt: https://github.com/$Repo/releases/tag/$Tag"
