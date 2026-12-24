---
name: roarm-toolkit
description: Control a Waveshare RoArm-M2 robot arm over Wi-Fi safely - XYZ moves, trajectories, circles, pick and place, gripper, web control pad. Use whenever someone wants to move, program or build a game, demo or project with the RoArm or "the robot arm", even if they have never used it and do not mention this toolkit.
---

# RoArm toolkit

The people using this are often first-timers at an event. Help them build their idea
on top of `scripts/roarm.py`, which keeps the arm off the table. Explain in plain words
and get something moving in the simulator first.

## Start here
1. Ask what they want the arm to do, and which connection they have:
   - `sim` - no arm needed, use it for all development
   - `http://HUB_IP:8000` + event code - the normal way at an event
   - `192.168.4.1` - laptop joined to the arm's own Wi-Fi (organisers)
2. Write their program using the functions below, run it on `sim`, then on the arm
   while someone watches it with a hand near the STOP button or Ctrl+C.

## No-code route
For someone who does not want to program, point them to the 3D planner served by the hub
(`start-practice.bat` / `start-practice.command` to practise): tap to add waypoints,
Preview, tick points, Send. `arm.check(points)` tests a trajectory without moving.

## Coordinates (mm)
Origin is the shoulder joint, **not** the table, so the table has a negative z.
+x forward, +y left, +z up. Home is (310, 0, 235). The point being moved is the gripper tip.
Until an organiser calibrates the table, z cannot go below 0.

## Functions
```python
from roarm import connect, SafetyError
arm = connect("sim")                 # or hub URL with code="...", or arm IP
arm.position()                       # {'x','y','z','grip'}
arm.move(300, 0, 150, speed=60)      # straight line, mm/s (max 120)
arm.jog(dz=20)                       # relative
arm.path([(x,y,z), ...])             # trajectory
arm.circle((300,0,200), 60, "yz")    # "xy" flat, "xz"/"yz" upright
arm.pick_and_place((300,-100,20), (300,100,20))
arm.open(); arm.close(); arm.gripper(0.5)
arm.home(); arm.light(128); arm.stop()
```
Command line: `python scripts/roarm.py sim move 300 0 150`

## Safety rules (why they matter)
- Move the arm only through this library. Raw commands skip the floor check.
- Never send `T:0` or `T:210` from a program: both release the motors and the arm falls.
  A badly formed command is read by the arm as `T:0`.
- If a move is refused (`SafetyError`), change the path - add a higher waypoint.
  Do not edit `config.json` to get round it; limits belong to the organiser.
- A tool or pen held below the gripper needs `tool_drop_mm` set by an organiser.
- The floor check knows the table and listed keep-out boxes, not people or loose objects.
  Keep hands outside the reach of the arm (about half a metre).

## More
- Setting up the event, Wi-Fi and calibration: `references/organiser-guide.md`
- How the arm behaves underneath: `references/commands.md`
- Examples: `examples/`
