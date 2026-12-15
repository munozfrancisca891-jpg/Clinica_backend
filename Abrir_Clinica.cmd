@echo off
setlocal
cd /d "%~dp0"
set "CLINICA_URL=http://127.0.0.1:8002/"
title Presentacion - Clinica Oliva
echo Direccion de la clinica: %CLINICA_URL%
curl.exe --noproxy "*" --silent --fail --max-time 3 "%CLINICA_URL%" >nul 2>nul
if not errorlevel 1 (
    start "" "%CLINICA_URL%"
    exit /b 0
)
".venv\Scripts\python.exe" manage.py showmigrations pacientes >nul
if errorlevel 1 (
    echo Revisa que MySQL este en verde en XAMPP y vuelve a abrir este archivo.
    pause
    exit /b 1
)
echo Deja esta ventana abierta durante la presentacion.
start "" /b powershell -NoProfile -Command "for ($i=0; $i -lt 30; $i++) { try { $r=Invoke-WebRequest -UseBasicParsing $env:CLINICA_URL -TimeoutSec 2; if ($r.StatusCode -eq 200) { Start-Process $env:CLINICA_URL; break } } catch { }; Start-Sleep -Seconds 1 }"
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8002 --noreload
pause
