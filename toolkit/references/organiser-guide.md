# Organiser guide

Needs one laptop with Python 3.8+. Nothing else to install. On a Mac, type `python3` wherever this guide says `python`.

## Network
Recommended: the hub laptop joins the **arm's Wi-Fi**, and participants reach the
laptop over a second connection (Ethernet or a second Wi-Fi adapter to the event router).
Participants then cannot talk to the arm directly.

| Card | Name | Password |
|---|---|---|
| Arm Wi-Fi (organisers only) | [Arm Wi-Fi name] | [password] |
| Event Wi-Fi (participants) | [Event Wi-Fi name] | [password] |
| Control pad | http://[hub IP]:8000 | event code [code] |

Factory settings are Wi-Fi `RoArm-M2`, password `12345678`, arm address `192.168.4.1`.
Some units show a different name on the OLED screen; trust the screen. Change the
password before the event, because anyone on the arm's Wi-Fi can open its own control
page, which has **no** table protection.

If there is only one network, participants can join the arm's Wi-Fi and open the hub
page there. It works, but relies on them not opening 192.168.4.1.

## Set-up, in order
1. Clamp the arm to the table edge. Clear a 55 cm radius. Power on; it moves to its start pose by itself, so stand clear.
2. Join the arm's Wi-Fi.
3. Calibrate (two hands: one holds the arm): `python scripts/roarm.py 192.168.4.1 calibrate`
4. Check: `python scripts/roarm.py 192.168.4.1 jog 0 0 -20` repeatedly and confirm the tip stops about 3 cm above the table.
5. Start the hub: `python scripts/hub.py --arm 192.168.4.1 --code [code]`
6. Allow Python through the laptop firewall if the page does not open for others.

Re-calibrate whenever the arm is re-clamped or moved.

## config.json
| Key | Meaning |
|---|---|
| table_z | measured table height (set by calibrate); null keeps the tip above z=0 |
| clearance_mm | gap kept above the table |
| tool_drop_mm | how far a held pen or tool hangs below the tip |
| radius_min / radius_max | closest and farthest reach from the base |
| base_angle_deg | how far the arm may swing |
| keep_out | boxes to avoid: `{"name":"laptop","x":[200,400],"y":[150,300],"z":[-200,100]}` |
| default_speed / max_speed | mm/s (a slow Wi-Fi link makes real speed lower) |

Restart the hub after editing.

## Stopping
- **STOP** button or Ctrl+C: arm freezes and stays powered. Use this.
- Power off: arm goes limp and drops. Only for a real emergency.

## Before opening to participants
Test on the real arm, slowly: position, jog each direction, a circle, gripper open and
close, preview and send from the 3D planner, STOP during a long move, and a low move that should be refused.
