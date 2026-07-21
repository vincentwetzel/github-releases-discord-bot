@echo off
if "%~1"=="hidden" goto :main

echo CreateObject("WScript.Shell").Run "cmd /c " ^& chr(34) ^& "%~f0" ^& chr(34) ^& " hidden", 0, False > "%temp%\run_bot.vbs"
wscript "%temp%\run_bot.vbs"
del "%temp%\run_bot.vbs"
exit /b

:main
title GitHubReleasesDiscordBot

rem Stop any bot instance left over from a previous start before launching.
taskkill /FI "WINDOWTITLE eq GitHubReleasesDiscordBot*" /F /T >nul 2>&1

rem Also stop detached/orphaned Python processes started with github_releases_discord_bot.py.
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'github_releases_discord_bot\.py' -and $_.ProcessId -ne $PID } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }" >nul 2>&1

if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
)
python github_releases_discord_bot.py
