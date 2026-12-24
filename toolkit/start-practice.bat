@echo off
cd /d "%~dp0"
python scripts\hub.py --arm sim --code 1234 --open
pause
