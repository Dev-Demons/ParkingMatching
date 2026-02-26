@echo off
echo ================================================================================
echo   PARKING QUOTE AGGREGATION - INSTALL
echo ================================================================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo         Download from https://www.python.org/downloads/
    pause
    exit /b 1
)
for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo [OK] Python %PYVER% found

:: Create .venv if it doesn't exist
if not exist ".venv\" (
    echo.
    echo [INFO] Creating virtual environment...
    python -m venv .venv
    echo [OK] Virtual environment created
) else (
    echo [OK] Virtual environment already exists
)

:: Activate
call .venv\Scripts\activate.bat

echo.
echo [INFO] Checking packages...
echo.

:: Check and install each package
call :check_install "beautifulsoup4" "beautifulsoup4==4.14.3"
call :check_install "lxml"           "lxml==6.0.2"
call :check_install "requests"       "requests==2.32.5"
call :check_install "rich"           "rich==14.3.3"
call :check_install "pytest"         "pytest==9.0.2"
call :check_install "pytest_cov"     "pytest-cov==7.0.0"

echo.
echo ================================================================================
echo   All done! To activate the environment, run:
echo     .venv\Scripts\activate
echo.
echo   To run the pipeline (from the folder containing parking_matching/):
echo     python -m main --airports JFK LGA --start 2026-02-26 --end 2026-02-27 --clear
echo.
echo   To run tests:
echo     python -m pytest tests/ -v
echo.
echo   To run dashboard:
echo     python -m dashboard
echo ================================================================================
echo.
pause
exit /b 0


:: ── Helper: check if package is installed, install if not ─────────────────────
:check_install
set PKG_IMPORT=%~1
set PKG_INSTALL=%~2

python -c "import %PKG_IMPORT%" >nul 2>&1
if errorlevel 1 (
    echo [ .. ] %PKG_INSTALL% not found - installing...
    pip install %PKG_INSTALL% --quiet
    echo [OK] %PKG_INSTALL% installed
) else (
    echo [OK] %PKG_IMPORT% already installed
)
exit /b 0
