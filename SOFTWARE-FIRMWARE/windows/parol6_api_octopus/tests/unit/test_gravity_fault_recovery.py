"""Incident regressions: transport fault must not release or replay the arm."""
from dataclasses import replace
from unittest.mock import Mock
import threading

import numpy as np
import pytest

from parol6.hardware_profile import PROFILE
from parol6.protocol.octopus_buffered import (
    ControllerState as FirmwareState, Fault, MessageType, Packet,
    Capability, crc32c,
)
from parol6.protocol.octopus_simulator import BufferedControllerSimulator
from parol6.protocol.wire import CommandCode, ResetCmd
from parol6.commands.system_commands import ResetCommand
from parol6.server.controller import Controller
from parol6.server.state import ControllerState
from parol6.server.transport_manager import TransportManager
from parol6.server.transports.octopus_buffered_transport import OctopusBufferedTransport
from tests.unit.test_octopus_buffered_transport import install_fake


def session(monkeypatch):
    sim = BufferedControllerSimulator(profile_crc32c=crc32c(PROFILE.path.read_bytes()))
    serial = install_fake(monkeypatch, sim)
    transport = OctopusBufferedTransport(port="FAKE")
    assert transport.connect()
    return sim, serial, transport


def frame(transport, code, position=1):
    return transport.write_frame(np.full(6, position), np.full(6, 100), int(code),
                                 np.ones(8, dtype=np.uint8), np.zeros(8), 0, np.zeros(6))


def publish(sim, serial, transport):
    serial.rx.extend(sim._packet(MessageType.STATUS, sim.status().encode()))
    assert transport.poll_read()


def test_starved_gizmo_stream_holds_faults_and_requires_reset_home(monkeypatch):
    sim, serial, transport = session(monkeypatch)
    assert frame(transport, CommandCode.HOME)
    publish(sim, serial, transport)
    assert not transport._reference_required
    for position in range(transport.BATCH_POINTS):
        assert frame(transport, CommandCode.MOVE, position)
    sim.advance(130)  # Producer stalls; actual robot must not go limp.
    assert sim.faults & Fault.QUEUE_UNDERRUN
    assert sim.state & FirmwareState.MOTORS_ENABLED
    assert not sim.state & FirmwareState.HOMED
    publish(sim, serial, transport)
    assert transport.is_connected() and transport.fault_reason()
    assert transport._latest_payload[36] == 0
    old_position = sim.positions
    for _ in range(20):
        frame(transport, CommandCode.MOVE, 999)
    sim.advance(100)
    assert sim.positions == old_position and not sim.queue
    assert frame(transport, CommandCode.DISABLE)
    assert sim.state & FirmwareState.MOTORS_ENABLED
    # Explicit operator recovery preserves torque, not coordinates.
    assert transport.clear_fault()
    assert sim.faults == Fault.NONE
    assert sim.state == FirmwareState.IDLE | FirmwareState.MOTORS_ENABLED
    assert transport._reference_required
    for _ in range(20):
        frame(transport, CommandCode.MOVE, 999)
    assert not sim.queue
    assert frame(transport, CommandCode.HOME)
    publish(sim, serial, transport)
    assert not transport._reference_required


def test_reconnect_does_not_clear_fault_or_drop_hold(monkeypatch):
    sim, serial, transport = session(monkeypatch)
    sim.state = FirmwareState.FAULT | FirmwareState.MOTORS_ENABLED
    sim.faults = Fault.QUEUE_UNDERRUN
    serial = install_fake(monkeypatch, sim)
    assert transport.connect()
    assert transport.fault_reason()
    assert sim.faults == Fault.QUEUE_UNDERRUN
    assert sim.state & FirmwareState.MOTORS_ENABLED
    assert not sim.state & FirmwareState.HOMED


def test_home_cancels_queued_cartesian_target_before_reference(monkeypatch):
    sim, serial, transport = session(monkeypatch)
    frame(transport, CommandCode.HOME)
    publish(sim, serial, transport)
    for _ in range(transport.BATCH_POINTS):
        frame(transport, CommandCode.MOVE, 999)
    assert sim.queue
    assert frame(transport, CommandCode.HOME)
    assert not sim.queue
    assert sim.positions != (999,) * 6


def test_pre_stop_status_cannot_restore_homed_reference(monkeypatch):
    sim, serial, transport = session(monkeypatch)
    frame(transport, CommandCode.HOME)
    publish(sim, serial, transport)
    stale = sim.status()
    sim.state |= FirmwareState.RUNNING
    transport.priority_stop()
    transport._publish_status(stale)
    assert transport._reference_required


def test_host_cancels_pipeline_and_invalidates_pose_on_firmware_fault(monkeypatch):
    sim, serial, transport = session(monkeypatch)
    sim.faults = Fault.QUEUE_UNDERRUN
    sim.state = FirmwareState.FAULT | FirmwareState.MOTORS_ENABLED
    publish(sim, serial, transport)
    controller = object.__new__(Controller)
    controller._segment_player = Mock()
    controller._executor = Mock()
    controller._planner = Mock()
    controller._transport_mgr = TransportManager(threading.Event())
    controller._transport_mgr.transport = transport
    state = ControllerState()
    state.enabled = True
    state.Homed_in.fill(1)
    controller._read_from_firmware(state)
    assert not state.enabled and not state.Homed_in.any()
    assert state.Command_out == CommandCode.DISABLE
    controller._segment_player.cancel.assert_called_once()
    assert "position unknown" in state.disabled_reason


@pytest.mark.parametrize("acknowledged", [True, False])
def test_reset_clears_pipeline_and_never_restores_homed_flags(acknowledged):
    controller = object.__new__(Controller)
    controller._segment_player = Mock()
    controller._executor = Mock()
    controller._planner = Mock()
    controller._transport_mgr = Mock()
    controller._transport_mgr.clear_fault.return_value = acknowledged
    controller._reply_ok = Mock()
    controller._reply_error = Mock()
    state = ControllerState()
    state.Homed_in.fill(1)
    controller._handle_system_command(ResetCommand(ResetCmd()), state, ("FAKE", 0))
    assert state.enabled is acknowledged
    if acknowledged:
        assert not state.Homed_in.any()
    else:
        assert state.Command_out == CommandCode.DISABLE
        assert not state.Homed_in.any()
    controller._segment_player.cancel.assert_called_once()


def test_old_firmware_without_gravity_hold_contract_is_rejected(monkeypatch):
    sim = BufferedControllerSimulator(profile_crc32c=crc32c(PROFILE.path.read_bytes()))
    sim.capabilities &= ~Capability.GRAVITY_HOLD_RECOVERY
    install_fake(monkeypatch, sim)
    assert not OctopusBufferedTransport(port="FAKE").connect()


def test_error_packet_does_not_trigger_reconnect_or_clear(monkeypatch):
    from parol6.protocol.octopus_buffered import ErrorCode, encode_error

    sim, serial, transport = session(monkeypatch)
    serial.rx.extend(sim._packet(MessageType.ERROR, encode_error(
        sim.last_sequence, ErrorCode.FAULT_LATCHED, int(Fault.QUEUE_UNDERRUN))))
    transport.poll_read()
    assert transport.is_connected()
    assert transport.fault_reason()
    assert not transport.auto_reconnect()
    # Even a delayed non-fault report must not clear the error latch.
    transport._publish_status(replace(sim.status(), state=FirmwareState.HOMED, faults=Fault.NONE))
    assert transport.fault_reason() and transport._reference_required
    assert transport._latest_payload[36] == 0
