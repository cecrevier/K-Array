@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "ka_python=.venv\Scripts\python.exe"

if not exist "%ka_python%" (
    where.exe py >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv || goto :failed
    ) else (
        py -m venv .venv || goto :failed
    )
)

"%ka_python%" -c "import serial, tkinter" >nul 2>nul
if errorlevel 1 (
    "%ka_python%" -m pip install . || goto :failed
)

"%ka_python%" -m ka_studio
if errorlevel 1 goto :failed
popd
exit /b 0

:failed
echo Could not start KA-DSP Manager. Check that Python 3.9 or later and Tk are installed.
pause
popd
exit /b 1
