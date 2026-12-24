param()
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
$py=Join-Path $root '.venv-mrcf\Scripts\python.exe'
& $py -B -X utf8 BANCADA_TECNICA\prova_tecnica.py
if($LASTEXITCODE){throw 'Prova HTTP falhou'}
& $py -B -X utf8 BANCADA_TECNICA/prova_blocos.py
if($LASTEXITCODE){throw 'Prova V2 falhou'}
& $py -B -X utf8 -m PyInstaller --noconfirm --clean --onedir --windowed --contents-directory . --name MRCF-Tecnico --icon "$root\BANCADA_TECNICA\mrcf.ico" --distpath _build_mrcf\dist --workpath _build_mrcf\work --specpath _build_mrcf --paths BANCADA_TECNICA --hidden-import motor_tecnico --hidden-import experience_viewer --hidden-import cloud_r9.transfer --hidden-import prova_tecnica --hidden-import prova_blocos --add-data "$root\BANCADA_TECNICA\index-blocos.html;." --add-data "$root\BANCADA_TECNICA\index-tecnico.html;." --add-data "$root\BANCADA_TECNICA\index-experiencias.html;." --add-data "$root\BANCADA_TECNICA\mrcf.ico;." BANCADA_TECNICA\mrcf_tecnico.py
if($LASTEXITCODE){throw 'PyInstaller falhou'}
