import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from roarm import connect

arm = connect(sys.argv[1] if len(sys.argv) > 1 else "sim", os.environ.get("ROARM_CODE", ""))
# z=20 is safe before calibration; lower it to suit your object afterwards
print(arm.pick_and_place(pick=(300, -100, 20), place=(300, 100, 20)))
arm.home()
