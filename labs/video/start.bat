@echo off
chcp 65001 > nul
echo =========================================
echo       P2IS Video Lab - Demarrage
echo =========================================
echo.

:: Liberer le port de l'atelier (8003)
echo Nettoyage des anciens processus...
FOR /F "tokens=5" %%a IN ('netstat -aon ^| find ":8003" ^| find "LISTENING"') DO taskkill /F /PID %%a 2>nul

echo Verification des dependances Python...
python -m pip install -r "%~dp0..\..\requirements.txt" --quiet

where ffmpeg >nul 2>nul || echo ATTENTION : FFmpeg introuvable dans le PATH, l'apercu et le sous-titrage ne marcheront pas.

echo.
echo Lancement du serveur...
cd /d "%~dp0..\.."
python -m labs.video.server.server_video

echo.
echo Le serveur s'est arrete (ou a crash).
pause
