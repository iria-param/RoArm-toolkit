@echo off
cd /d "%~dp0"
set /p ip=Robot IP address (shown on the robot screen): 
echo Step 1: reading the robot position. Nothing moves.
python scripts\roarm.py %ip% position
if errorlevel 1 goto end
echo Step 2: the arm will move UP 2 cm. Clear the area around it.
set /p ok=Type YES to move: 
if /i not "%ok%"=="YES" goto end
python scripts\roarm.py %ip% jog 0 0 20
:end
pause
