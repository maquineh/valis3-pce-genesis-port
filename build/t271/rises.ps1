param($rev='t271',$regions='NTSC,PAL',$routes='step10787,step10789,red')
$ErrorActionPreference='Stop'
$jobs=foreach($v in $regions.Split(',')){foreach($t in $routes.Split(',')){"$v,$t"}}
$jobs | ForEach-Object -Parallel {
 $v,$t=$_.Split(',')
 $log="build/t271/$using:rev-$v-$t.log"
 if(Test-Path $log){throw $log}
 python -B build/t271/rise.py $using:rev $v $t *> $log
 Get-Content $log -Tail 2
 if($LASTEXITCODE){throw $log}
} -ThrottleLimit 3
