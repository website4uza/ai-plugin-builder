@echo off
setlocal EnableExtensions EnableDelayedExpansion

cd /d "%~dp0"
title AI Plugin ^& App Builder Launcher

echo ============================================================
echo   AI Plugin ^& App Builder - Local Offline + Free Cloud
echo ============================================================
echo.

REM --- Locate Python if needed for setup or fallback ---
set "PYTHON_CMD="
where python >nul 2>&1
if %ERRORLEVEL%==0 (
    set "PYTHON_CMD=python"
) else if exist "%APPDATA%\uv\python\cpython-3.13.17-windows-x86_64-none\python.exe" (
    set "PYTHON_CMD="%APPDATA%\uv\python\cpython-3.13.17-windows-x86_64-none\python.exe""
) else if exist "%~dp0.venv\Scripts\python.exe" (
    set "PYTHON_CMD="%~dp0.venv\Scripts\python.exe""
) else (
    where py >nul 2>&1
    if %ERRORLEVEL%==0 set "PYTHON_CMD=py -3"
)

REM --- Find KoboldCpp executable ---
set "KOBOLD_EXE="
if exist "koboldcpp-oldpc.exe" (
    set "KOBOLD_EXE=koboldcpp-oldpc.exe"
) else if exist "koboldcpp-nocuda.exe" (
    set "KOBOLD_EXE=koboldcpp-nocuda.exe"
)

REM --- Find GGUF model inside models\ ---
set "GGUF_MODEL="
if exist "models\*.gguf" (
    for %%F in ("models\*.gguf") do (
        set "GGUF_MODEL=%%~fF"
        goto :found_model
    )
)
:found_model

REM --- Run one-click offline setup if either component is missing ---
if "%KOBOLD_EXE%"=="" goto :run_setup
if "%GGUF_MODEL%"=="" goto :run_setup
goto :launch_kobold

:run_setup
echo [Setup] KoboldCpp executable or GGUF model is missing.
if "%PYTHON_CMD%"=="" (
    echo [ERROR] Python 3 was not found in PATH to run setup_offline_engine.py.
    echo         Please install Python 3 or add it to PATH, or run setup manually.
    pause
    exit /b 1
)
echo [Setup] Running setup_offline_engine.py...
%PYTHON_CMD% setup_offline_engine.py
if errorlevel 1 (
    echo [ERROR] setup_offline_engine.py failed. You can still use Google AI Studio Cloud mode.
    pause
    goto :launch_gui
)

if exist "koboldcpp-oldpc.exe" (
    set "KOBOLD_EXE=koboldcpp-oldpc.exe"
) else if exist "koboldcpp-nocuda.exe" (
    set "KOBOLD_EXE=koboldcpp-nocuda.exe"
)
if exist "models\*.gguf" (
    for %%F in ("models\*.gguf") do (
        set "GGUF_MODEL=%%~fF"
        goto :launch_kobold
    )
)

:launch_kobold
if not "%KOBOLD_EXE%"=="" if not "%GGUF_MODEL%"=="" (
    netstat -ano | findstr ":5001 " | findstr "LISTENING" >nul 2>&1
    if errorlevel 1 (
        echo [Engine] Starting %KOBOLD_EXE% on port 5001 ^(Vulkan, 20 GPU layers, 4096 ctx^)...
        start "KoboldCpp Local Server" /min "%~dp0%KOBOLD_EXE%" --model "%GGUF_MODEL%" --usevulkan --gpulayers 20 --contextsize 4096 --port 5001 --skiplauncher
        timeout /t 2 /nobreak >nul
    ) else (
        echo [Engine] Port 5001 is already active. Reusing running KoboldCpp server.
    )
) else (
    echo [Warning] Local engine files missing; launching GUI in Cloud/manual mode.
)

:launch_gui
if exist "dist\AIPluginBuilder\AIPluginBuilder.exe" (
    echo [GUI] Launching standalone AIPluginBuilder.exe...
    start "" "%~dp0dist\AIPluginBuilder\AIPluginBuilder.exe"
    exit /b 0
)

echo [GUI] Standalone .exe not found; falling back to ai_plugin_builder.py...
where pythonw >nul 2>&1
if %ERRORLEVEL%==0 (
    start "" pythonw "%~dp0ai_plugin_builder.py"
    exit /b 0
)
if exist "%APPDATA%\uv\python\cpython-3.13.17-windows-x86_64-none\pythonw.exe" (
    start "" "%APPDATA%\uv\python\cpython-3.13.17-windows-x86_64-none\pythonw.exe" "%~dp0ai_plugin_builder.py"
    exit /b 0
)
if exist "%~dp0.venv\Scripts\pythonw.exe" (
    start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0ai_plugin_builder.py"
    exit /b 0
)
if not "%PYTHON_CMD%"=="" (
    start "" %PYTHON_CMD% "%~dp0ai_plugin_builder.py"
    exit /b 0
)

echo [ERROR] Neither AIPluginBuilder.exe nor Python was found.
pause
exit /b 1
