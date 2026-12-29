[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$InputDir,

    [Parameter(Mandatory = $true)]
    [string]$OutputDir,

    [string]$Ffmpeg = "ffmpeg"
)

$ErrorActionPreference = "Stop"

$source = Resolve-Path -LiteralPath $InputDir -ErrorAction Stop
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
$destination = (Resolve-Path -LiteralPath $OutputDir).Path

$files = Get-ChildItem -LiteralPath $source.Path -Filter "*.mp3" -File
if ($files.Count -eq 0) {
    throw "No MP3 files found in $($source.Path)"
}

$failed = @()
foreach ($file in $files) {
    $target = Join-Path $destination ($file.BaseName + ".wav")
    Write-Host "Converting $($file.Name) -> $([IO.Path]::GetFileName($target))"
    & $Ffmpeg -hide_banner -loglevel error -y -i $file.FullName -vn -ac 1 -ar 48000 -c:a pcm_s16le $target
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $target)) {
        $failed += $file.Name
        Write-Warning "Conversion failed: $($file.Name)"
    }
}

Write-Host "Converted: $($files.Count - $failed.Count); failed: $($failed.Count)"
if ($failed.Count -gt 0) {
    throw ("FFmpeg failed for: " + ($failed -join ", "))
}
