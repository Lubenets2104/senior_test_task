@echo off
echo ========================================
echo Mini CRM - Git Setup Script
echo ========================================
echo.

cd /d L:\test_Task\mini_crm

echo Removing temporary files...
if exist init_git.bat del init_git.bat

echo.
echo Initializing git repository...
git init

echo.
echo Configuring git (if needed)...
git config user.email 2>nul || git config user.email "your-email@example.com"
git config user.name 2>nul || git config user.name "Your Name"

echo.
echo Adding all files...
git add .

echo.
echo Creating initial commit...
git commit -m "Initial commit: Mini CRM API - multi-tenant backend service"

echo.
echo ========================================
echo Done! Repository initialized.
echo.
echo Next steps:
echo 1. Create repository on GitHub
echo 2. Run these commands:
echo.
echo    git remote add origin https://github.com/YOUR_USERNAME/mini-crm.git
echo    git branch -M main  
echo    git push -u origin main
echo ========================================
pause
