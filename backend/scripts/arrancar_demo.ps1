# Arranque de la demo de ATENEA Lumina.
#
# Configuración: el backend lee backend\.env al arrancar (override=False: una variable ya exportada gana).
# Este script ya no fuerza el remoto apagado: lo decide backend\.env (ATENEA_ROUTER_MODE, ATENEA_REMOTE_ENABLED).
# -SoloLocal fuerza el perfil del Demo Day sin internet y sin clave: local_only y remoto apagado, pase lo que pase en .env.
#
# Uso, desde la raíz del repositorio:
#   powershell -ExecutionPolicy Bypass -File backend\scripts\arrancar_demo.ps1
#   powershell -ExecutionPolicy Bypass -File backend\scripts\arrancar_demo.ps1 -SinModelo   # solo modo extractivo
#   powershell -ExecutionPolicy Bypass -File backend\scripts\arrancar_demo.ps1 -SoloLocal   # remoto apagado (Demo Day)
#
# 1. Si existen llama-server.exe y el GGUF, arranca llama.cpp en 127.0.0.1:9931 (-c 4096 -t 6 -ngl 0)
#    y espera hasta 30 s a que /health responda. Si no responde, sigue en modo extractivo (degradado).
# 2. Arranca FastAPI en 127.0.0.1:8000 en primer plano. Ctrl+C lo detiene; llama-server se cierra al salir.
param(
    [string]$LlamaDir = "$env:LOCALAPPDATA\hermes\profiles\atenea-lumina\cache\scratch\llamacpp",
    [int]$PuertoModelo = 9931,
    [int]$PuertoApp = 8000,
    [switch]$SinModelo,
    [switch]$SoloLocal
)

$ErrorActionPreference = "Stop"
$Backend = Split-Path -Parent $PSScriptRoot
$Repo = Split-Path -Parent $Backend

$Python = Join-Path $Backend ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Host "No existe backend\.venv. Créalo una vez (con internet): uv venv backend\.venv; uv pip install --python backend\.venv\Scripts\python.exe -r backend\requirements.txt"
    exit 1
}

if ($SoloLocal) {
    $env:ATENEA_ROUTER_MODE = "local_only"
    $env:ATENEA_REMOTE_ENABLED = "false"
    Write-Host "Perfil solo local (-SoloLocal): el remoto queda apagado aunque backend\.env lo habilite."
}
# El puerto del modelo y ATENEA_LLM_ENABLED los fija este arranque: son hechos del proceso llama-server.
$env:ATENEA_LOCAL_BASE_URL = "http://127.0.0.1:$PuertoModelo/v1"

$Servidor = Join-Path $LlamaDir "llama-server.exe"
$Modelo = Join-Path $LlamaDir "qwen2.5-0.5b-instruct-q8_0.gguf"
$ProcesoModelo = $null

if ($SinModelo) {
    $env:ATENEA_LLM_ENABLED = "false"
    Write-Host "Modo extractivo forzado (-SinModelo)."
}
elseif ((Test-Path $Servidor) -and (Test-Path $Modelo)) {
    $env:ATENEA_LLM_ENABLED = "true"
    $Log = Join-Path $env:TEMP "atenea_llama_server.log"
    Write-Host "Arrancando llama-server en 127.0.0.1:$PuertoModelo (log: $Log)"
    $ProcesoModelo = Start-Process -FilePath $Servidor -PassThru -WindowStyle Hidden `
        -RedirectStandardError $Log -RedirectStandardOutput "$Log.out" `
        -ArgumentList @("-m", "`"$Modelo`"", "-c", "4096", "-t", "6", "-ngl", "0",
                        "--host", "127.0.0.1", "--port", "$PuertoModelo")
    $listo = $false
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        try {
            $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 "http://127.0.0.1:$PuertoModelo/health"
            if ($r.StatusCode -eq 200) { $listo = $true; break }
        } catch { }
    }
    if ($listo) { Write-Host "llama-server listo en $($i + 1) s." }
    else { Write-Host "llama-server no respondió en 30 s: la demo sigue en modo extractivo (/health = degradado)." }
}
else {
    $env:ATENEA_LLM_ENABLED = "false"
    Write-Host "No se encontró llama-server o el GGUF en $LlamaDir. Modo extractivo (/health = degradado)."
}

try {
    Write-Host "Abriendo ATENEA en http://127.0.0.1:$PuertoApp/  (Ctrl+C para salir)"
    Set-Location $Backend
    & $Python -m uvicorn app.main:app --host 127.0.0.1 --port $PuertoApp
}
finally {
    if ($ProcesoModelo -and -not $ProcesoModelo.HasExited) {
        Stop-Process -Id $ProcesoModelo.Id -Force
        Write-Host "llama-server detenido."
    }
}
