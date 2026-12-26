param($rev='t271')
$ErrorActionPreference='Stop'
$env:VALIS_REV=$rev
$env:PYTHONUTF8=1
function Wait-Route($t){
 foreach($v in 'NTSC','PAL'){
  foreach($r in 't270h',$rev){
   $p="build/t271/$r-$v-$t.log"
   $limit=(Get-Date).AddMinutes(40)
   do{
    if(Test-Path $p){
     $s=Get-Content $p -Tail 1
     if($s -like "OK $r *"){break}
     if($s -match 'Error|Exception'){throw $s}
    }
    if((Get-Date) -gt $limit){throw $p}
    Start-Sleep -Seconds 8
   }while($true)
  }
 }
}
function Invoke-Suite($list){
 foreach($test in $list){
  $file="build/t271/$test-2.log"
  if(Test-Path $file){throw $file}
  python -B "build/t271/$test.py" *> $file
  "$test $LASTEXITCODE" | Add-Content build/t271/results.txt
  if($LASTEXITCODE){Write-Output "Failure in $file"}
 }
}
Invoke-Suite @('disc')
foreach($t in 'life','ring','stage4'){Wait-Route $t}
Invoke-Suite @('timing','verify','damage','poses','desert','maps','check_maps','shared')
foreach($t in 'step10787','step10789','red'){Wait-Route $t}
Invoke-Suite @('freeze','panels','budget')
foreach($t in 'stage5','observe','castle','roof','keep'){Wait-Route $t}
foreach ($r in 't270h',$rev) {
 while(!(Test-Path "build/t271/return-$r-PAL-ring.log") -or !(Get-Content "build/t271/return-$r-PAL-ring.log" -Tail 1 | Select-String "^OK ")){Start-Sleep -Seconds 8}
}
Invoke-Suite @('compare','audit','sheets','body_sheet','seams','reentry')
Get-ChildItem -File -Recurse -Force dist | Sort-Object FullName | Get-FileHash | Select-Object Path,Hash | Export-Csv build/t271/dist-after.csv -NoTypeInformation -NoClobber
if(Compare-Object (Get-Content build/t271/dist-before.csv) (Get-Content build/t271/dist-after.csv)){throw 'dist'}
if(Select-String -Path build/t271/results.txt -Pattern ' [^0]'){throw 'See results.txt'}
if(Test-Path build/t271/twice.csv){Invoke-Suite @('report')}
