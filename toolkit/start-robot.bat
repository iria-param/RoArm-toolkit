@echo off
cd /d "%~dp0"
set /p ip=Robot IP address (shown on the robot screen): 
set /p code=Choose an event code (example 4 digits): 
echo Opening the 3D planner connected to the REAL robot. Keep this window open.
python scripts\hub.py --arm %ip% --code %code% --open
pause
