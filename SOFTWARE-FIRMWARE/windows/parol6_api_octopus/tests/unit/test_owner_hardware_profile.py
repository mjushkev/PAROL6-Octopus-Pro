from __future__ import annotations

import xml.etree.ElementTree as ET

import numpy as np

from parol6 import PAROL6_ROBOT
from parol6.client.dry_run_client import DryRunRobotClient
from parol6.hardware_profile import (
    COMMISSIONING_MAX_DEG_S,
    COMMISSIONING_MAX_DEG_S2,
    MODEL_ZERO_OFFSET_DEG,
    MODEL_SIGN,
    PROFILE,
    build_mapped_urdf,
    model_to_owner_rad,
    owner_to_model_rad,
)
from pinokin import Robot


def test_j4_visual_half_turn_is_now_in_shared_geometry() -> None:
    previous_offsets = np.array([90, -145.0088, 107.866, 53.4375, -125.15625, 90.5625])
    np.testing.assert_allclose(
        MODEL_ZERO_OFFSET_DEG - previous_offsets, [0, 0, 0, -180, 0, 0], atol=1e-12
    )
    np.testing.assert_array_equal(MODEL_SIGN, [1, 1, 1, -1, -1, -1])
    for angles in (PROFILE.standby_deg, PROFILE.default_work_pose_deg):
        owner = np.deg2rad(angles)
        expected_model = MODEL_SIGN * owner + np.deg2rad(previous_offsets)
        expected_model[3] -= np.pi
        np.testing.assert_allclose(owner_to_model_rad(owner), expected_model, atol=1e-12)
        np.testing.assert_allclose(model_to_owner_rad(expected_model), owner, atol=1e-12)


def test_j4_correction_is_shared_by_fk_and_ik(monkeypatch) -> None:
    from pinokin import IKSolver

    mapped = Robot(build_mapped_urdf(PAROL6_ROBOT._stock_urdf_path))
    stock = Robot(PAROL6_ROBOT._stock_urdf_path)
    # Other pipeline tests select a TCP on the process-wide portable robot.
    # Compare flange geometry consistently, restoring that TCP after this test.
    if hasattr(PAROL6_ROBOT.robot, "_tool"):
        monkeypatch.setattr(PAROL6_ROBOT.robot, "_tool", np.eye(4))
    owner = np.deg2rad(PROFILE.default_work_pose_deg)
    expected_pose = stock.fkine(owner_to_model_rad(owner))
    np.testing.assert_allclose(mapped.fkine(owner), expected_pose, atol=2e-10)
    np.testing.assert_allclose(PAROL6_ROBOT.robot.fkine(owner), expected_pose, atol=2e-10)
    solver = IKSolver(mapped, max_restarts=0)
    assert solver.solve(expected_pose, owner)
    np.testing.assert_allclose(solver.q, owner, atol=1e-6)


def test_shared_tcp_matches_previous_rotated_display(monkeypatch):
    from parol6 import hardware_profile as hp
    from pathlib import Path
    import ast

    corrected = Robot(build_mapped_urdf(PAROL6_ROBOT._stock_urdf_path))
    old_offsets = MODEL_ZERO_OFFSET_DEG.copy()
    old_offsets[3] = 53.4375
    with monkeypatch.context() as patch:
        patch.setattr(hp, 'MODEL_ZERO_OFFSET_DEG', old_offsets)
        previous = Robot(build_mapped_urdf(PAROL6_ROBOT._stock_urdf_path))
    # The old renderer added pi in mapped owner coordinates, after URDF origin.
    poses = [np.zeros(6), PROFILE.standby_deg, PROFILE.default_work_pose_deg,
             [-30, 40, 55, 115, -90, -60], [15, 65, 80, 220, -200, 120]]
    for pose in poses:
        q = np.deg2rad(pose)
        old_display_q = q.copy()
        old_display_q[3] += np.pi
        np.testing.assert_allclose(corrected.fkine(q), previous.fkine(old_display_q), atol=2e-10)
    # No second half-turn may be layered onto the GUI after this migration.
    main = Path(__file__).resolve().parents[3] / 'waldo_commander/waldo_commander/main.py'
    tree = ast.parse(main.read_text(encoding='utf-8'))
    offsets = [n.value for n in ast.walk(tree) if isinstance(n, ast.keyword)
               and n.arg == 'visual_joint_offsets_rad']
    assert len(offsets) == 1 and ast.literal_eval(offsets[0]) == {}


def test_j4_correction_does_not_shift_joint_step_zero_or_direction() -> None:
    from parol6.config import deg_to_steps

    zero_steps = np.empty(6, dtype=np.int32)
    deg_to_steps(np.zeros(6), zero_steps)
    np.testing.assert_array_equal(zero_steps, np.zeros(6, dtype=np.int32))
    jog = np.zeros(6)
    jog[3] = 1.0
    deg_to_steps(jog, zero_steps)
    np.testing.assert_array_equal(zero_steps, [0, 0, 0, 36, 0, 0])
    assert PROFILE.joints[3].home_raw == "-"
    assert PROFILE.joints[3].positive_raw == "+"
    assert PROFILE.joints[3].minimum_deg == 0.0
    assert PROFILE.joints[3].maximum_deg == 232.694


