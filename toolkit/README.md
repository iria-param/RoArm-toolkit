# RoArm toolkit

Move a Waveshare **RoArm-M2** robot arm with a 3D point-and-click planner, without hitting the table.
Works on Mac, Windows and Linux. Needs Python 3.8+ and nothing else.

## Get it
1. On the GitHub page press **Code > Download ZIP**, then open the `toolkit` folder.
2. Unzip it (double-click on a Mac; right-click > Extract All on Windows).
3. Install Python from python.org if you do not have it. On Windows, tick **Add Python to PATH**.

## Open a terminal in the folder
- **Mac:** open Terminal, type `cd ` (with a space), drag the unzipped folder into the window, press Return.
- **Windows:** you can skip this and double-click the `.bat` files.

## Use it
| Step | Mac | Windows |
|---|---|---|
| Practise, no robot | `sh start-practice.command` | `start-practice.bat` |
| Test the robot (moves up 2 cm) | `sh test-robot.command` | `test-robot.bat` |
| Planner on the real robot | `sh start-robot.command` | `start-robot.bat` |

The laptop must be on the same network as the robot.

## Make a movement
Tap the green area to add points (or pick a ready-made shape), press **Preview**, tick the points, press **Send**. **STOP** freezes the arm.

## Write your own code
    python3 examples/square.py                # simulator
    python3 examples/square.py 192.168.4.1    # use your robot's address

## Safety
- Clear half a metre around the arm. Cutting power makes it drop.
- Until an organiser calibrates the table, the gripper tip stays above shoulder height.
- Anyone on the robot's network can open the robot's own page, which has no protection.

Organisers: see `references/organiser-guide.md`.
