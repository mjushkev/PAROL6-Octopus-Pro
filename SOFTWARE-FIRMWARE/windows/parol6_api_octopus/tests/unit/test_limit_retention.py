"""Recoverable boundaries retain references; unexpected faults still invalidate."""
from unittest.mock import Mock
import threading

import numpy as np
import pytest

from parol6.config import LIMITS, INTERVAL_S, steps_to_rad
from parol6.commands.cartesian_commands import JogLCommand
from parol6.commands.base import ExecutionStatusCode
from parol6.hardware_profile import PROFILE
from parol6.protocol.wire import JogLCmd, CommandCode
from parol6.protocol.octopus_buffered import ControllerState as FW, Fault
from parol6.server.controller import Controller
from parol6.server.transport_manager import TransportManager
from parol6.server.state import ControllerState
from parol6.utils.error_codes import ErrorCode
from tests.unit.test_gravity_fault_recovery import session, frame, publish
from tests.unit.test_joint_jog_reference import state_at, check_samples


@pytest.mark.parametrize('program', [False, True])
def test_boundary_cancels_stale_work_and_retreats_without_home(monkeypatch, program):
    sim, serial, transport = session(monkeypatch)
    frame(transport, CommandCode.HOME)
    publish(sim, serial, transport)
    for n in range(12):
        frame(transport, CommandCode.MOVE, n)
    sim.stop_at_boundary()
    publish(sim, serial, transport)
    assert transport.boundary_stop_pending()
    assert transport.reference_is_valid() and transport.fault_reason() is None
    # Continued stale commands must be suppressed, not re-armed.
    for _ in range(20):
        frame(transport, CommandCode.MOVE, 999)
    assert not sim.queue
    c = object.__new__(Controller)
    c._segment_player = Mock(active=program)
    c._planner = Mock(pending=False)
    c._executor = Mock()
    c._transport_mgr = TransportManager(threading.Event())
    c._transport_mgr.transport = transport
    state = ControllerState()
    state.enabled = True
    state.Homed_in.fill(1)
    state.Position_in[:] = sim.positions
    state.executing_command_index = 3
    state.next_command_index = 5
    c._handle_boundary_stop(state)
    c._segment_player.cancel.assert_called_once_with(state)
    c._executor.clear_queue.assert_called_once()
    assert state.enabled and state.Homed_in[:6].all()
    assert transport.reference_is_valid() and not transport.boundary_stop_pending()
    assert not sim.state & FW.BOUNDARY_STOPPED
    assert sim.state & FW.HOMED and sim.state & FW.MOTORS_ENABLED
    assert state.error.code == ErrorCode.MOTN_LIMIT_REACHED if program else state.error is None
    # Same connection and reference accept a NEW retreat, without CLEAR/HOME.
    for n in range(12):
        frame(transport, CommandCode.MOVE, -n)
    assert sim.queue and not sim.faults
    sim.advance(20)
    assert sim.positions[0] < 0


def test_boundary_ack_failure_does_not_claim_reference(monkeypatch):
    sim, serial, transport = session(monkeypatch)
    frame(transport, CommandCode.HOME)
    sim.stop_at_boundary()
    publish(sim, serial, transport)
    transport.priority_stop = Mock(return_value=False)
    assert not transport.acknowledge_boundary_stop()
    assert not transport.reference_is_valid() and transport.fault_reason()


@pytest.mark.parametrize('axis', range(6))
@pytest.mark.parametrize('direction', [-1, 1])
def test_cartesian_joint_follower_brakes_at_limits_and_retreats(axis, direction):
    angles = LIMITS.joint.position.deg.mean(axis=1)
    angles[axis] = LIMITS.joint.position.deg[axis, 1 if direction > 0 else 0] - direction * 2
    state = state_at(angles)
    se = state.streaming_executor
    q = np.zeros(6)
    steps_to_rad(state.Position_in, q)
    se.sync_position(q)
    c = JogLCommand(JogLCmd(velocities=[1, 0, 0, 0, 0, 0], duration=100))
    c._q_commanded[:] = q
    target = q.copy()
    target[axis] = LIMITS.joint.position.rad[axis, 1 if direction > 0 else 0]
    samples = [state.Position_in.copy()]
    for _ in range(150):
        c._track_and_send(state, target)
        samples.append(state.Position_out.copy())
    check_samples(samples)
    assert abs(samples[-1][axis] - LIMITS.joint.position.steps[axis, 1 if direction > 0 else 0]) <= 1
    target[axis] -= direction * np.deg2rad(5)
    for _ in range(150):
        c._track_and_send(state, target)
        samples.append(state.Position_out.copy())
    check_samples(samples)
    assert (samples[-1][axis] - samples[150][axis]) * direction < -1


def test_cartesian_refresh_keeps_constraint_stop_and_new_jog_uses_feedback():
    state = state_at(LIMITS.joint.position.deg.mean(axis=1))
    cmd = JogLCommand(JogLCmd(velocities=[1, 0, 0, 0, 0, 0], duration=100))
    cmd._ik_stopping = True
    cmd.do_setup(state)
    assert cmd._ik_stopping
    # A new command cannot inherit a cancelled Cartesian generator.
    cmd2 = JogLCommand(cmd.p)
    state.cartesian_streaming_executor.active = True
    cmd2.do_setup(state)
    cmd2._ik_stopping = True  # Stop on its first tick, without invoking IK.
    cmd2.execute_step(state)
    np.testing.assert_array_equal(state.Position_out, state.Position_in)


@pytest.mark.parametrize('axis', range(6))
@pytest.mark.parametrize('direction', [-1, 1])
def test_actual_ik_jog_and_constraint_brake_stay_in_firmware_envelope(axis, direction):
    state = state_at(PROFILE.default_work_pose_deg)
    velocities = [0.] * 6
    velocities[axis] = direction * .5
    cmd = JogLCommand(JogLCmd(velocities=velocities, duration=100, accel=.5))
    cmd.do_setup(state)
    samples = [state.Position_in.copy()]
    for tick in range(120):
        if tick % 5 == 0:
            cmd.do_setup(state)  # Refresh must preserve both generators.
        if tick == 50:
            cmd._ik_stopping = True
        result = cmd.execute_step(state)
        samples.append(state.Position_out.copy())
        state.Position_in[:] = samples[max(0, len(samples) - 13)]
        if result == ExecutionStatusCode.COMPLETED:
            break
    assert result == ExecutionStatusCode.COMPLETED
    assert state.Homed_in[:6].all()
    check_samples(samples)
