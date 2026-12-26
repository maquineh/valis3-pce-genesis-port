param($rev,$n)
$ErrorActionPreference='Stop'
$env:PYTHONUTF8=1
python -B build/t271/tune.py $rev $n
if($LASTEXITCODE){throw 'tune'}
pwsh -NoProfile -File build/t271/build.ps1 PAL $rev "build/t271/$rev" *> "build/t271/$rev-build.log"
if($LASTEXITCODE){throw 'build'}
python -B build/t271/cal.py $rev PAL $rev *> "build/t271/$rev-cal.log"
Get-Content "build/t271/$rev-cal.log" -Tail 5
