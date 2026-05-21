@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==========================================
echo   Normalizador de direcciones - Georef
echo ==========================================
echo.

if not exist "venv\Scripts\python.exe" (
    echo Primera vez: instalando (puede tardar 1-2 minutos)...
    python -m venv venv
    if errorlevel 1 (
        echo.
        echo ERROR: No se encontro Python.
        echo Instalalo desde https://www.python.org/downloads/
        echo Marca la casilla "Add Python to PATH" al instalar.
        echo.
        pause
        exit /b 1
    )
    venv\Scripts\pip install -q -r requirements.txt
    echo Listo.
    echo.
)

echo Iniciando la aplicacion...
echo.
echo   NO CIERRES ESTA VENTANA mientras la uses
echo   Si el navegador no abre, entra a: http://127.0.0.1:5000
echo.
echo   Para cerrar: cierra esta ventana o pulsa una tecla al finalizar
echo.

venv\Scripts\python.exe app.py

pause
