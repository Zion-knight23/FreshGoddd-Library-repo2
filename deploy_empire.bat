@echo off
setlocal EnableDelayedExpansion
chcp 65001 > nul

echo ======================================
echo   FRESH GOD EMPIRE -- AUTO DEPLOY
echo   GitHub: Zion-knight23
echo ======================================
echo.

set GITHUB_USER=Zion-knight23
set GIT_EMAIL=Zionknight442@gmail.com
set GIT_NAME=Fresh God

:: Check gh CLI is available
where gh >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: GitHub CLI ^(gh^) is not installed.
    echo Download it from: https://cli.github.com/
    pause
    exit /b 1
)

:: Check gh is authenticated
gh auth status >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Not logged into GitHub CLI.
    echo Run this first: gh auth login
    pause
    exit /b 1
)

echo GitHub CLI: OK
echo.

:: Plan folder to repo name mapping
set PLAN[1]=Plan-01-Autonomous-Income
set REPO[1]=freshgod-autonomous-income

set PLAN[2]=Plan-02-Trading-Intelligence
set REPO[2]=freshgod-oracle-report

set PLAN[3]=Plan-03-Personal-Brand
set REPO[3]=freshgod-brand

set PLAN[4]=Plan-04-Network-DealFlow
set REPO[4]=freshgod-network

set PLAN[5]=Plan-05-Financial-Systems
set REPO[5]=freshgod-wealth-systems

set PLAN[6]=Plan-06-Revenue-Organism
set REPO[6]=freshgod-revenue-organism

set PLAN[7]=Plan-07-Oracle-Protocol
set REPO[7]=freshgod-oracle-protocol

set PLAN[8]=Plan-08-Legacy-Signal
set REPO[8]=freshgod-legacy-signal

set PLAN[9]=Plan-09-Sovereign-Network
set REPO[9]=freshgod-sovereign-network

set PLAN[10]=Plan-10-Wealth-Stack
set REPO[10]=freshgod-wealth-stack

for /L %%i in (1,1,10) do (
    set PLAN_DIR=!PLAN[%%i]!
    set REPO_NAME=!REPO[%%i]!
    set WEBSITE_DIR=!PLAN_DIR!\RECIPE\website

    echo --------------------------------------
    echo Deploying: !PLAN_DIR!
    echo Repo:      %GITHUB_USER%/!REPO_NAME!
    echo.

    if not exist "!WEBSITE_DIR!\index.html" (
        echo SKIP: index.html not found in !WEBSITE_DIR!
        echo.
        goto :continue_%%i
    )

    pushd "!WEBSITE_DIR!"

    :: Init git if needed
    if not exist ".git" (
        git init
        git config user.email "%GIT_EMAIL%"
        git config user.name "%GIT_NAME%"
    )

    git add index.html
    git diff --cached --quiet
    if %errorlevel% neq 0 (
        git commit -m "Deploy: !REPO_NAME!"
    ) else (
        echo No changes to commit.
    )

    :: Create repo if it doesn't exist
    gh repo view "%GITHUB_USER%/!REPO_NAME!" >nul 2>&1
    if %errorlevel% neq 0 (
        echo Creating repo: %GITHUB_USER%/!REPO_NAME!
        gh repo create "%GITHUB_USER%/!REPO_NAME!" --public --source=. --remote=origin --push
    ) else (
        echo Repo exists -- pushing update...
        git remote set-url origin "https://github.com/%GITHUB_USER%/!REPO_NAME!.git" >nul 2>&1
        if %errorlevel% neq 0 (
            git remote add origin "https://github.com/%GITHUB_USER%/!REPO_NAME!.git"
        )
        git branch -M main
        git push -u origin main --force
    )

    :: Enable GitHub Pages
    gh api repos/%GITHUB_USER%/!REPO_NAME!/pages ^
        --method POST ^
        -f "source[branch]=main" ^
        -f "source[path]=/" ^
        --silent >nul 2>&1

    echo LIVE: https://%GITHUB_USER%.github.io/!REPO_NAME!/
    echo.

    popd

    :continue_%%i
)

echo ======================================
echo   ALL 10 SITES DEPLOYED
echo   https://%GITHUB_USER%.github.io/
echo ======================================
pause
