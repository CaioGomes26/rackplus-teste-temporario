# ============================================================
# Script de Automação de Build e Empacotamento — RACK+
# ============================================================

# Define os caminhos relativos ao script
$agenteDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$rootDir = Split-Path -Parent $agenteDir
$releaseDir = "$rootDir\dist_release"

Write-Host "==================================================" -ForegroundColor Cyan
Write-Host " RACK+ Telemetry Agent - Automatizador de Build" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan

# 1. Limpa builds e arquivos temporários antigos
Write-Host "[1/5] Limpando compilações antigas..." -ForegroundColor Yellow
Remove-Item -Path "$rootDir\build", "$rootDir\dist", "$rootDir\*.spec" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path $releaseDir -Recurse -Force -ErrorAction SilentlyContinue

# 2. Executa a compilação via PyInstaller
Write-Host "[2/5] Compilando executáveis com PyInstaller..." -ForegroundColor Yellow

# Compila o executável standalone
Write-Host " -> Compilando RackPlusAgent.exe..." -ForegroundColor Gray
& "$rootDir\venv\Scripts\pyinstaller" --onefile --name RackPlusAgent --hidden-import=win32timezone --hidden-import=winreg --clean "$agenteDir\run_agent.py" | Out-Null

if ($LASTEXITCODE -ne 0) {
    Write-Error "Falha ao compilar RackPlusAgent.exe"
    Exit 1
}

# Compila o executável de serviço
Write-Host " -> Compilando RackPlusTelemetryAgent.exe..." -ForegroundColor Gray
& "$rootDir\venv\Scripts\pyinstaller" --onefile --name RackPlusTelemetryAgent --hidden-import=win32timezone --clean "$agenteDir\service_wrapper.py" | Out-Null

if ($LASTEXITCODE -ne 0) {
    Write-Error "Falha ao compilar RackPlusTelemetryAgent.exe"
    Exit 1
}

# 3. Cria a estrutura da pasta de distribuição final
Write-Host "[3/5] Organizando pasta final de distribuição..." -ForegroundColor Yellow
New-Item -ItemType Directory -Path $releaseDir | Out-Null

# Copia os arquivos essenciais
Copy-Item -Path "$rootDir\dist\RackPlusAgent.exe" -Destination $releaseDir -Force
Copy-Item -Path "$rootDir\dist\RackPlusTelemetryAgent.exe" -Destination $releaseDir -Force
Copy-Item -Path "$agenteDir\config.ini" -Destination "$releaseDir\config.ini" -Force
Copy-Item -Path "$agenteDir\install.ps1" -Destination "$releaseDir\install.ps1" -Force

# 4. Cria o arquivo compactado (ZIP) pronto para envio
Write-Host "[4/5] Criando arquivo ZIP para distribuição..." -ForegroundColor Yellow
$zipPath = "$rootDir\RackPlusTelemetryAgent_Release.zip"
Remove-Item -Path $zipPath -Force -ErrorAction SilentlyContinue
Compress-Archive -Path "$releaseDir\*" -DestinationPath $zipPath

# 5. Limpa a sujeira gerada pelo PyInstaller (deixando apenas o produto final)
Write-Host "[5/5] Limpando pastas temporárias do PyInstaller..." -ForegroundColor Yellow
Remove-Item -Path "$rootDir\build", "$rootDir\dist", "$rootDir\*.spec" -Recurse -Force -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "==================================================" -ForegroundColor Green
Write-Host " Build concluído com sucesso!" -ForegroundColor Green
Write-Host " Pasta gerada: $releaseDir" -ForegroundColor Cyan
Write-Host " Arquivo ZIP pronto: $zipPath" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Green
