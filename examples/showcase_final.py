import time
import sys
import math
from parol6 import RobotClient
from parol6.hardware_profile import PROFILE

rbt = RobotClient()
# Home and Ready manually before playback. Home is not the Cartesian work pose.
preview_class = getattr(sys.modules.get(
    "waldo_commander.services.path_preview_client"), "PathPreviewClient", ())
if isinstance(rbt, preview_class):
    rbt.teleport(list(PROFILE.default_work_pose_deg))
else:
    status = rbt.status()
    if (status is None or not status.homed
            or len(status.speeds) != 6
            or any(not math.isfinite(v) or abs(v) > 0.01 for v in status.speeds)
            or len(status.angles) != 6
            or any(not math.isfinite(a) or abs(a-b) > 0.5
                   for a,b in zip(status.angles, PROFILE.default_work_pose_deg))
            or rbt.queue() != []):
        rbt.close()
        raise RuntimeError("Home, then Ready Cartesian; wait until stopped before playing.")

# Capture or record moves below this line.

rbt.move_j([26.31, 56.28, 0.00, 232.69, -231.92, 65.12], speed=1, accel=1)
rbt.move_j([-53.69, 56.28, 10.00, 143.19, -231.92, 100], speed=1, accel=1)
rbt.move_j([-53.69, 36.28, 80.00, 0.00, -31.92, -120.12], speed=1, accel=1)
rbt.move_j([0.00, 60.00, 0.00, 232.69, -254.25, 80.00], speed=1, accel=1)
# Return to Ready Cartesian
rbt.move_j(angles=[0, 30, 30, 53, -170, 30], speed=0.5, accel=0.5, r=0, wait=True)
