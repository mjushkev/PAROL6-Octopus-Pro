"""Limit-button -> status -> next joint move, without hardware motion."""
import msgspec
import numpy as np
import pytest

from parol6.config import LIMITS, deg_to_steps_scalar, steps_to_deg_scalar
from parol6.protocol.wire import MoveJCmd


@pytest.mark.parametrize('axis', range(6))
@pytest.mark.parametrize('side', range(2))
def test_limit_feedback_can_be_held_while_another_joint_moves(axis, side):
    limits = LIMITS.joint.position.deg
    angles = np.mean(limits, axis=1).tolist()
    bound = float(limits[axis, side])
    boundary_steps = deg_to_steps_scalar(bound, axis)
    angles[axis] = steps_to_deg_scalar(boundary_steps, axis)
    original = angles.copy()
    cmd = MoveJCmd(angles=angles, speed=.5)
    assert angles == original  # do not mutate caller's captured points
    assert deg_to_steps_scalar(cmd.angles[axis], axis) == boundary_steps
    assert limits[axis, 0] <= cmd.angles[axis] <= limits[axis, 1]
    # Construction and server-side decoding use the same normalization.
    decoded = msgspec.msgpack.decode(msgspec.msgpack.encode(cmd), type=MoveJCmd)
    assert decoded.angles == cmd.angles


@pytest.mark.parametrize('axis', range(6))
@pytest.mark.parametrize('side', range(2))
def test_limit_roundoff_and_real_overtravel_are_distinguished(axis, side):
    limits = LIMITS.joint.position.deg
    angles = np.mean(limits, axis=1).tolist()
    bound = float(limits[axis, side])
    direction = -1 if side == 0 else 1
    angles[axis] = np.nextafter(bound, direction * np.inf)
    assert MoveJCmd(angles=angles, speed=.5).angles[axis] == bound
    steps = deg_to_steps_scalar(bound, axis)
    angles[axis] = steps_to_deg_scalar(steps + direction, axis)
    with pytest.raises(ValueError, match='out of range'):
        MoveJCmd(angles=angles, speed=.5)


@pytest.mark.parametrize('value', [np.nan, np.inf, -np.inf])
def test_nonfinite_targets_still_rejected(value):
    angles = np.mean(LIMITS.joint.position.deg, axis=1).tolist()
    angles[0] = value
    with pytest.raises(ValueError, match='out of range'):
        MoveJCmd(angles=angles, speed=.5)
