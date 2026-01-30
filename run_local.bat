@echo off
echo ========================================
echo Secure Redaction System - Starting...
echo ========================================
echo.

REM Check if virtual environment exists
if not exist venv (
    echo ERROR: Virtual environment not found!
    echo Please run 'setup_env.bat' first to set up the environment.
    pause
    exit /b 1
)

REM Activate virtual environment
echo [1/4] Activating virtual environment...
call venv\Scripts\activate.bat

REM Load environment variables from .env file
echo [2/4] Loading environment variables...
if exist .env (
    echo Environment variables will be loaded by python-dotenv
) else (
    echo WARNING: .env file not found. Using default values.
)

REM Clean up retrieved storage (ephemeral)
echo [3/4] Cleaning up retrieved storage...
if exist retrieved_storage (
    rmdir /s /q retrieved_storage 2>nul
)
mkdir retrieved_storage 2>nul
for /L %%i in (1,1,5) do (
    mkdir retrieved_storage\case_%%i 2>nul
)

REM Start MCP Server in background
echo [4/4] Starting MCP Server...
start "MCP Server" cmd /k "call venv\Scripts\activate.bat && python mcp\server\server.py"

REM Wait a moment for server to start
timeout /t 3 /nobreak >nul

REM Start Electron Client
echo Starting Electron Client...
cd mcp\client
call npm start
cd ..\..

REM Cleanup on exit
echo.
echo Application stopped. Press any key to exit...
pause >nul
