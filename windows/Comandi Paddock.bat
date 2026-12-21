@echo off
rem Pixel Kart Paddock: a command window in the project folder, for the paddock commands.
chcp 65001 >nul
title Pixel Kart Paddock - comandi
cd /d "%~dp0.."
set PADDOCK=python
where py >nul 2>nul && set PADDOCK=py -3
echo Comandi: %PADDOCK% -m pkc_paddock [comando]   (senza comando: elenco completo)
echo Esempi:  %PADDOCK% -m pkc_paddock stato
echo          %PADDOCK% -m pkc_paddock prova "voglio il kart rosso"
echo.
cmd /k