def test_owner_profile_is_loaded_exactly() -> None:
    assert PROFILE.robot_id == "PAROL6-MATTJ-001"
    assert PROFILE.board == "BTT_OCTOPUS_PRO_V1_1_H723ZE"
    assert PROFILE.home_order == ("J1", "J2", "J3", "J4", "J5", "J6")
    assert PROFILE.home_groups == (("J1", "J2"), ("J3", "J4", "J5", "J6"))
    assert PROFILE.j1_home_mode_default == "MANUAL"
    assert PROFILE.j1_auto_home_available
    np.testing.assert_allclose(
        PROFILE.limits_deg,
        [
            [-230.0, 35.0],
            [0.0, 119.536],
            [0.0, 90.329],
            [0.0, 232.694],
            [-254.25, 0.0],
            [-180.0, 180.0],
        ],
    )
    np.testing.assert_array_equal(PROFILE.pulses_per_degree, [114, 356, 161, 36, 36, 89])
    np.testing.assert_allclose(PROFILE.standby_deg, [0, 0, 0, 0, -50, 0])
    np.testing.assert_allclose(PROFILE.default_work_pose_deg, [0, 30, 30, 53, -170, 30])
    assert PROFILE.initial_speed_cap_percent == 100
    np.testing.assert_allclose(COMMISSIONING_MAX_DEG_S, [105.46875, 56.25, 79.57894736842105, 112.5, 112.5, 121.5])
    np.testing.assert_allclose(COMMISSIONING_MAX_DEG_S2, [316.40625, 168.75, 238.73684210526315, 337.5, 337.5, 364.5])


def test_effective_step_conversion_matches_measured_profile() -> None:
    effective_ppd = PAROL6_ROBOT.joint.ratio / PAROL6_ROBOT.degree_per_step_constant
    np.testing.assert_allclose(effective_ppd, PROFILE.pulses_per_degree, atol=1e-12)


def test_mapped_urdf_zero_matches_official_model_offsets() -> None:
    mapped_path = build_mapped_urdf(PAROL6_ROBOT._stock_urdf_path)
    mapped = Robot(mapped_path)
    official = Robot(PAROL6_ROBOT._stock_urdf_path)
    np.testing.assert_allclose(
        mapped.fkine(np.zeros(6)),
        official.fkine(np.deg2rad(MODEL_ZERO_OFFSET_DEG)),
        atol=2e-10,
    )


def test_mapped_urdf_exposes_owner_limits_and_never_continuous_j6() -> None:
    mapped_path = build_mapped_urdf(PAROL6_ROBOT._stock_urdf_path)
    root = ET.parse(mapped_path).getroot()
    joints = {node.get("name"): node for node in root.findall("joint")}
    limits = []
    for index in range(6):
        node = joints[f"L{index + 1}"]
        assert node.get("type") == "revolute"
        limit = node.find("limit")
        assert limit is not None
        limits.append([np.rad2deg(float(limit.get("lower"))), np.rad2deg(float(limit.get("upper")))])
    np.testing.assert_allclose(limits, PROFILE.limits_deg, atol=1e-9)


def test_owner_coordinate_movej_plans_end_to_end() -> None:
    target_deg = np.array([-5.0, 3.0, 2.0, 4.0, -135.0, 5.0])
    result = DryRunRobotClient().move_j(angles=target_deg.tolist(), speed=0.5, r=0)
    assert result is not None
    assert result.error is None
    assert result.duration > 0.0
    assert result.joint_trajectory_rad is not None
    np.testing.assert_allclose(result.joint_trajectory_rad[0], np.deg2rad(PROFILE.standby_deg))
    np.testing.assert_allclose(result.end_joints_rad, np.deg2rad(target_deg))
    assert result.tcp_poses.shape[1] == 6


def test_upstream80_converts_stock_angles_to_owner_pulses_and_matches_firmware():
    import re
    from pathlib import Path
    from parol6 import config
    # Pinned upstream uses 32 microsteps, 200 steps/rev, and stock gear ratios.
    stock_ppd = np.array([6.4, 20, 20*38/42, 4, 4, 10]) / (360 / 6400)
    expected = .8 * np.array([15000, 25000, 32000, 10000, 10000, 27000]) / stock_ppd
    np.testing.assert_allclose(COMMISSIONING_MAX_DEG_S, expected)
    np.testing.assert_allclose(COMMISSIONING_MAX_DEG_S2, 3*expected)
    np.testing.assert_allclose(np.rad2deg(config.LIMITS.joint.hard.velocity), expected, atol=1/36)
    np.testing.assert_allclose(np.rad2deg(config.LIMITS.joint.hard.acceleration), 3*expected, atol=1/36)
    firmware = Path(__file__).resolve().parents[4] / 'firmware/octopus_h723_commander/src/main.cpp'
    text = firmware.read_text()
    for name, values in [('kCoordinatedMaximumDegreesPerSecond', expected), ('kCoordinatedMaximumAccelerationDegreesPerSecond2', 3*expected)]:
        body = re.search(name + r' = \{([^}]+)', text).group(1)
        actual = [float(x.strip().rstrip('F')) for x in body.split(',')]
        np.testing.assert_allclose(actual, values)
    assert '12023.4375F, 20025.0F' in text
    assert 'kJ2MaximumPulseAcceleration = 60075.0F' in text
    assert PAROL6_ROBOT.cart.vel.linear.max == 160

    assert PAROL6_ROBOT.cart.vel.angular.max == 80
    assert PAROL6_ROBOT.cart.acc.linear.max == 440
    assert PAROL6_ROBOT.cart.acc.angular.max == 220
