@echo off
chcp 65001 >nul
cd /d "%~dp0"
python "%~dp0src\project_tool.py" %*
set "EXIT_CODE=%ERRORLEVEL%"
if "%~1"=="" (
    echo.
    pause
) else if not "%EXIT_CODE%"=="0" (
    echo.
    pause
)
exit /b %EXIT_CODE%
