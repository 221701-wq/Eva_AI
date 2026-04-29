@echo off
title Eva AI - One-Click Setup
color 0A
echo.
echo  ========================================================
echo     Eva AI - JARVIS-like Personal AI Assistant
echo     One-Click Windows Setup
echo  ========================================================
echo.

:: -----------------------------------------------
:: Step 0: Check Python Installation
:: -----------------------------------------------
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python is not installed or not in PATH.
    echo.
    echo  Please download Python 3.10+ from:
    echo    https://www.python.org/downloads/
    echo.
    echo  IMPORTANT: Check "Add Python to PATH" during installation!
    echo.
    pause
    exit /b 1
)

for /f "tokens=2 delims= " %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo  [OK] Found Python %PYVER%

:: -----------------------------------------------
:: Step 1: Create Virtual Environment
:: -----------------------------------------------
echo.
echo  [1/6] Creating virtual environment...
if not exist "venv" (
    python -m venv venv
    if errorlevel 1 (
        echo  [ERROR] Failed to create virtual environment.
        echo  Try: python -m pip install virtualenv
        pause
        exit /b 1
    )
)
call venv\Scripts\activate.bat
echo  [OK] Virtual environment activated.

:: -----------------------------------------------
:: Step 2: Upgrade pip
:: -----------------------------------------------
echo.
echo  [2/6] Upgrading pip...
python -m pip install --upgrade pip >nul 2>&1
echo  [OK] pip upgraded.

:: -----------------------------------------------
:: Step 3: Install Core Dependencies (with retry)
:: -----------------------------------------------
echo.
echo  [3/6] Installing dependencies (this may take a few minutes)...
echo.

:: Install in groups to handle failures gracefully
echo  Installing core packages...
pip install sounddevice numpy scipy colorama requests python-dotenv schedule psutil pyperclip >nul 2>&1
if errorlevel 1 (
    echo  [WARNING] Some core packages failed. Retrying individually...
    for %%p in (sounddevice numpy scipy colorama requests python-dotenv schedule psutil pyperclip) do (
        pip install %%p >nul 2>&1 || echo  [SKIP] %%p failed
    )
)
echo  [OK] Core packages installed.

echo  Installing voice packages...
pip install vosk faster-whisper pyttsx3 >nul 2>&1
if errorlevel 1 (
    echo  [WARNING] Some voice packages failed. Retrying individually...
    pip install vosk >nul 2>&1 || echo  [SKIP] vosk - wake word detection will use fallback
    pip install faster-whisper >nul 2>&1 || echo  [SKIP] faster-whisper - voice input will be disabled
    pip install pyttsx3 >nul 2>&1 || echo  [SKIP] pyttsx3 - text-to-speech will be disabled
)
echo  [OK] Voice packages done.

echo  Installing API packages...
pip install openai huggingface-hub >nul 2>&1
if errorlevel 1 (
    echo  [WARNING] API packages had issues. Retrying...
    pip install openai >nul 2>&1 || echo  [SKIP] openai
    pip install huggingface-hub >nul 2>&1 || echo  [SKIP] huggingface-hub
)
echo  [OK] API packages done.

echo  Installing browser automation...
pip install selenium webdriver-manager >nul 2>&1
if errorlevel 1 (
    echo  [WARNING] Browser automation packages failed.
    echo  Browser features will be limited.
    pip install selenium >nul 2>&1 || echo  [SKIP] selenium
    pip install webdriver-manager >nul 2>&1 || echo  [SKIP] webdriver-manager
)
echo  [OK] Browser packages done.

echo  Installing local LLM support (optional)...
pip install llama-cpp-python >nul 2>&1
if errorlevel 1 (
    echo  [INFO] llama-cpp-python failed to install.
    echo  This is optional - Eva will use cloud APIs instead.
    echo  To install manually later:
    echo    pip install llama-cpp-python --prefer-binary
)
echo  [OK] LLM packages done.

:: -----------------------------------------------
:: Step 4: Create Directory Structure
:: -----------------------------------------------
echo.
echo  [4/6] Creating directory structure...
if not exist "models" mkdir models
if not exist "models\whisper" mkdir models\whisper
if not exist "logs" mkdir logs
if not exist "data" mkdir data
if not exist "data\memory" mkdir data\memory
if not exist "data\tasks" mkdir data\tasks
if not exist "data\plugins" mkdir data\plugins
if not exist "data\reports" mkdir data\reports
echo  [OK] Directories created.

:: -----------------------------------------------
:: Step 5: Download AI Models
:: -----------------------------------------------
echo.
echo  [5/6] Downloading AI models...
echo  (This may take a few minutes depending on your internet speed)
echo.
python -c "from utils.model_downloader import download_all_models; download_all_models()"
if errorlevel 1 (
    echo.
    echo  [WARNING] Some models failed to download.
    echo  Eva will attempt to download them on first run.
    echo  If downloads keep failing, check your internet connection.
    echo.
    echo  You can retry later with:
    echo    python -c "from utils.model_downloader import download_all_models; download_all_models()"
)

:: -----------------------------------------------
:: Step 6: Create Run Scripts
:: -----------------------------------------------
echo.
echo  [6/6] Creating launcher scripts...

:: Create run.bat
(
echo @echo off
echo title Eva AI - Your Personal Assistant
echo call venv\Scripts\activate.bat 2^>nul
echo python eva.py %%*
echo pause
) > run.bat

:: Create run_background.bat (minimized)
(
echo @echo off
echo title Eva AI - Background Mode
echo call venv\Scripts\activate.bat 2^>nul
echo start /min python eva.py
) > run_background.bat

echo  [OK] Launcher scripts created.

:: -----------------------------------------------
:: Setup Complete!
:: -----------------------------------------------
echo.
echo  ========================================================
echo     Setup Complete!
echo  ========================================================
echo.
echo  To start Eva:
echo    - Double-click "run.bat" for normal mode
echo    - Double-click "run_background.bat" for background mode
echo    - Or run: python eva.py
echo.
echo  First Run Tips:
echo    - Eva will ask for API keys (optional but recommended)
echo    - Say "Eva" to activate voice commands
echo    - Type "help" for available commands
echo    - Whisper model will download on first voice use (~150MB)
echo.
echo  API Keys (add after starting Eva):
echo    - HuggingFace: https://huggingface.co/settings/tokens
echo    - Groq:        https://console.groq.com/keys
echo    - NVIDIA NIM:  https://build.nvidia.com/
echo    - OpenRouter:  https://openrouter.ai/keys
echo.
pause
