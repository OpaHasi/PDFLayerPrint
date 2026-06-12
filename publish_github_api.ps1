$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Owner = "OpaHasi"
$RepoName = "PDFLayerPrint"
$Version = "1.1.2"
$Tag = "v$Version"
$TokenFile = "D:\ClaudeHome\.github\github_token.secure"
$ReleaseExe = Join-Path $ProjectRoot "release\PDFLayerPrint.exe"
$ReleaseHash = Join-Path $ProjectRoot "release\PDFLayerPrint.exe.sha256"
$NotesFile = Join-Path $ProjectRoot "RELEASE_NOTES.md"

function Get-GitHubToken {
    if (!(Test-Path $TokenFile)) {
        throw "GitHub token setting fehlt: $TokenFile"
    }
    $secure = Get-Content $TokenFile | ConvertTo-SecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    }
}

function Invoke-GitHubJson {
    param(
        [string]$Method,
        [string]$Uri,
        [object]$Body = $null
    )
    $headers = @{
        Authorization = "Bearer $script:Token"
        Accept = "application/vnd.github+json"
        "X-GitHub-Api-Version" = "2022-11-28"
        "User-Agent" = "PDFLayerPrint-Publisher"
    }
    if ($null -eq $Body) {
        return Invoke-RestMethod -Method $Method -Uri $Uri -Headers $headers
    }
    $json = $Body | ConvertTo-Json -Depth 20
    return Invoke-RestMethod -Method $Method -Uri $Uri -Headers $headers -Body $json -ContentType "application/json"
}

function Test-GitHubResource {
    param([string]$Uri)
    try {
        Invoke-GitHubJson -Method Get -Uri $Uri | Out-Null
        return $true
    } catch {
        if ($_.Exception.Response -and ([int]$_.Exception.Response.StatusCode -eq 404 -or [int]$_.Exception.Response.StatusCode -eq 409)) {
            return $false
        }
        throw
    }
}

