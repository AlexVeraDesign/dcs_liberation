@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update_personal_liberation.ps1" %*
exit /b %errorlevel%
