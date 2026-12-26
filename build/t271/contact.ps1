param($rev,$tag,$regions='NTSC,PAL',$routes='red-red,life-life,ring-ring,10787-10787,10789-10789,ice-ice',[int]$threads=2)
$ErrorActionPreference='Stop'
$env:PYTHONUTF8=1
$jobs=foreach($t in $routes.Split(',')){foreach($v in $regions.Split(',')){"$v-$t"}}
$jobs | ForEach-Object -Parallel {
 $v,$a,$b=$_.Split('-')
 $log="build/t271/$using:tag-$using:rev-$_.log"
 if(Test-Path $log){throw $log}
 python -B build/t271/contact.py $using:rev $v $a $b $using:tag *> $log
 "$_ $LASTEXITCODE"
 Get-Content $log -Tail 2
} -ThrottleLimit $threads
foreach($t in $jobs){if((Get-Content "build/t271/$tag-$rev-$t.log" -Tail 1) -notlike "OK $rev *"){throw $t}}