function Get-RelativePathCompat {
    param(
        [string]$BasePath,
        [string]$FullPath
    )
    $base = (Resolve-Path $BasePath).Path.TrimEnd("\") + "\"
    $target = (Resolve-Path $FullPath).Path
    $baseUri = New-Object System.Uri($base)
    $targetUri = New-Object System.Uri($target)
    return [Uri]::UnescapeDataString($baseUri.MakeRelativeUri($targetUri).ToString())
}

function Get-RepoFiles {
    $skipDirs = @(".venv", "build", "dist", "release", "__pycache__", ".git", "samples", "bin", "obj")
    $skipFiles = @("PDFLayerPrint.exe", "PDFLayerPrint-neu.exe", "PDFLayerPrint.spec", "pdflayer_backend.spec")
    return Get-ChildItem -Path $ProjectRoot -File -Recurse | Where-Object {
        $relative = (Get-RelativePathCompat -BasePath $ProjectRoot -FullPath $_.FullName).Replace("\", "/")
        $parts = $relative -split "/"
        -not ($parts | Where-Object { $skipDirs -contains $_ }) -and
            -not ($skipFiles -contains $_.Name) -and
            $_.Extension.ToLowerInvariant() -ne ".pdf"
    }
}

$script:Token = Get-GitHubToken
$RepoApi = "https://api.github.com/repos/$Owner/$RepoName"

if (!(Test-GitHubResource -Uri $RepoApi)) {
    Write-Host "Erstelle Repository $Owner/$RepoName..."
    Invoke-GitHubJson -Method Post -Uri "https://api.github.com/user/repos" -Body @{
        name = $RepoName
        private = $false
        auto_init = $false
        description = "Windows app to preview, toggle and print PDF layers."
    } | Out-Null
} else {
    Write-Host "Repository $Owner/$RepoName existiert bereits."
}

Write-Host "Erstelle Git-Objekte..."
$hasMain = Test-GitHubResource -Uri "$RepoApi/git/ref/heads/main"
if (!$hasMain) {
    Write-Host "Initialisiere leeres Repository..."
    $bootstrap = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("# PDFLayerPrint`n"))
    Invoke-GitHubJson -Method Put -Uri "$RepoApi/contents/README.md" -Body @{
        message = "Initialize repository"
        content = $bootstrap
        branch = "main"
    } | Out-Null
    $hasMain = $true
}

$tree = @()
foreach ($file in Get-RepoFiles) {
    $relative = (Get-RelativePathCompat -BasePath $ProjectRoot -FullPath $file.FullName).Replace("\", "/")
    $bytes = [IO.File]::ReadAllBytes($file.FullName)
    $base64 = [Convert]::ToBase64String($bytes)
    $blob = Invoke-GitHubJson -Method Post -Uri "$RepoApi/git/blobs" -Body @{
        content = $base64
        encoding = "base64"
    }
    $tree += @{
        path = $relative
        mode = "100644"
        type = "blob"
        sha = $blob.sha
    }
}

$parentSha = $null
$baseTree = $null
if ($hasMain) {
    $ref = Invoke-GitHubJson -Method Get -Uri "$RepoApi/git/ref/heads/main"
    $parentSha = $ref.object.sha
    $parentCommit = Invoke-GitHubJson -Method Get -Uri "$RepoApi/git/commits/$parentSha"
    $baseTree = $parentCommit.tree.sha
}

$treeBody = @{ tree = $tree }
$newTree = Invoke-GitHubJson -Method Post -Uri "$RepoApi/git/trees" -Body $treeBody

$commitBody = @{
    message = "Release PDFLayerPrint $Version"
    tree = $newTree.sha
}
if ($parentSha) {
    $commitBody.parents = @($parentSha)
}
$commit = Invoke-GitHubJson -Method Post -Uri "$RepoApi/git/commits" -Body $commitBody

if ($hasMain) {
    Invoke-GitHubJson -Method Patch -Uri "$RepoApi/git/refs/heads/main" -Body @{
        sha = $commit.sha
        force = $false
    } | Out-Null
} else {
    Invoke-GitHubJson -Method Post -Uri "$RepoApi/git/refs" -Body @{
        ref = "refs/heads/main"
        sha = $commit.sha
    } | Out-Null
}

Write-Host "Main branch aktualisiert: $($commit.sha)"

try {
    $oldRelease = Invoke-GitHubJson -Method Get -Uri "$RepoApi/releases/tags/$Tag"
    Invoke-GitHubJson -Method Delete -Uri "$RepoApi/releases/$($oldRelease.id)" | Out-Null
    Write-Host "Altes Release $Tag entfernt."
} catch {
    if (!($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 404)) {
        throw
    }
}

try {
    Invoke-GitHubJson -Method Delete -Uri "$RepoApi/git/refs/tags/$Tag" | Out-Null
} catch {
    if (!($_.Exception.Response -and ([int]$_.Exception.Response.StatusCode -eq 404 -or [int]$_.Exception.Response.StatusCode -eq 422))) {
        throw
    }
}

$notes = Get-Content -Path $NotesFile -Raw
$release = Invoke-GitHubJson -Method Post -Uri "$RepoApi/releases" -Body @{
    tag_name = $Tag
    target_commitish = "main"
    name = "PDFLayerPrint $Tag"
    body = $notes
    draft = $false
    prerelease = $false
}

function Upload-ReleaseAsset {
    param(
        [string]$Path,
        [string]$ContentType
    )
    $name = [IO.Path]::GetFileName($Path)
    $uploadUrl = "https://uploads.github.com/repos/$Owner/$RepoName/releases/$($release.id)/assets?name=$([uri]::EscapeDataString($name))"
    $headers = @{
        Authorization = "Bearer $script:Token"
        Accept = "application/vnd.github+json"
        "X-GitHub-Api-Version" = "2022-11-28"
        "User-Agent" = "PDFLayerPrint-Publisher"
    }
    Invoke-RestMethod -Method Post -Uri $uploadUrl -Headers $headers -InFile $Path -ContentType $ContentType | Out-Null
}

Upload-ReleaseAsset -Path $ReleaseExe -ContentType "application/vnd.microsoft.portable-executable"
Upload-ReleaseAsset -Path $ReleaseHash -ContentType "text/plain"

Write-Host "Release erstellt: $($release.html_url)"
