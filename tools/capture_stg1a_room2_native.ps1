param(
  [string]$Output = 'build/stg1a-room2-bg-hud-20261206/native-repro',
  [string]$Movie = 'build/stg1a-room2-pal-audit-20261205/native-observed/input.mcm',
  [string]$Firmware = 'build/stg1a-room2-pal-audit-20261205/native-observed/firmware/syscard3.pce',
  [string]$Disc = 'build/stg2a-scroll-transition-20261205/disc',
  [string]$BaseImage = 'valis-stg1a-pce-observer-20261205'
)
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Output) { throw "Output already exists: $Output" }
$capture = (New-Item -ItemType Directory -Path $Output).FullName
$context = (New-Item -ItemType Directory -Path "$capture/observer").FullName
New-Item -ItemType Directory -Path "$capture/firmware" | Out-Null
Copy-Item -LiteralPath $Movie -Destination "$capture/input.mcm"
Copy-Item -LiteralPath $Firmware -Destination "$capture/firmware/syscard3.pce"
Copy-Item -LiteralPath 'tools/stg1a_room2_native_observer.h' -Destination "$context/stg1a_observer.h"
@"
FROM $BaseImage
WORKDIR /work/mednafen
COPY stg1a_observer.h src/pce/stg1a_observer.h
RUN touch src/pce/pce.cpp && make -j4
"@ | Set-Content -Path "$context/Dockerfile" -Encoding ascii
docker build --network none -t valis-stg1a-native-observer-repro "$context" *> "$capture/build.log"
if ($LASTEXITCODE -ne 0) { throw "Observer build failed: $capture/build.log" }
$discPath = (Resolve-Path -LiteralPath $Disc).Path
docker run --rm --network none -e MEDNAFEN_HOME=/capture `
  -e MEDNAFEN_BATCH_MOVIE=/capture/input.mcm -e MEDNAFEN_BATCH_STATE=/capture/ending.mc0 `
  -e MEDNAFEN_BATCH_FRAMES=2101 -e STG1A_OBSERVATION=/capture/native-observations.bin `
  -e SDL_VIDEODRIVER=dummy -e SDL_AUDIODRIVER=dummy `
  --mount "type=bind,source=$capture,target=/capture" `
  --mount "type=bind,source=$discPath,target=/disc,readonly" `
  valis-stg1a-native-observer-repro -force_module pce -autosave 0 `
  '-video.driver' softfb '-video.frameskip' 0 -sound 0 -nothrottle 1 /disc/game.cue *> "$capture/run.log"
if ($LASTEXITCODE -ne 0) { throw "Native replay failed: $capture/run.log" }
Get-FileHash "$capture/native-observations.bin" -Algorithm SHA256
