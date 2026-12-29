[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$WemDir,

    [Parameter(Mandatory = $true)]
    [string]$UnrealPak,

    [Parameter(Mandatory = $true)]
    [string]$Output
)

$ErrorActionPreference = "Stop"

$source = Resolve-Path -LiteralPath $WemDir -ErrorAction Stop
$pakTool = Resolve-Path -LiteralPath $UnrealPak -ErrorAction Stop
$outputFull = [IO.Path]::GetFullPath($Output)
$outputFolder = Split-Path -Parent $outputFull
if ($outputFolder) {
    New-Item -ItemType Directory -Force -Path $outputFolder | Out-Null
}

$files = Get-ChildItem -LiteralPath $source.Path -Filter "*.wem" -File
if ($files.Count -eq 0) {
    throw "No .wem files found in $($source.Path). Convert the reviewed WAVs with Wwise first."
}

$invalid = @($files | Where-Object { $_.BaseName -notmatch '^[0-9]+$' })
if ($invalid.Count -gt 0) {
    throw ("WEM filenames must be decimal media IDs, e.g. 123456789.wem. Invalid: " +
        (($invalid | ForEach-Object { $_.Name }) -join ", "))
}

$tempList = Join-Path ([IO.Path]::GetTempPath()) ("hl-polish-pak-" + [guid]::NewGuid().ToString("N") + ".txt")
try {
    $lines = foreach ($file in $files) {
        $absolutePath = $file.FullName.Replace('"', '""')
        $mountPath = "../../../Phoenix/Content/WwiseAudio/windows/en-us/" + $file.Name
        '"' + $absolutePath + '" "' + $mountPath + '"'
    }
    Set-Content -LiteralPath $tempList -Value $lines -Encoding ASCII

    Write-Host "Packaging $($files.Count) WEM files..."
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
