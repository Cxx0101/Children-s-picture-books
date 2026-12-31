@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" (
    set "PY=.venv\Scripts\python.exe"
) else (
    set "PY=python"
)
"%PY%" -c "import sys; sys.exit(sys.version_info < (3,10))" 2>nul
if errorlevel 1 (
    echo Python 3.10+ is required. See README.md.
    pause
    exit /b 1
)
"%PY%" -B -c "import sys; sys.path.insert(0,'mix/lib'); import numpy" 2>nul
if errorlevel 1 (
    echo Please install dependencies as described in README.md.
    pause
    exit /b 1
)
"%PY%" -B -X utf8 voicebox\studio.py --open
if errorlevel 1 pause
