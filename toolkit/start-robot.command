#!/bin/sh
cd "$(dirname "$0")"
printf "Robot IP address (shown on the robot screen): "; read ip
printf "Choose an event code (example 4 digits): "; read code
echo "Opening the 3D planner connected to the REAL robot. Keep this window open."
python3 scripts/hub.py --arm "$ip" --code "$code" --open
