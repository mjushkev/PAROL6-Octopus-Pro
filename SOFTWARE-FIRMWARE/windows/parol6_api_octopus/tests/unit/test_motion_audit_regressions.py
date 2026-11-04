"""Owner-coordinate regressions. No serial connection or physical motion."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from parol6 import PAROL6_ROBOT
from parol6.hardware_profile import PROFILE
from parol6.protocol.wire import CommandCode
from parol6.server.motion_planner import TrajectorySegment
from parol6.server.segment_player import SegmentPlayer
from parol6.server.state import ControllerState
from parol6.utils.ik import check_limits
from waldoctl import ActionState


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_limit_checks_reject_nonfinite(bad):
    good = np.deg2rad(PROFILE.standby_deg)
    invalid = good.copy()
    invalid[0] = bad
    assert not check_limits(invalid, log=False)
    assert not check_limits(good, invalid, log=False)
    assert not check_limits(invalid, good, log=False)


@pytest.mark.parametrize("size", [0, 5, 7])
def test_limit_checks_reject_wrong_size(size):
    assert not check_limits(np.zeros(size), log=False)
    assert not check_limits(np.deg2rad(PROFILE.standby_deg), np.zeros(size), log=False)


def test_recovery_cannot_cross_opposite_limit():
    good = np.deg2rad(PROFILE.standby_deg)
    limits = np.deg2rad(PROFILE.limits_deg)
    for axis in range(6):
        for side in (-1, 1):
            current = good.copy()
            target = good.copy()
            current[axis] = limits[axis, 1 if side > 0 else 0] + side * 0.1
            target[axis] = current[axis] - side * 0.05
            assert check_limits(current, target, log=False)
            target[axis] = limits[axis, 0 if side > 0 else 1] - side * 0.1
            assert not check_limits(current, target, log=False)
            assert check_limits(current, good, log=False)


def test_ik_margin_recovery_is_directional():
    from parol6.utils.ik import _ik_safety_check

    low, high = np.zeros(6), np.ones(6)
    buffered_low, buffered_high = low + 0.1, high - 0.1
    current = np.full(6, 0.5)
    current[0] = 0.02
    for value, expected in [(0.02, True), (0.03, True), (0.5, True),
                            (0.01, False), (-0.1, False), (0.97, False), (np.nan, False)]:
        target = current.copy()
        target[0] = value
        assert _ik_safety_check(target, current, buffered_low, buffered_high, low, high)[0] == expected


def test_endpoint_timeout_fails_without_advancing_program(monkeypatch):
    monkeypatch.setattr("parol6.server.segment_player.SETTLE_MAX_TICKS", 2)
    planner = Mock()
    planner.poll_segment.return_value = None
    player = SegmentPlayer(planner)
    state = ControllerState()
    state.Position_in[:] = np.rint(PROFILE.standby_deg * PROFILE.pulses_per_degree)
    steps = state.Position_in.copy()
    steps[0] -= 100
    segment = TrajectorySegment(command_index=7, trajectory_steps=steps[None, :], duration=.01)
    player._buffer.append(segment)
    before = state.completed_command_index
    assert player.tick(state)
    assert player.tick(state)
    assert player.tick(state)
    assert not player.tick(state)
    assert state.completed_command_index == before
    assert state.action_state == ActionState.ERROR
    assert state.Command_out == CommandCode.DISABLE
    assert state.error is not None
    assert "remaining_steps=" in str(state.error)
    assert not state.enabled
    assert not player.active
    planner.cancel.assert_called_once()


def test_model_cache_tracks_mapping_and_preserves_old_file(tmp_path, monkeypatch):
    from parol6 import hardware_profile as hp

    monkeypatch.setenv("PAROL6_RUNTIME_CACHE", str(tmp_path))
    first = Path(hp.build_mapped_urdf(PAROL6_ROBOT._stock_urdf_path))
    content = first.read_bytes()
    offsets = hp.MODEL_ZERO_OFFSET_DEG.copy()
    offsets[3] -= 90
    monkeypatch.setattr(hp, "MODEL_ZERO_OFFSET_DEG", offsets)
    second = Path(hp.build_mapped_urdf(PAROL6_ROBOT._stock_urdf_path))
    assert second != first
    assert first.read_bytes() == content
    assert second.read_bytes() != content
    assert hp.build_mapped_urdf(PAROL6_ROBOT._stock_urdf_path) == str(second)


def test_numba_cache_tracks_profile_and_control_rate(tmp_path, monkeypatch):
    import numba
    from parol6._runtime_cache import configure_numba_cache

    monkeypatch.setattr(numba.config, "CACHE_DIR", numba.config.CACHE_DIR)
    monkeypatch.setenv("NUMBA_CACHE_DIR", str(tmp_path / "jit"))
    first = configure_numba_cache()
    assert configure_numba_cache() == first
    profile = json.loads(PROFILE.path.read_text())
    profile["joints"][0]["pulses_per_degree"] += 1
    changed = tmp_path / "profile.json"
    changed.write_text(json.dumps(profile))
    monkeypatch.setenv("PAROL6_HARDWARE_PROFILE", str(changed))
    second = configure_numba_cache()
    assert second != first
    monkeypatch.setenv("PAROL6_CONTROL_RATE_HZ", "50")
    assert configure_numba_cache() != second


def test_portable_ik_preserves_successful_seed_branch(monkeypatch):
    import pinokin._core as core

    solver = core.IKSolver(PAROL6_ROBOT.robot, tol=1e-12, max_restarts=10)
    seed = np.deg2rad(PROFILE.default_work_pose_deg)
    seeded = SimpleNamespace(x=seed, success=True, nfev=2)
    least_squares = Mock(return_value=seeded)
    monkeypatch.setattr(core, "least_squares", least_squares)
    monkeypatch.setattr(solver, "_error", lambda *_: np.full(6, 1e-7))
    assert solver.solve(PAROL6_ROBOT.robot.fkine(seed), seed)
    least_squares.assert_called_once()
    np.testing.assert_array_equal(solver.q, seed)


def test_controller_does_not_overwrite_playback_stop():
    from parol6.server.controller import Controller

    # Exercise the real dispatch method without constructing hardware/services.
    controller = object.__new__(Controller)
    controller._tool_cmd = None
    controller._segment_player = Mock()
    controller._segment_player.tick.return_value = False
    controller._executor = Mock()
    controller._transport_mgr = Mock()
    state = ControllerState()
    state.enabled = False
    state.Command_out = CommandCode.DISABLE
    Controller._execute_commands(controller, state)
    assert state.Command_out == CommandCode.DISABLE
    controller._transport_mgr.priority_stop.assert_not_called()
    controller._executor.execute_active_command.assert_not_called()


def test_disconnect_invalidates_homed_frame_and_command_edges():
    from parol6.protocol.octopus_simulator import BufferedControllerSimulator
    from parol6.protocol.octopus_buffered import crc32c
    from parol6.server.transports.octopus_buffered_transport import OctopusBufferedTransport

    transport = OctopusBufferedTransport(port="FAKE")
    simulator = BufferedControllerSimulator(profile_crc32c=crc32c(PROFILE.path.read_bytes()))
    transport._publish_status(simulator.status())
    version = transport._frame_version
    transport._last_command = int(CommandCode.HOME)
    transport._last_home_mask = 0xFC
    assert transport.get_latest_frame_view()[0] is not None
    transport.disconnect()
    assert transport.get_latest_frame_view() == (None, 0, 0.0)
    assert transport._last_command == int(CommandCode.IDLE)
    assert transport._last_home_mask == -1
    transport._publish_status(simulator.status())
    assert transport._frame_version > version
