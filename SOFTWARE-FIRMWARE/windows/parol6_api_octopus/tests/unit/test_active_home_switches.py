"""No hardware: native switch decoding, HOME routing and timeout interlock."""
from dataclasses import replace
import multiprocessing
import threading
from unittest.mock import Mock

import pytest

from parol6.hardware_profile import PROFILE
from parol6.protocol.octopus_buffered import Capability, REQUIRED_CAPABILITIES, crc32c
from parol6.protocol.octopus_simulator import BufferedControllerSimulator
from parol6.protocol.wire import HomeCmd, CommandCode
from parol6.commands.basic_commands import HomeCommand, HomeState
from parol6.commands.base import ExecutionStatusCode
from parol6.server.controller import Controller
from parol6.server.motion_planner import PlannerWorker, InlineSegment, TrajectorySegment
from parol6.server.state import ControllerState
from parol6.server.transport_manager import TransportManager
from parol6.server.transports.octopus_buffered_transport import OctopusBufferedTransport


def transport_with_bits(bits):
    transport = OctopusBufferedTransport(port="FAKE")
    simulator = BufferedControllerSimulator(profile_crc32c=crc32c(PROFILE.path.read_bytes()))
    transport._publish_status(replace(simulator.status(), sensor_bits=bits))
    return transport


@pytest.mark.parametrize("bits,required", [(0xFF, True), (0xBF, True),
    (0xDF, True), (0x9F, True), (0xF7, True), (0, True)])
def test_home_uses_native_j2_j3_active_low_bits(bits, required):
    transport = transport_with_bits(bits)
    assert transport.home_requires_reference() is required
    assert transport._latest_payload[37] == 0x08  # Never J5-as-E-stop again.


def test_unknown_stale_and_disconnected_inputs_require_reference():
    transport = OctopusBufferedTransport(port="FAKE")
    assert transport.home_requires_reference()
    transport = transport_with_bits(0xFF)
    transport._status_monotonic -= 1
    assert transport.home_requires_reference()
    transport.disconnect()
    assert transport.home_requires_reference()
    assert TransportManager(threading.Event()).home_requires_reference()


@pytest.mark.parametrize("axis", [1, 2])
def test_sensor_polarity_comes_from_profile(axis, monkeypatch):
    import parol6.server.transports.octopus_buffered_transport as module
    joints = list(PROFILE.joints)
    joints[axis] = replace(joints[axis], sensor_active_level="HIGH")
    monkeypatch.setattr(module, "PROFILE", replace(PROFILE, joints=tuple(joints)))
    assert transport_with_bits(0xFF).home_requires_reference()
    assert transport_with_bits(0xFF & ~(1 << (7 - axis))).home_requires_reference()


@pytest.mark.parametrize("bits,segment_type", [(0xBF, InlineSegment),
    (0xDF, InlineSegment), (0x9F, InlineSegment), (0xFF, InlineSegment)])
def test_home_on_pressed_rest_switch_reaches_firmware_not_standby(bits, segment_type):
    controller = object.__new__(Controller)
    controller._executor = Mock()
    controller._segment_player = Mock(active=False)
    controller._planner = Mock()
    controller._ack_policy = Mock()
    controller._reply_ok_index = Mock()
    controller._transport_mgr = TransportManager(threading.Event())
    controller._transport_mgr.transport = transport_with_bits(bits)
    state = ControllerState()
    state.enabled = True
    state.Homed_in[:6] = 1  # Exactly the stale-home shortcut reported by owner.
    state.Position_in[:] = PROFILE.default_work_pose_deg * PROFILE.pulses_per_degree
    controller._handle_motion_command(HomeCommand(HomeCmd()), state, ("FAKE", 0))
    message = controller._planner.submit.call_args.args[0]
    assert message.homed is (segment_type is TrajectorySegment)
    queue = multiprocessing.Queue()
    try:
        worker = PlannerWorker(queue)
        worker.process_command(message)
        assert isinstance(queue.get(timeout=2), segment_type)
    finally:
        queue.close()
        queue.join_thread()


@pytest.mark.parametrize("phase", [HomeState.WAITING_FOR_UNHOMED, HomeState.WAITING_FOR_HOMED])
def test_home_timeout_sends_stop_not_idle(phase):
    command = HomeCommand(HomeCmd())
    command.state = phase
    command.timeout_counter = 1
    state = ControllerState()
    state.enabled = True
    state.Homed_in[:6] = int(phase == HomeState.WAITING_FOR_UNHOMED)
    assert command.execute_step(state) == ExecutionStatusCode.FAILED
    assert state.Command_out == CommandCode.DISABLE
    assert not state.enabled


def test_new_firmware_interlock_is_required():
    assert REQUIRED_CAPABILITIES & Capability.ACTIVE_HOME_DIRECTION_GUARD
