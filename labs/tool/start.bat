@echo off
chcp 65001 > nul
echo ==============================================================
echo       P2IS FR Translation Tool - Demarrage
echo ==============================================================
echo.

:: Liberer le port de l'atelier (et seulement lui : l'ancien script tuait tous les Python de la machine)
echo Nettoyage des anciens processus...
FOR /F "tokens=5" %%a IN ('netstat -aon ^| find ":8000" ^| find "LISTENING"') DO taskkill /F /PID %%a 2>nul

echo Verification des dependances Python...
python -m pip install -r "%~dp0..\..\requirements.txt" --quiet

echo.
echo Lancement du serveur...
cd /d "%~dp0..\.."
python -m labs.tool.server.server

echo.
echo Le serveur s'est arrete (ou a crash).
pause
