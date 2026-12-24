import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from roarm import connect

arm = connect(sys.argv[1] if len(sys.argv) > 1 else "sim", os.environ.get("ROARM_CODE", ""))
z = 150
arm.move(280, -60, z)
print(arm.path([(340, -60, z), (340, 60, z), (280, 60, z), (280, -60, z)], speed=50))
arm.home()
