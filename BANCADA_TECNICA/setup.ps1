param([switch]$QA,[switch]$Instalar)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
$py=Join-Path $root '.venv-mrcf\Scripts\python.exe'
$payload=(Resolve-Path '_build_mrcf\dist\MRCF-Tecnico').Path
$out=(Join-Path $root '_build_mrcf\setup')
New-Item -ItemType Directory -Path $out -Force | Out-Null
$iscc=@((Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'),(Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Inno Setup 6\ISCC.exe')) | Where-Object {Test-Path -LiteralPath $_} | Select-Object -First 1
if(-not $iscc -or (Get-AuthenticodeSignature -LiteralPath $iscc).Status -ne 'Valid'){throw 'Inno Setup autenticado indisponível'}
function Compile([string]$canal,[string]$ver){
 $issSource=Join-Path $PSScriptRoot 'mrcf-tecnico.iss'
 $iss=Join-Path $PSScriptRoot ('.build-temporario-'+$canal+'-'+$ver+'.iss')
 (Get-Content -LiteralPath $issSource -Raw) | Set-Content -LiteralPath $iss -Encoding utf8BOM
 try {
   $v=Join-Path $payload 'versao.txt'
   Set-Content -LiteralPath $v -Value $ver -Encoding ascii
   & $iscc "/DBuildVersion=$ver" "/DSuffix=$canal" "/DSetupOut=$out" $iss *> (Join-Path $out "compilacao-$canal-$ver.log")
   if($LASTEXITCODE){Get-Content -Tail 16 (Join-Path $out "compilacao-$canal-$ver.log");throw "ISCC falhou: $canal"}
   $setup=Join-Path $out "MRCF-Tecnico-Blocos-$canal-$ver-Windows-x64.exe"
   "$((Get-FileHash -LiteralPath $setup).Hash.ToLower())  $(Split-Path $setup -Leaf)" | Set-Content -LiteralPath "$setup.sha256" -Encoding ascii
 } finally {Remove-Item -LiteralPath $iss -ErrorAction SilentlyContinue}
}
function Inst([string]$canal,[string]$ver,[string]$log){
 $setup=Join-Path $out "MRCF-Tecnico-Blocos-$canal-$ver-Windows-x64.exe"
 (Start-Process -FilePath $setup -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',('/LOG="'+(Join-Path $out $log)+'"')) -WindowStyle Hidden -PassThru -Wait).ExitCode
}
function Smok([string]$app){
 $p=Start-Process -FilePath (Join-Path $app 'MRCF-Tecnico.exe') -ArgumentList '--smoke' -WindowStyle Hidden -PassThru
 if(-not $p.WaitForExit(180000)){Stop-Process -Id $p.Id;throw 'Smoke excedeu 180 s no EXE desta prova'}
 if($p.ExitCode){throw "Smoke do EXE falhou: $($p.ExitCode)"}
}
function Probe([string]$app,[string]$data,[bool]$gravar){
 $port=& $py -B -c "import socket; s=socket.socket();s.bind(('127.0.0.1',0));print(s.getsockname()[1]);s.close()"
 $args=@('--sem-janela','--porta',$port)
 if($data){$args+=@('--perfil',('"'+$data+'"'))}
 $p=Start-Process -FilePath (Join-Path $app 'MRCF-Tecnico.exe') -ArgumentList $args -WindowStyle Hidden -PassThru
 try{
  $base="http://127.0.0.1:$port"
  for($i=0;$i -lt 100;$i++){
   try{$s=Invoke-RestMethod "$base/api/estado" -TimeoutSec 2;break}catch{if($p.HasExited){throw 'Servidor instalado encerrou'}; Start-Sleep -Seconds 1}
  }
  if(-not $s){throw 'Endpoint do executável instalado não abriu'}
  if($gravar){
    $d=Invoke-RestMethod "$base/api/demo" -TimeoutSec 10
    $r=Invoke-RestMethod "$base/api/analisar" -Method Post -ContentType 'application/json' -Headers @{'X-MRCF-Tecnico'='v1'} -Body (@{dataset=$d;registrar=$true}|ConvertTo-Json -Depth 15 -Compress) -TimeoutSec 15
    if(-not $r.gravado -or $r.resultado.achados[0].estado -ne 'replicado'){throw 'Fixture do EXE instalado não replicou'}
    $d=Invoke-RestMethod "$base/api/blocos/demo" -TimeoutSec 10
    $r=Invoke-RestMethod "$base/api/blocos/analisar" -Method Post -ContentType 'application/json' -Headers @{'X-MRCF-Tecnico'='v1'} -Body (@{dataset=$d;registrar=$true;macro=$null}|ConvertTo-Json -Depth 15 -Compress) -TimeoutSec 15
    if(-not $r.gravado -or $r.resultado.schema -ne 'mrcf.resultado.blocos.v2'){throw 'Prova de blocos no EXE instalado falhou'}
    $s=Invoke-RestMethod "$base/api/estado"
  }
  return $s
 }finally{
   if(-not $p.HasExited){Stop-Process -Id $p.Id; if(-not $p.WaitForExit(10000)){throw 'Servidor descartável não encerrou'}}
 }
}
if($QA){
 $ap=Join-Path $env:LOCALAPPDATA 'Programs\MRCF Tecnico Blocos QA'
 $qaData=Join-Path $out ('qa-persistencia-'+[guid]::NewGuid().ToString('N'))
 if(Test-Path -LiteralPath $ap){throw 'Diretório QA já existente; preservar'}
 Compile 'QA' '1.1.0'
 Compile 'QA' '1.2.0'
 if((Inst 'QA' '1.1.0' 'instalacao-QA-A.log') -ne 0){throw 'Falha instalação QA'}
 Smok $ap
 $r=Probe $ap $qaData $true
 if($r.relatorios -ne 2 -or $r.grafo.eventos -lt 1){throw 'Sem persistência inicial'}
 $db=Join-Path $qaData 'relatorios-minimos.sqlite3'
 $sha=(Get-FileHash -LiteralPath $db).Hash
 if((Inst 'QA' '1.2.0' 'instalacao-QA-B.log') -ne 0){throw 'Upgrade QA falhou'}
 Smok $ap
 $r=Probe $ap $qaData $false
 if($r.relatorios -ne 2 -or (Get-FileHash -LiteralPath $db).Hash -ne $sha){throw 'Upgrade alterou relatório'}
 if((Inst 'QA' '1.1.0' 'downgrade-QA.log') -eq 0){throw 'Downgrade não bloqueado'}
 $un=Start-Process -FilePath (Join-Path $ap 'unins000.exe') -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -WindowStyle Hidden -PassThru -Wait
 if($un.ExitCode -or (Get-FileHash -LiteralPath $db).Hash -ne $sha){throw 'Rollback QA falhou'}
 'QA: HTTP instalado, upgrade, downgrade bloqueado e desinstalação preservando SQLite sintético aprovados.' | Tee-Object -FilePath (Join-Path $out 'qa-resumo.txt')
}
Compile 'Candidato' '1.2.0'
if($Instalar){
 if(-not $QA){throw 'A instalação precisa da aprovação QA nesta execução'}
 $app=Join-Path $env:LOCALAPPDATA 'Programs\MRCF Tecnico Blocos Candidato'
 $data=Join-Path $env:LOCALAPPDATA 'MRCF Tecnico Blocos Candidato\Dados'
 if((Test-Path -LiteralPath $app) -or (Test-Path -LiteralPath $data)){throw 'Candidato já existente, não sobrescrever'}
 if((Inst 'Candidato' '1.2.0' 'instalacao-candidato.log') -ne 0){throw 'Falha na instalação local'}
 Smok $app
 $r=Probe $app '' $false
 if($r.version -ne '1.2.0' -or $r.relatorios -ne 0){throw 'Identidade do perfil diferente'}
 'MRCF Tecnico Blocos Candidato 1.2.0 instalado em pasta separada; HTTP e smoke aprovados.' | Tee-Object -FilePath (Join-Path $out 'local-resumo.txt')
}
