@echo off
cd /d "%~dp0"
if "%~1"=="" (
 echo Drag your extracted sidec01 folder onto this file.
 pause
 exit /b 1
)
py encode.py "%~1"
pause
