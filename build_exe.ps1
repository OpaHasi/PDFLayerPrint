$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Dotnet = "D:\ClaudeHome\tools\dotnet\dotnet.exe"
$AvaloniaProject = Join-Path $ProjectRoot "Avalonia\PDFLayerPrint.Avalonia.csproj"
$PublishDir = Join-Path $ProjectRoot "dist\avalonia"

if (!(Test-Path $Dotnet)) {
    $Dotnet = "dotnet"
}

& $Dotnet publish $AvaloniaProject `
    -c Release `
    -r win-x64 `
    --self-contained true `
    /p:PublishSingleFile=true `
    /p:IncludeNativeLibrariesForSelfExtract=true `
    /p:EnableCompressionInSingleFile=true `
    -o $PublishDir

$DistExe = Join-Path $PublishDir "PDFLayerPrint.exe"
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
