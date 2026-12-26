param($rev='t271')
$ErrorActionPreference='Stop'
$jobs=foreach($t in 'retry','ring'){foreach($v in 'NTSC','PAL'){"$v,$t"}}
$jobs | ForEach-Object -Parallel {
  $v,$t=$_.Split(',')
  $log="build/t271/return-$using:rev-$v-$t.log"
  if(Test-Path $log){throw $log}
  python -B "build/t271/$t.py" $using:rev $v --return *> $log
  Get-Content $log -Tail 2
  if($LASTEXITCODE){throw $log}
} -ThrottleLimit 2
