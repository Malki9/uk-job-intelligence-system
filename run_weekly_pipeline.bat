
@echo off
setlocal

REM ==========================================
REM PROJECT CONFIGURATION
REM ==========================================

set "PROJECT_DIR=C:\Users\Malki Gunathilake\Projects\uk-job-intelligence-system"

set "PYTHON_EXE=%PROJECT_DIR%\.venv\Scripts\python.exe"

set "PYTHONPATH=%PROJECT_DIR%\src"

set "LOG_FILE=%PROJECT_DIR%\logs\weekly_pipeline.log"

REM ==========================================
REM PREPARE ENVIRONMENT
REM ==========================================

cd /d "%PROJECT_DIR%"

if not exist "%PROJECT_DIR%\logs" mkdir "%PROJECT_DIR%\logs"

if not exist "%PYTHON_EXE%" (
    echo Python environment not found.
    exit /b 1
)

REM ==========================================
REM PIPELINE ARGUMENTS
REM ==========================================

REM Default execution is the complete weekly pipeline.
REM Passing --help allows a safe launcher test.

if "%~1"=="" (
    set "PIPELINE_ARGS=--full"
) else (
    set "PIPELINE_ARGS=%*"
)

REM ==========================================
REM EXECUTE PIPELINE
REM ==========================================

echo. >> "%LOG_FILE%"
echo ========================================== >> "%LOG_FILE%"
echo [%DATE% %TIME%] WEEKLY PIPELINE STARTED >> "%LOG_FILE%"
echo ========================================== >> "%LOG_FILE%"

"%PYTHON_EXE%" -m job_intelligence.pipeline.weekly_pipeline %PIPELINE_ARGS% >> "%LOG_FILE%" 2>&1

set "EXIT_CODE=%ERRORLEVEL%"

echo. >> "%LOG_FILE%"
echo [%DATE% %TIME%] PIPELINE EXIT CODE: %EXIT_CODE% >> "%LOG_FILE%"
echo ========================================== >> "%LOG_FILE%"

exit /b %EXIT_CODE%
