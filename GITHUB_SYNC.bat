@echo off
setlocal EnableExtensions

cd /d "%~dp0"
set "GITHUB_USER_URL=https://github.com/website4uza"
set "DEFAULT_REPO=ai-plugin-builder"

:menu
cls
echo ============================================================
echo   GitHub Sync Tool (%GITHUB_USER_URL%)
echo ============================================================
echo   Workspace: %CD%
echo.
echo   [1] PULL - Download latest changes from GitHub (git pull)
echo   [2] PUSH - Stage, commit, and push changes to GitHub
echo   [3] LINK - First-time repository setup (init + link remote)
echo   [4] EXIT
echo.
set /p "CHOICE=Select an option [1-4]: "

if "%CHOICE%"=="1" goto :do_pull
if "%CHOICE%"=="2" goto :do_push
if "%CHOICE%"=="3" goto :do_link
if "%CHOICE%"=="4" goto :eof
echo Invalid selection.
timeout /t 2 >nul
goto :menu

:do_pull
echo.
if not exist ".git" (
    echo [ERROR] No .git repository found in this folder. Run [3] LINK first.
    pause
    goto :menu
)
echo Running: git pull
git pull
echo.
pause
goto :menu

:do_push
echo.
if not exist ".git" (
    echo [ERROR] No .git repository found in this folder. Run [3] LINK first.
    pause
    goto :menu
)
set "COMMIT_MSG="
set /p "COMMIT_MSG=Enter commit message [Update project files]: "
if "%COMMIT_MSG%"=="" set "COMMIT_MSG=Update project files"

echo.
echo Running: git add .
git add .
if errorlevel 1 (
    echo [ERROR] git add failed.
    pause
    goto :menu
)

echo Running: git commit -m "%COMMIT_MSG%"
git commit -m "%COMMIT_MSG%"

echo Running: git push
git push
echo.
pause
goto :menu

:do_link
echo.
set "REPO_NAME="
set /p "REPO_NAME=Enter GitHub repository name [%DEFAULT_REPO%]: "
if "%REPO_NAME%"=="" set "REPO_NAME=%DEFAULT_REPO%"
set "REMOTE_URL=%GITHUB_USER_URL%/%REPO_NAME%.git"

echo.
echo Linking workspace to %REMOTE_URL% ...
if not exist ".git" (
    git init
    if errorlevel 1 (
        echo [ERROR] git init failed.
        pause
        goto :menu
    )
)

git branch -M main

git remote get-url origin >nul 2>&1
if errorlevel 1 (
    git remote add origin "%REMOTE_URL%"
) else (
    git remote set-url origin "%REMOTE_URL%"
)

git add .
git commit -m "Initial commit"
git push -u origin main
echo.
pause
goto :menu
