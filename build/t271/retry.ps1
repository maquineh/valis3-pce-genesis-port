param($version='t271')
$jobs=foreach($v in 'NTSC','PAL'){"$v,$version"}
$jobs | ForEach-Object -Parallel {
    $v,$rev=$_.Split(',')
    $log="build/t271/$rev-$v-life.log"
    if (Test-Path -LiteralPath $log){throw "Existing log $log"}
    python -B build/t271/retry.py $rev $v *> $log
    Get-Content $log -Tail 3
    if($LASTEXITCODE){throw $log}
} -ThrottleLimit 2


