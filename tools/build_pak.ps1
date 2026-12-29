[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Manifest,

    [Parameter(Mandatory = $true)]
    [string]$WemDir,

    [Parameter(Mandatory = $true)]
    [string]$UnrealPak,

    [Parameter(Mandatory = $true)]
    [string]$Output
)

$ErrorActionPreference = "Stop"

$manifestPath = (Resolve-Path -LiteralPath $Manifest -ErrorAction Stop).Path
$source = Resolve-Path -LiteralPath $WemDir -ErrorAction Stop
$pakTool = Resolve-Path -LiteralPath $UnrealPak -ErrorAction Stop
$outputFull = [IO.Path]::GetFullPath($Output)
$outputFolder = Split-Path -Parent $outputFull
if ($outputFolder) {
    New-Item -ItemType Directory -Force -Path $outputFolder | Out-Null
}

$rows = @(Import-Csv -LiteralPath $manifestPath)
if ($rows.Count -eq 0) {
    throw "Manifest contains no dialogue rows."
}
if ($rows[0].PSObject.Properties.Name -notcontains "wem_id" -or
    $rows[0].PSObject.Properties.Name -notcontains "enabled") {
    throw "Manifest must contain wem_id and enabled columns."
}

$expectedIds = @()
$seen = @{}
foreach ($row in $rows) {
    $enabledValue = ([string]$row.enabled).Trim().ToLowerInvariant()
    if ($enabledValue -in @("", "0", "false", "no", "n", "off")) {
        continue
    }
    if ($enabledValue -notin @("1", "true", "yes", "y", "on")) {
        throw "Invalid enabled value '$($row.enabled)' for media ID '$($row.wem_id)'."
    }

    $id = ([string]$row.wem_id).Trim()
    if ($id -notmatch '^[0-9]+$') {
        throw "Invalid decimal Wwise media ID: '$id'."
    }
    if ($seen.ContainsKey($id)) {
        throw "Duplicate Wwise media ID in manifest: $id"
    }
    $seen[$id] = $true
    $expectedIds += $id
}
if ($expectedIds.Count -eq 0) {
    throw "Manifest has no enabled dialogue rows."
}

$pakFiles = @()
foreach ($id in $expectedIds) {
    $filePath = Join-Path $source.Path ($id + ".wem")
    if (-not (Test-Path -LiteralPath $filePath -PathType Leaf)) {
        throw "Missing Wwise output for media ID $id. Expected: $filePath"
    }
    $pakFiles += Get-Item -LiteralPath $filePath
}

$expectedSet = @{}
foreach ($id in $expectedIds) { $expectedSet[$id] = $true }
$extraFiles = @(Get-ChildItem -LiteralPath $source.Path -Filter "*.wem" -File |
    Where-Object { -not $expectedSet.ContainsKey($_.BaseName) })
if ($extraFiles.Count -gt 0) {
    Write-Warning "Ignoring $($extraFiles.Count) WEM file(s) not enabled in the manifest."
}

$tempList = Join-Path ([IO.Path]::GetTempPath()) ("hl-polish-pak-" + [guid]::NewGuid().ToString("N") + ".txt")
try {
    $lines = foreach ($file in $pakFiles) {
        $absolutePath = $file.FullName.Replace('"', '""')
        $mountPath = "../../../Phoenix/Content/WwiseAudio/windows/en-us/" + $file.Name
        '"' + $absolutePath + '" "' + $mountPath + '"'
    }
    Set-Content -LiteralPath $tempList -Value $lines -Encoding ASCII

    Write-Host "Packaging $($pakFiles.Count) manifest-matched WEM files..."
    & $pakTool.Path $outputFull "-Create=$tempList" -compress
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $outputFull)) {
        throw "UnrealPak failed with exit code $LASTEXITCODE"
    }

    $sizeMb = [Math]::Round((Get-Item -LiteralPath $outputFull).Length / 1MB, 2)
    Write-Host "Created: $outputFull ($sizeMb MB)"
    Write-Host "Install the PAK in Hogwarts Legacy\Phoenix\Content\Paks\~mods"
}
finally {
    Remove-Item -LiteralPath $tempList -Force -ErrorAction SilentlyContinue
}
