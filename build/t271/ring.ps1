param($rev='t271')
$ErrorActionPreference='Stop'
'NTSC','PAL' | ForEach-Object -Parallel {
 $v=$_
 $log="build/t271/$using:rev-$v-ring.log"
 if(Test-Path $log){throw $log}
 python -B build/t271/ring.py $using:rev $v *> $log
 if($LASTEXITCODE){Get-Content $log -Tail 6;throw $v}
 Get-Content $log -Tail 2
} -ThrottleLimit 2
