@echo off
if "%~1"=="hidden" goto :main

echo CreateObject("WScript.Shell").Run "cmd /c " ^& chr(34) ^& "%~f0" ^& chr(34) ^& " hidden", 0, False > "%temp%\run_bot.vbs"
wscript "%temp%\run_bot.vbs"
del "%temp%\run_bot.vbs"
exit /b

:main
title GitHubUpdatesBot
if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
)
python github_updates_bot.py
