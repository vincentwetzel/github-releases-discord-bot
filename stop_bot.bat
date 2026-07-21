@echo off
if "%~1"=="hidden" goto :main

echo CreateObject("WScript.Shell").Run "cmd /c " ^& chr(34) ^& "%~f0" ^& chr(34) ^& " hidden", 0, False > "%temp%\stop_bot.vbs"
wscript "%temp%\stop_bot.vbs"
del "%temp%\stop_bot.vbs"
exit /b

:main
taskkill /FI "WINDOWTITLE eq GitHubReleasesDiscordBot*" /F /T
