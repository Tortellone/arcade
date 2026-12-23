@echo off
rem Genera output\game.exe: un unico file con gioco, livelli, immagini e librerie.
setlocal
cd /d "%~dp0"
set PYTHON=C:\Users\rober\AppData\Local\Python\bin\python.exe
set VENV=build\venv

rem Ambiente separato: nell'exe finiscono solo le librerie del gioco
if not exist "%VENV%\Scripts\python.exe" "%PYTHON%" -m venv "%VENV%" || goto errore
"%VENV%\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check arcade==3.3.3 pyinstaller==6.22.3 || goto errore

"%VENV%\Scripts\python.exe" -m PyInstaller --onefile --windowed --noconfirm --log-level WARN ^
    --name game --distpath output --workpath build\pyinstaller --specpath build ^
    --add-data "%CD%\settings.md;." ^
    --add-data "%CD%\sprites;sprites" ^
    --add-data "%CD%\images;images" ^
    --add-data "%CD%\texture;texture" ^
    game.py || goto errore

echo.
echo Creato: %CD%\output\game.exe
if not "%1"=="--no-pause" pause
exit /b 0

:errore
echo.
echo Generazione non riuscita: controlla i messaggi qui sopra.
if not "%1"=="--no-pause" pause
exit /b 1
