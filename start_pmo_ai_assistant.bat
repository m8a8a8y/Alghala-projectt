@echo off
setlocal
set "ROOT=%~dp0"
set "PYTHON_EXE=C:\Users\m8a8a\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

if not exist "%PYTHON_EXE%" (
  echo Bundled Python runtime was not found:
  echo %PYTHON_EXE%
  exit /b 1
)

cd /d "%ROOT%"
"%PYTHON_EXE%" -m app.server
