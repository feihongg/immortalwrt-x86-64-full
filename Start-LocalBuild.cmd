@echo off
wsl.exe -d ImmortalWrtBuild -u root --cd "%~dp0." -- /bin/bash ./run-local-root.sh
echo.
echo Local build exited with code %errorlevel%.
pause
