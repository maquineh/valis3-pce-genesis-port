param($rev,$routes='stage4,stage5,castle,observe,roof,keep',$regions='NTSC,PAL')
$jobs=foreach($v in $regions.Split(',')){foreach($t in $routes.Split(',')){"$v,$t"}}
$jobs | ForEach-Object -Parallel {
    $v,$t=$_.Split(',')
    $log="build/t271/$using:rev-$v-$t.log"
    if (Test-Path -LiteralPath $log){throw "Existing log $log"}
    python -B build/t271/port.py $using:rev $v $t *> $log
    "$v $t $LASTEXITCODE"
    Get-Content $log -Tail 3
} -ThrottleLimit 2
foreach($job in $jobs){
    $v,$t=$job.Split(',')
    if((Get-Content "build/t271/$rev-$v-$t.log" -Tail 1) -ne "OK $rev $v $t"){throw $job}
}


