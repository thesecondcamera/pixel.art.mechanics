@echo off
rem Pixel Kart Paddock: opens the dashboard in the browser and reads Instagram comments.
chcp 65001 >nul
title Pixel Kart Paddock
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 -m pkc_paddock avvia
  goto fine
)
where python >nul 2>nul
if %errorlevel%==0 (
  python -m pkc_paddock avvia
  goto fine
)
echo.
echo Python non trovato. Installalo da https://www.python.org/downloads/
echo e durante l'installazione spunta "Add python.exe to PATH". Poi riapri questo file.
:fine
echo.
pause
