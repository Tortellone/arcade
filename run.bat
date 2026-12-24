@echo off
rem Avvia un progetto: run.bat [nome]. Senza nome avvia l'ultimo aperto nell'editor.
cd /d "%~dp0"
set PYTHON=C:\Users\rober\AppData\Local\Python\bin\python.exe
if "%~1"=="" ("%PYTHON%" game.py) else ("%PYTHON%" game.py --project "%~1")
pause
