PARAM(
  [string]$Model = 'medium'


$root = Join-Path $HOME 'VideoDubbing'
$incoming = Join-Path $root 'incoming'
$output = Join-Path $root 'output'
$pyexe = Join-Path $root '.venv\Scripts\python.exe'
$script = Join-Path $root 'dub_video_offline.py'
$gloss = Join-Path $root 'glossary\terms.txt'

# Ensure required directories exist
if (!(Test-Path $incoming)) { New-Item -ItemType Directory -Path $incoming | Out-Null }
if (!(Test-Path $output)) { New-Item -ItemType Directory -Path $output | Out-Null }

if (!(Test-Path $pyexe)) { Write-Error 'Python venv not found.'; exit 1 }
if (!(Test-Path $script)) { Write-Error 'Script not found.'; exit 1 }

Get-ChildItem -Path $incoming -File -Include *.mp4,*.mkv,*.mov,*.avi | ForEach-Object {
  $in= $_.FullName
  $name = [System.IO.Path]::GetFileNameWithoutExtension($_.Name)
  $out = Join-Path $output "$name.dubbed.mp4"
  Write-Host "Processing: $($_.Name) -> $name.dubbed.mp4" -ForegroundColor Cyan
   & $pyexe $script --input "$in" --output "$out" --glossary "$gloss" --model "$Model"
}