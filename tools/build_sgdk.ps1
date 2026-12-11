# Build an SGDK Sega CD disc using the local megadev compiler image.
param(
    [string]$Sgdk = $env:GDK,
    [string]$CompilerImage = "megacd-build",
    [string]$Python = "python"
)
$ErrorActionPreference = "Stop"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not $Sgdk) { $Sgdk = Join-Path (Split-Path $repo) "tools/sgdk" }
$Sgdk = (Resolve-Path $Sgdk).Path
if (-not (Test-Path (Join-Path $Sgdk "src/dma.c"))) { throw "Set -Sgdk to an SGDK 2.11 source tree." }
$out = (New-Item -Force -ItemType Directory (Join-Path $repo "build/sgdk_cd")).FullName

Push-Location $repo
try {
    & $Python tools/extract_audio/retail_audio.py
    if ($LASTEXITCODE) { throw "Retail audio extraction failed." }
    & $Python tools/extract_sgdk_scenes.py
    if ($LASTEXITCODE) { throw "PCE capture extraction failed." }
    & $Python tools/pce_stage_tables.py --scene-dir build/sgdk_scenes
    if ($LASTEXITCODE) { throw "PCE terrain extraction failed." }
    $hudFrames = @(10, 90, 180, 240, 300, 360, 420, 600, 840)
    $hudMissing = -not (Test-Path "build/pce_parity/input/hud-source/frame-0180.state.gz") -or
                  -not (Test-Path "build/pce_parity/input/hud-source/frame-0840.state.gz")
    foreach ($frame in $hudFrames) {
        if (-not (Test-Path ("build/pce_parity/input/hud-source/frame-{0:D4}.ppm" -f $frame))) {
            $hudMissing = $true
        }
    }
    if ($hudMissing) {
        & wsl -e python3 tools/pce_input_oracle.py --input "2=I,5=idle,18=I,21=idle,34=I,37=idle,50=I,53=idle,66=I,69=idle,82=I,85=idle,98=I,101=idle,114=I,117=idle,145=right" --frames 840 --save 10 90 180 240 300 360 420 600 840 --out build/pce_parity/input/hud-source
        if ($LASTEXITCODE) { throw "Stage 1A HUD reference capture failed." }
    }
    if (-not (Test-Path "build/pce_parity/input/civilian-dialogue/frame-0010.ppm") -or
        -not (Test-Path "build/pce_parity/input/civilian-dialogue/frame-0050.ppm")) {
        & wsl -e python3 tools/pce_input_oracle.py --state build/pce_parity/input/hud-source/frame-0180.state.gz --input "1=II,4=idle,20=I,23=idle,40=II,43=idle" --frames 55 --save 10 50 --out build/pce_parity/input/civilian-dialogue
        if ($LASTEXITCODE) { throw "Stage 1A dialogue reference capture failed." }
    }
    if (-not (Test-Path "build/pce_parity/input/room1-slow/frame-0050.ppm") -or
        -not (Test-Path "build/pce_parity/input/room1-slow/frame-0150.ppm") -or
        -not (Test-Path "build/pce_parity/input/room1-slow/frame-0250.ppm") -or
        -not (Test-Path "build/pce_parity/input/room1-slow/frame-0350.ppm")) {
        & wsl -e python3 tools/pce_input_oracle.py --state build/pce_parity/input/hud-source/frame-0840.state.gz --input "1=I,4=idle,101=I,104=idle,201=I,204=idle,301=I,304=idle,401=I,404=idle" --frames 404 --save 50 150 250 350 --out build/pce_parity/input/room1-slow
        if ($LASTEXITCODE) { throw "Stage 1A room 1 dialogue reference capture failed." }
    }
    if (-not (Test-Path "build/pce_parity/input/room1-script/trace.json") -or
        -not (Test-Path "build/pce_parity/input/room1-script/dialogue-09.ppm") -or
        -not (Test-Path "build/pce_parity/input/room1-script/end.state.gz")) {
        & wsl -e python3 tools/pce_room1_oracle.py
        if ($LASTEXITCODE) { throw "Stage 1A scripted room reference capture failed." }
    }
    if (-not (Test-Path "build/pce_parity/input/room2-script/trace.json") -or
        -not (Test-Path "build/pce_parity/input/room2-script/dialogue-00.ppm") -or
        -not (Test-Path "build/pce_parity/input/room2-script/end.state.gz")) {
        & wsl -e python3 tools/pce_room1_oracle.py --state build/pce_parity/input/room1-script/end.state.gz --finish-room 3 --finish-character 0 --frames 8000 --out build/pce_parity/input/room2-script
        if ($LASTEXITCODE) { throw "Stage 1A vertical sequence reference capture failed." }
    }
    if (-not (Test-Path "build/pce_parity/input/room3-entry/frame-0030.state.gz")) {
        & wsl -e python3 tools/pce_input_oracle.py --state build/pce_parity/input/room2-script/end.state.gz --input "1=idle" --frames 30 --save 30 --out build/pce_parity/input/room3-entry
        if ($LASTEXITCODE) { throw "Stage 1A armed-entry reference capture failed." }
    }
    if (-not (Test-Path "build/pce_parity/input/sfx-attack/audio.wav") -or
        -not (Test-Path "build/pce_parity/input/sfx-idle/audio.wav")) {
        & wsl -e python3 tools/pce_input_oracle.py --state build/pce_parity/input/room3-entry/frame-0030.state.gz --input "1=II,4=idle" --frames 90 --audio --cdda-volume 0 --out build/pce_parity/input/sfx-attack
        if ($LASTEXITCODE) { throw "Stage 1A attack audio capture failed." }
        & wsl -e python3 tools/pce_input_oracle.py --state build/pce_parity/input/room3-entry/frame-0030.state.gz --input "1=idle" --frames 90 --audio --cdda-volume 0 --out build/pce_parity/input/sfx-idle
        if ($LASTEXITCODE) { throw "Stage 1A audio control capture failed." }
    }
    & $Python tools/pack_stage1a_sfx.py
    if ($LASTEXITCODE) { throw "Stage 1A attack PCM conversion failed." }
    & $Python tools/pack_stage1a_play.py
    if ($LASTEXITCODE) { throw "Stage 1A gameplay resources failed verification." }
    & $Python tools/build_sgdk_cd.py $Sgdk $CompilerImage
    if ($LASTEXITCODE) { throw "68000 link or disc verification failed." }
    & $Python tools/sgdk_make_disc.py build/sgdk_cd/valis3.iso build/sgdk_cd/valis3
    if ($LASTEXITCODE) { throw "Audio packaging failed." }
} finally {
    Pop-Location
}
