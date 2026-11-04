"""Accelerate portable FK only inside disposable preview workers.

The planner, IK solver, numerical Jacobian and all motion limits stay intact.
URDF chain transforms are compiled with Numba instead of constructing SciPy
Rotation objects for every joint of every solver evaluation. Native Pinokin
does not need this adapter. No controller process installs it.
"""

import math
from types import FunctionType

import numpy as np
from numba import njit


@njit(cache=True)
def _chain_transform(q, origins, axes, kinds, tool):
    transform = np.eye(4)
    index = 0
    for i in range(len(kinds)):
        transform = transform @ origins[i]
        kind = kinds[i]
        if kind == 0:
            continue
        motion = np.eye(4)
        x, y, z = axes[i]
        if kind == 1:
            angle = q[index]
            c, s = math.cos(angle), math.sin(angle)
            d = 1.0 - c
            motion[0, 0] = c + x*x*d
            motion[0, 1] = x*y*d - z*s
            motion[0, 2] = x*z*d + y*s
            motion[1, 0] = y*x*d + z*s
            motion[1, 1] = c + y*y*d
            motion[1, 2] = y*z*d - x*s
            motion[2, 0] = z*x*d - y*s
            motion[2, 1] = z*y*d + x*s
            motion[2, 2] = c + z*z*d
        elif kind == 2:
            motion[:3, 3] = axes[i] * q[index]
        # kind 3 is the portable implementation's zero-axis rotation: identity.
        transform = transform @ motion
        index += 1
    return transform @ tool


def _transform(self, q):
    q = np.asarray(q, dtype=float)
    if q.shape != (len(self._actuated),):
        raise ValueError(f"expected {len(self._actuated)} joint positions")
    cached = getattr(self, "_preview_chain", None)
    if cached is None or cached[0] is not self._chain:
        origins, axes, kinds = [], [], []
        for joint in self._chain:
            origins.append(joint.origin)
            axis = joint.axis.copy()
            kind = 0
            if joint.kind in {"revolute", "continuous"}:
                length = np.linalg.norm(axis)
                kind = 1 if length else 3
                if length:
                    axis /= length
            elif joint.kind == "prismatic":
                kind = 2
            axes.append(axis)
            kinds.append(kind)
        cached = (
            self._chain,
            np.asarray(origins, dtype=float).reshape(-1, 4, 4),
            np.asarray(axes, dtype=float).reshape(-1, 3),
            np.asarray(kinds, dtype=np.int64),
        )
        self._preview_chain = cached
    # The tool is intentionally not cached: select_tool/set_tcp_offset can
    # change it between commands in the same program.
    return _chain_transform(q, cached[1], cached[2], cached[3], self._tool)


def enable() -> bool:
    """Install on the portable Python class; return False for native Pinokin."""
    from pinokin import Robot

    original = getattr(Robot, "_transform", None)
    if not isinstance(original, FunctionType) or not hasattr(Robot, "_load"):
        return False
    Robot._transform = _transform
    return True
