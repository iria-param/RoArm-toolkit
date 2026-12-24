# How the arm behaves (RoArm-M2 firmware, waveshareteam/roarm_m2)

HTTP: `GET http://ARM_IP/js?json={...}`. One request at a time.

| T | Meaning | Used by toolkit |
|---|---|---|
| 105 | position feedback: x, y, z, t (gripper), joint angles, loads | yes |
| 1041 | jump straight to x, y, z, t at full speed | yes, in 3 mm steps |
| 106 | gripper angle in radians (about 1.6 open, 3.14 closed) | yes |
| 114 | LED 0-255 | yes |
| 210 | torque lock on/off (off = arm falls) | calibrate only |
| 104 | smooth blocking move; cannot be interrupted | no |
| 100 | firmware home, joint by joint | no |
| 102 / 122 | joint moves; the tip can dip on the way | no |
| 0 | "emergency stop": releases all motors for 10 s | never |

Geometry: upper arm 236.82 mm (30 mm offset), forearm to tip 280.15 mm, origin at the
shoulder joint. The toolkit uses the firmware's own inverse-kinematics formulas.

This is for the M2-S / M2-Pro. The RoArm-M3 has extra wrist joints and different
geometry, so do not use this toolkit on it.
