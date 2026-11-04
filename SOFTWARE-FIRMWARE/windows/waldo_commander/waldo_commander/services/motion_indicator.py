"""Pure state selection for the home / Cartesian-ready UI indicator."""

from __future__ import annotations

import math
import time
from enum import Enum
from typing import Sequence


class MotionIndicatorState(Enum):
    POSITION_UNKNOWN = "Position Unknown"
    HOMED = "Homed"
    READY = "Ready"
    EXECUTING_PROGRAM = "Executing program"


STATUS_FRESHNESS_LIMIT_S = 1.5
READY_JOINT_TOLERANCE_DEG = 1.0
STOPPED_SPEED_LIMIT_DEG_S = 0.5


def derive_motion_indicator_state(
    *,
    available: bool,
    homed: bool,
    last_status_time: float,
    program_executing: bool,
    action_executing: bool,
    joint_angles_deg: Sequence[float],
    joint_speeds_deg_s: Sequence[float],
    ready_pose_deg: Sequence[float],
    now: float | None = None,
) -> MotionIndicatorState:
    """Derive a visible state from fresh connection, reference, and motion data.

    ``Ready`` means the robot is stationary at its configured Cartesian-ready
    joint pose. A known but different pose remains ``Homed``. Missing, stale,
    or invalid status always takes precedence over execution and ready state.
    """
    current_time = time.time() if now is None else now
    if (
        not available
        or not homed
        or not math.isfinite(current_time)
        or not math.isfinite(last_status_time)
        or last_status_time <= 0.0
        or current_time - last_status_time > STATUS_FRESHNESS_LIMIT_S
    ):
        return MotionIndicatorState.POSITION_UNKNOWN

    joint_count = len(ready_pose_deg)
    if (
        joint_count == 0
        or len(joint_angles_deg) < joint_count
        or len(joint_speeds_deg_s) < joint_count
    ):
        return MotionIndicatorState.POSITION_UNKNOWN

    for index in range(joint_count):
        angle = float(joint_angles_deg[index])
        speed = float(joint_speeds_deg_s[index])
        target = float(ready_pose_deg[index])
        if (
            not math.isfinite(angle)
            or not math.isfinite(speed)
            or not math.isfinite(target)
        ):
            return MotionIndicatorState.POSITION_UNKNOWN

    if program_executing:
        return MotionIndicatorState.EXECUTING_PROGRAM

    if action_executing:
        return MotionIndicatorState.HOMED

    for speed in joint_speeds_deg_s[:joint_count]:
        if abs(float(speed)) > STOPPED_SPEED_LIMIT_DEG_S:
            return MotionIndicatorState.HOMED

    for index in range(joint_count):
        if (
            abs(float(joint_angles_deg[index]) - float(ready_pose_deg[index]))
            > READY_JOINT_TOLERANCE_DEG
        ):
            return MotionIndicatorState.HOMED

    return MotionIndicatorState.READY
