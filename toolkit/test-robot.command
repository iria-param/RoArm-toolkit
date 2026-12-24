#!/bin/sh
cd "$(dirname "$0")"
printf "Robot IP address (shown on the robot screen): "; read ip
echo "Step 1: reading the robot position. Nothing moves."
python3 scripts/roarm.py "$ip" position || exit 1
echo "Step 2: the arm will move UP 2 cm. Clear the area around it."
printf "Type YES to move: "; read ok
[ "$ok" = "YES" ] && python3 scripts/roarm.py "$ip" jog 0 0 20
