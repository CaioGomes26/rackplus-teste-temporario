# ============================================================
# Script de Instalação Profissional — RACK+ Telemetry Agent
# ============================================================
# Modos de instalação:
#   1. Serviço do Windows (requer Administrador - copia para Program Files e oculta)
#   2. Auto-start por Registro de Usuário (sem admin - copia para Local AppData e oculta)
# ============================================================

param([switch]$UserMode)

$currentDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# ---------------------------------------------------------------------------
# Modo Serviço Windows (Administrador)
# ---------------------------------------------------------------------------
function Install-AsWindowsService {
    $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (-not $isAdmin) {
        Write-Error "Para instalar como serviço, execute este script como ADMINISTRADOR. Use -UserMode para instalar sem admin."
        Exit 1
    }

    Write-Host "Instalando o RACK+ Telemetry Agent como Serviço do Windows..." -ForegroundColor Green

    # Caminho do executável de origem
    $srcExe = "$currentDir\RackPlusTelemetryAgent.exe"
    $srcConfig = "$currentDir\config.ini"

    if (-not (Test-Path $srcExe)) {
        Write-Error "Executável de serviço não encontrado: $srcExe"
        Exit 1
    }

    # Definir pasta de destino oculta em Program Files
    $destDir = "C:\Program Files\RackPlusAgent"
    $destExe = "$destDir\RackPlusTelemetryAgent.exe"
    $destConfig = "$destDir\config.ini"

    Write-Host "Copiando arquivos de instalação para a pasta do sistema..." -ForegroundColor Yellow
    if (-not (Test-Path $destDir)) {
        New-Item -ItemType Directory -Path $destDir | Out-Null
    }

    # Oculta a pasta destino
    $dirObj = Get-Item $destDir -Force
    $dirObj.Attributes = $dirObj.Attributes -bor [System.IO.FileAttributes]::Hidden

    # Copia arquivos
    Copy-Item -Path $srcExe -Destination $destExe -Force
    if (Test-Path $srcConfig) {
        Copy-Item -Path $srcConfig -Destination $destConfig -Force
    }

    # Registra o serviço apontando para o caminho definitivo
    Write-Host "Registrando o serviço do Windows..." -ForegroundColor Yellow
    & $destExe install
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Falha ao registrar o serviço."
        Exit 1
    }

    # Define inicialização automática e inicia
    sc.exe config RackPlusTelemetryAgent start= auto | Out-Null
    Write-Host "Iniciando o serviço..." -ForegroundColor Yellow
    Start-Service -Name "RackPlusTelemetryAgent"

    Write-Host ""
    Write-Host "Serviço RACK+ instalado com sucesso em $destDir (pasta oculta)!" -ForegroundColor Green
    Write-Host "Você pode apagar com segurança a pasta onde descompactou o ZIP de instalação." -ForegroundColor Cyan
}

# ---------------------------------------------------------------------------
# Modo Usuário — Auto-start via Registro (Sem Admin)
# ---------------------------------------------------------------------------
function Install-AsUserStartup {
    Write-Host "Instalando o RACK+ Agent em modo usuário..." -ForegroundColor Green

    $srcExe = "$currentDir\RackPlusAgent.exe"
    $srcConfig = "$currentDir\config.ini"

    if (-not (Test-Path $srcExe)) {
        Write-Error "Executável standalone não encontrado: $srcExe"
        Exit 1
    }

    # Definir pasta de destino oculta em Local AppData
    $destDir = "$env:LOCALAPPDATA\RackPlusAgent"
    $destExe = "$destDir\RackPlusAgent.exe"
    $destConfig = "$destDir\config.ini"

    Write-Host "Copiando arquivos de instalação para a pasta de dados local..." -ForegroundColor Yellow
    if (-not (Test-Path $destDir)) {
        New-Item -ItemType Directory -Path $destDir | Out-Null
    }

    # Oculta a pasta destino
    $dirObj = Get-Item $destDir -Force
    $dirObj.Attributes = $dirObj.Attributes -bor [System.IO.FileAttributes]::Hidden

    # Copia arquivos
    Copy-Item -Path $srcExe -Destination $destExe -Force
    if (Test-Path $srcConfig) {
        Copy-Item -Path $srcConfig -Destination $destConfig -Force
    }

    # Registra no registro Run para iniciar no logon
    $regPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
    $regName = "RackPlusTelemetryAgent"
    Set-ItemProperty -Path $regPath -Name $regName -Value "`"$destExe`"" -Force

    # Inicia imediatamente em segundo plano ocultando a janela
    Write-Host "Iniciando o agente em segundo plano..." -ForegroundColor Yellow
    Start-Process -FilePath $destExe -WorkingDirectory $destDir -WindowStyle Hidden

    Write-Host ""
    Write-Host "Agente RACK+ instalado com sucesso em $destDir (pasta oculta)!" -ForegroundColor Green
    Write-Host "Você pode apagar com segurança a pasta onde descompactou o ZIP de instalação." -ForegroundColor Cyan
}

# ---------------------------------------------------------------------------
# Entrada do Script
# ---------------------------------------------------------------------------
if ($UserMode) {
    Install-AsUserStartup
} else {
    Install-AsWindowsService
}
