@echo off
rem Genera output\NOME.exe: un unico file con il gioco e un solo progetto.
rem Uso: genera_exe.bat [nome] [--no-pause]. Senza nome vale l'ultimo progetto aperto nell'editor.
setlocal
cd /d "%~dp0"
set PROGETTO=
set PAUSA=si
:argomenti
if "%~1"=="" goto fine_argomenti
if "%~1"=="--no-pause" (set PAUSA=no) else (set "PROGETTO=%~1")
shift
goto argomenti
:fine_argomenti
if not defined PROGETTO if exist progetti\.ultimo set /p PROGETTO=<progetti\.ultimo
if not defined PROGETTO set PROGETTO=test
set "CARTELLA=%CD%\progetti\%PROGETTO%"
if not exist "%CARTELLA%\settings.md" echo Progetto non trovato: %CARTELLA%& goto errore
set PYTHON=C:\Users\rober\AppData\Local\Python\bin\python.exe
set VENV=build\venv
rem Le cartelle delle logiche e dei suoni mancano finche' il progetto non ne ha
set "LOGICHE="
if exist "%CARTELLA%\logiche\" set LOGICHE=--add-data "%CARTELLA%\logiche;progetti\%PROGETTO%\logiche"
set "SUONI="
if exist "%CARTELLA%\suoni\" set SUONI=--add-data "%CARTELLA%\suoni;progetti\%PROGETTO%\suoni"

rem Ambiente separato: nell'exe finiscono solo le librerie del gioco
if not exist "%VENV%\Scripts\python.exe" "%PYTHON%" -m venv "%VENV%" || goto errore
"%VENV%\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check arcade==3.3.3 pyinstaller==6.22.3 || goto errore

"%VENV%\Scripts\python.exe" -m PyInstaller --onefile --windowed --noconfirm --log-level WARN ^
    --name "%PROGETTO%" --distpath output --workpath build\pyinstaller --specpath build ^
    --add-data "%CARTELLA%\settings.md;progetti\%PROGETTO%" ^
    --add-data "%CARTELLA%\livelli;progetti\%PROGETTO%\livelli" %LOGICHE% %SUONI% ^
    --add-data "%CARTELLA%\sprites\*.png;progetti\%PROGETTO%\sprites" ^
    --add-data "%CARTELLA%\images;progetti\%PROGETTO%\images" ^
    --add-data "%CARTELLA%\texture;progetti\%PROGETTO%\texture" ^
    game.py || goto errore

echo.
echo Creato: %CD%\output\%PROGETTO%.exe
if "%PAUSA%"=="si" pause
exit /b 0

:errore
echo.
echo Generazione non riuscita: controlla i messaggi qui sopra.
if "%PAUSA%"=="si" pause
exit /b 1
