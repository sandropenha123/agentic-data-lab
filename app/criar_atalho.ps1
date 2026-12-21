# Cria o atalho "Agentic Data Lab" (com ícone) na Área de Trabalho e no Menu Iniciar.
# Uso, na pasta raiz do curso:  powershell -ExecutionPolicy Bypass -File app\criar_atalho.ps1
$raiz = Split-Path -Parent $PSScriptRoot
$vbs  = Join-Path $PSScriptRoot "abrir-app.vbs"
$ico  = Join-Path $PSScriptRoot "icone-adl.ico"
$sh   = New-Object -ComObject WScript.Shell
$destinos = @([Environment]::GetFolderPath("Desktop"), (Join-Path ([Environment]::GetFolderPath("StartMenu")) "Programs"))
foreach ($pasta in $destinos) {
    $lnk = $sh.CreateShortcut((Join-Path $pasta "Agentic Data Lab.lnk"))
    $lnk.TargetPath = Join-Path $env:WINDIR "System32\wscript.exe"
    $lnk.Arguments = '"' + $vbs + '"'
    $lnk.WorkingDirectory = $raiz
    $lnk.IconLocation = $ico
    $lnk.Description = "Agentic Data Lab: curso de agentes de IA com Claude Code"
    $lnk.Save()
    Write-Host "Atalho criado em $pasta"
}
