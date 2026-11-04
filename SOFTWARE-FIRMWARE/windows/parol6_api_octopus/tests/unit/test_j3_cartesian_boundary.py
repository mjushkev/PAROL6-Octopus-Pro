import numpy as np
import pytest

from parol6 import PAROL6_ROBOT
from parol6.config import IK_SAFETY_MARGINS_RAD
from parol6.hardware_profile import PROFILE
from parol6.utils import ik


def test_owner_j3_cartesian_boundary_preserves_hard_limits():
    ik._ensure_cache(PAROL6_ROBOT.robot)
    assert PROFILE.joints[2].maximum_deg == pytest.approx(90.329)
    assert np.rad2deg(ik._cached_qlim_max[2]) == pytest.approx(90.329)
    assert np.rad2deg(ik._cached_buffered_max[2]) == pytest.approx(90.0)
    assert IK_SAFETY_MARGINS_RAD[2, 0] == 0.03
    np.testing.assert_allclose(
        IK_SAFETY_MARGINS_RAD[[0, 1, 3, 4, 5]],
        [[0, 0], [0, 0.05], [0, 0], [0, 0], [0.03, 0.03]],
    )


@pytest.mark.parametrize('current,target,allowed', [
    (44, 60, True), (89, 89.999, True), (89, 90, True),
    (89, 90.001, False), (90, 91, False),
    (90.2, 89, True), (90.2, 90.3, False),
])
def test_j3_cartesian_boundary_and_inward_recovery(current, target, allowed):
    ik._ensure_cache(PAROL6_ROBOT.robot)
    q = np.deg2rad(PROFILE.default_work_pose_deg).copy()
    q[2] = np.deg2rad(current)
    candidate = q.copy()
    candidate[2] = np.deg2rad(target)
    result = ik._ik_safety_check(
        candidate, q, ik._cached_buffered_min, ik._cached_buffered_max,
        ik._cached_qlim_min, ik._cached_qlim_max,
    )
    assert result[0] == allowed
