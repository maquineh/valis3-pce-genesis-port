param($rev='t271',[switch]$CheckOnly,$routes='stage4,stage5,castle,observe,roof,keep',$regions='NTSC,PAL')
$ErrorActionPreference='Stop'
foreach($v in 'NTSC','PAL'){
  $d="build/stg1a-rooftops-20261212/$rev-$v"
  if ((Get-FileHash "$d/input/res/gfx/phase4b2.bin").Hash -ne (Get-FileHash "game/res/gfx/phase4b2.bin").Hash){throw 'phase4b2.bin'}
  foreach($src in 'stage4a_capture.c','stage4b3_capture.c','sandguard.h','streamed_corridor.h'){
    if ((Get-FileHash "$d/input/src/$src").Hash -ne (Get-FileHash "game/src/$src").Hash){throw $src}
  }
}
if ($CheckOnly){return}
pwsh -NoProfile -File build/t271/run.ps1 $rev $routes $regions
if($LASTEXITCODE){throw 'routes'}
