"""Compiled URDF FK and geometric Jacobian for the portable runtime.

Same chain, axes and tool transform; no changes to IK solver or motion limits.
"""
import math
from types import FunctionType

import numpy as np
from numba import njit
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares as _scipy_least_squares


@njit(cache=True)
def _chain_kinematics(q, origins, axes, kinds, tool):
    transform = np.eye(4)
    index = 0
    joint_axes = np.zeros((len(q), 3))
    joint_origins = np.zeros((len(q), 3))
    joint_kinds = np.zeros(len(q), dtype=np.int64)
    for i in range(len(kinds)):
        transform = transform @ origins[i]
        kind = kinds[i]
        if kind == 0:
            continue
        joint_axes[index] = transform[:3, :3] @ axes[i]
        joint_origins[index] = transform[:3, 3]
        joint_kinds[index] = kind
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
    tip = transform @ tool
    jacobian = np.zeros((6, len(q)))
    for j in range(len(q)):
        if joint_kinds[j] == 1:
            jacobian[:3, j] = np.cross(joint_axes[j], tip[:3, 3] - joint_origins[j])
            jacobian[3:, j] = joint_axes[j]
        elif joint_kinds[j] == 2:
            jacobian[:3, j] = joint_axes[j]
    return tip, jacobian


def _kinematics(self, q):
    q = np.asarray(q, dtype=float)
    if q.shape != (len(self._actuated),):
        raise ValueError(f"expected {len(self._actuated)} joint positions")
    cached = getattr(self, "_portable_chain", None)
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
        self._portable_chain = cached
    # The tool is intentionally not cached: select_tool/set_tcp_offset can
    # change it between commands in the same program.
    return _chain_kinematics(q, cached[1], cached[2], cached[3], self._tool)


def _transform(self, q):
    return _kinematics(self, q)[0]


def _jacob0(self, q):
    return _kinematics(self, q)[1]


def _error_jacobian(solver, q, target):
    """Derivative of the portable solver's existing weighted pose residual."""
    actual, jac = _kinematics(solver.robot, q)
    phi = Rotation.from_matrix(target[:3, :3].T @ actual[:3, :3]).as_rotvec()
    x, y, z = phi
    skew = np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])
    theta2 = float(phi @ phi)
    if theta2 < 1e-8:
        coefficient = 1/12 + theta2/720
    else:
        theta = math.sqrt(theta2)
        coefficient = (1 - .5*theta/math.tan(.5*theta)) / theta2
    inverse_left = np.eye(3) - .5*skew + coefficient*(skew @ skew)
    jac[3:] = inverse_left @ target[:3, :3].T @ jac[3:]
    return jac * solver._weights[:, None]


def _least_squares(fun, *args, **kwargs):
    # Keep the upstream bounded solver, tolerances, restarts and acceptance.
    # Only replace numerical differentiation of its known residual.
    from pinokin import IKSolver
    owner = getattr(fun, '__self__', None)
    if isinstance(owner, IKSolver) and getattr(fun, '__name__', '') == '_error':
        kwargs.setdefault('jac', lambda q, target: _error_jacobian(owner, q, target))
    return _scipy_least_squares(fun, *args, **kwargs)


def enable() -> bool:
    """Accelerate only the portable class; native Pinokin remains untouched."""
    from pinokin import Robot
    original = getattr(Robot, "_transform", None)
    if not isinstance(original, FunctionType) or not hasattr(Robot, "_load"):
        return False
    if not hasattr(Robot, "_parol6_original_transform"):
        Robot._parol6_original_transform = Robot._transform
        Robot._parol6_original_jacob0 = Robot.jacob0
    Robot._transform = _transform
    Robot.jacob0 = _jacob0
    import pinokin._core as core
    core.least_squares = _least_squares
    return True
