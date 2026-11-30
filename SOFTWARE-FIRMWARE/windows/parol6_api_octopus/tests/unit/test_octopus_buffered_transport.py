from __future__ import annotations

from dataclasses import replace

import numpy as np

from parol6.hardware_profile import PROFILE
from parol6.protocol.octopus_buffered import (
    ControllerState, Fault, HomeFaultContext, Setpoint, Status, crc32c,
)
from parol6.protocol.octopus_simulator import BufferedControllerSimulator
from parol6.protocol.wire import CommandCode
from parol6.server.transports.octopus_buffered_transport import OctopusBufferedTransport


class FakeSerial:
    def __init__(self, controller: BufferedControllerSimulator) -> None:
        self.controller = controller
        self.is_open = True
        self.rx = bytearray()

    @property
    def in_waiting(self) -> int:
        return len(self.rx)

    def reset_input_buffer(self) -> None:
        self.rx.clear()

    def write(self, data: bytes | bytearray | memoryview) -> int:
        for response in self.controller.receive(data):
            self.rx.extend(response)
        return len(data)

    def read(self, size: int) -> bytes:
        result = bytes(self.rx[:size])
        del self.rx[:size]
        return result

    def close(self) -> None:
        self.is_open = False


def install_fake(monkeypatch, simulator: BufferedControllerSimulator) -> FakeSerial:
    fake = FakeSerial(simulator)
    monkeypatch.setattr(
        "parol6.server.transports.octopus_buffered_transport.serial.Serial",
        lambda **_kwargs: fake,
    )
    return fake


def test_transport_refuses_wrong_profile_firmware(monkeypatch) -> None:
    simulator = BufferedControllerSimulator(profile_crc32c=0)
    install_fake(monkeypatch, simulator)
    transport = OctopusBufferedTransport(port="FAKE")
    assert not transport.connect()
    assert not transport.is_connected()


def test_transport_refuses_firmware_without_active_switch_direction_guard(monkeypatch):
    from parol6.protocol.octopus_buffered import Capability

    simulator = BufferedControllerSimulator(profile_crc32c=crc32c(PROFILE.path.read_bytes()))
    simulator.capabilities &= ~Capability.ACTIVE_HOME_DIRECTION_GUARD
    install_fake(monkeypatch, simulator)
    transport = OctopusBufferedTransport(port="FAKE")
    assert not transport.connect()
    assert not transport.is_connected()


def test_transport_accepts_required_capabilities_without_optional_home_diagnostics(monkeypatch):
    from parol6.protocol.octopus_buffered import Capability

    simulator = BufferedControllerSimulator(profile_crc32c=crc32c(PROFILE.path.read_bytes()))
    simulator.capabilities &= ~Capability.HOME_FAILURE_DIAGNOSTICS
    install_fake(monkeypatch, simulator)
    transport = OctopusBufferedTransport(port="FAKE")
    assert transport.connect()
    assert transport.is_connected()
    transport.disconnect()


def test_transport_preserves_latched_fault_when_reconnecting(monkeypatch) -> None:
    profile_crc = crc32c(PROFILE.path.read_bytes())
    simulator = BufferedControllerSimulator(profile_crc32c=profile_crc)
    simulator.faults = Fault.WATCHDOG
    simulator.state = ControllerState.FAULT
    install_fake(monkeypatch, simulator)

    transport = OctopusBufferedTransport(port="FAKE")

    assert transport.connect()
    assert transport.is_connected()
    assert simulator.faults is Fault.WATCHDOG
    assert simulator.status().queue_depth == 0
    assert simulator.status().state is ControllerState.FAULT
    assert transport.fault_reason()


def test_home_fault_reason_reports_joint_phase_and_switch_inputs() -> None:
    transport = OctopusBufferedTransport(port="FAKE")
    context = HomeFaultContext(joint=2, phase=1, stage=1, reason=2)
    active_low_j2_levels = 0xBF
    status = Status(
        4, 0, 512, ControllerState.FAULT | ControllerState.MOTORS_ENABLED,
        Fault.LIMIT, (0, 0, 0, 0, 0, 0), (0, 0, 0, 0, 0, 0),
        active_low_j2_levels | (active_low_j2_levels << 8), context.encode(),
    )

    transport._publish_status(status)

    detail = transport.fault_reason()
    assert detail is not None
    assert "Home failed on J2 during initial backoff" in detail
    assert "active switch did not release" in detail
    assert "switch raw=active, debounced=active" in detail
    assert "stable input levels=0xBF" in detail
    assert "before Reset/Home" in detail


def test_home_fault_reason_identifies_j2_owner_profile_mismatch() -> None:
    transport = OctopusBufferedTransport(port="FAKE")
    context = HomeFaultContext(joint=2, phase=0, stage=1, reason=11)
    active_low_j2_levels = 0xBF
    status = Status(
        4, 0, 512, ControllerState.FAULT, Fault.LIMIT,
        (0, 0, 0, 0, 0, 0), (0, 0, 0, 0, 0, 0),
        active_low_j2_levels | (active_low_j2_levels << 8), context.encode(),
    )

    transport._publish_status(status)

    detail = transport.fault_reason()
    assert detail is not None
    assert "Home failed on J2 during preflight" in detail
    assert "stored J2 switch direction or polarity" in detail
    assert "switch raw=active, debounced=active" in detail


def test_transport_handshake_batches_motion_and_priority_stops(monkeypatch) -> None:
    profile_crc = crc32c(PROFILE.path.read_bytes())
    simulator = BufferedControllerSimulator(profile_crc32c=profile_crc)
    install_fake(monkeypatch, simulator)
    transport = OctopusBufferedTransport(port="FAKE")
    assert transport.connect()
    simulator.state |= ControllerState.HOMED
    transport._publish_status(simulator.status())

    affected = np.ones(8, dtype=np.uint8)
    io = np.zeros(8, dtype=np.uint8)
    gripper = np.zeros(6, dtype=np.int32)
    for index in range(transport.BATCH_POINTS):
        positions = np.full(6, index * 100, dtype=np.int32)
        speeds = np.full(6, 200, dtype=np.int32)
        assert transport.write_frame(
            positions, speeds, int(CommandCode.MOVE), affected, io, 0, gripper
        )

    assert simulator.status().queue_depth == transport.BATCH_POINTS
    assert simulator.status().state & ControllerState.RUNNING
    idle = np.zeros(6, dtype=np.int32)
    assert transport.write_frame(
        idle, idle, int(CommandCode.IDLE), affected, io, 0, gripper
    )
    simulator.advance((transport.BATCH_POINTS + 1) * 10)
    assert simulator.status().faults is Fault.NONE
    assert simulator.status().state & ControllerState.IDLE
    assert simulator.status().state & ControllerState.MOTORS_ENABLED
    assert transport.priority_stop()
    assert simulator.status().queue_depth == 0
    assert simulator.status().state == ControllerState.STOPPED | ControllerState.MOTORS_ENABLED | ControllerState.HOMED


def test_running_stream_refills_before_queue_can_underrun(monkeypatch) -> None:
    profile_crc = crc32c(PROFILE.path.read_bytes())
    simulator = BufferedControllerSimulator(profile_crc32c=profile_crc)
    install_fake(monkeypatch, simulator)
    transport = OctopusBufferedTransport(port="FAKE")
    assert transport.connect()
    simulator.state |= ControllerState.HOMED
    transport._publish_status(simulator.status())

    affected = np.ones(8, dtype=np.uint8)
    io = np.zeros(8, dtype=np.uint8)
    gripper = np.zeros(6, dtype=np.int32)
    for index in range(transport.BATCH_POINTS):
        assert transport.write_frame(
            np.full(6, index, dtype=np.int32),
            np.full(6, 100, dtype=np.int32),
            int(CommandCode.MOVE),
            affected,
            io,
            0,
            gripper,
        )
    assert simulator.status().queue_depth == transport.BATCH_POINTS

    simulator.advance(transport.REFILL_POINTS * 10)
    assert simulator.status().queue_depth == (
        transport.BATCH_POINTS - transport.REFILL_POINTS
    )
    for offset in range(transport.REFILL_POINTS - 1):
        assert transport.write_frame(
            np.full(6, 20 + offset, dtype=np.int32),
            np.full(6, 100, dtype=np.int32),
            int(CommandCode.MOVE),
            affected,
            io,
            0,
            gripper,
        )
    assert simulator.status().queue_depth == transport.BATCH_POINTS - transport.REFILL_POINTS
    assert transport.write_frame(
        np.full(6, 30, dtype=np.int32),
        np.full(6, 100, dtype=np.int32),
        int(CommandCode.MOVE),
        affected,
        io,
        0,
        gripper,
    )
    assert simulator.status().queue_depth == transport.BATCH_POINTS
    assert simulator.status().faults is Fault.NONE


def test_idle_frame_sends_watchdog_heartbeat(monkeypatch) -> None:
    profile_crc = crc32c(PROFILE.path.read_bytes())
    simulator = BufferedControllerSimulator(profile_crc32c=profile_crc)
    install_fake(monkeypatch, simulator)
    transport = OctopusBufferedTransport(port="FAKE")
    assert transport.connect()
    sequence_before = simulator.last_sequence
    transport._last_tx_monotonic = 0.0
    zeros = np.zeros(8, dtype=np.uint8)
    assert transport.write_frame(
        np.zeros(6), np.zeros(6), int(CommandCode.IDLE), zeros, zeros, 0, np.zeros(6)
    )
    assert simulator.last_sequence != sequence_before


def test_joint_sensor_bits_never_alias_the_physical_estop() -> None:
    simulator = BufferedControllerSimulator(profile_crc32c=crc32c(PROFILE.path.read_bytes()))
    transport = OctopusBufferedTransport(port="FAKE")

    base_status = simulator.status()
    # Native P6B1 bit 3 is J5 because sensor bits are packed MSB-first. Test
    # clear, J5-only, and every-home-input-active states.
    for sensor_bits in (0x00, 0x08, 0xFF):
        transport._publish_status(replace(base_status, sensor_bits=sensor_bits))

        # The legacy adapter byte reports E-stop released independently of
        # every joint home input. With the owner's main-power E-stop, losing
        # power is represented by loss of the controller connection.
        assert transport._latest_payload[37] == 0x08


def test_home_sensor_snapshot_is_read_only_and_reports_raw_support(monkeypatch) -> None:
    from parol6.protocol.octopus_buffered import Capability

    simulator = BufferedControllerSimulator(
        profile_crc32c=crc32c(PROFILE.path.read_bytes())
    )
    # Exercise the optional RC18 raw telemetry path separately from the RC17
    # compatibility handshake tested above.
    simulator.capabilities |= Capability.HOME_FAILURE_DIAGNOSTICS
    install_fake(monkeypatch, simulator)
    transport = OctopusBufferedTransport(port="FAKE")
    assert transport.connect()

    # J2 is bit 6 in each MSB-first input byte. The snapshot must expose the
    # telemetry already received on the controller-owned serial connection.
    transport._publish_status(replace(simulator.status(), sensor_bits=0x4040))
    assert transport.home_sensor_snapshot() == (0x40, 0x40, True)

    # If raw support is absent, preserve the debounced state without
    # presenting a fabricated raw value as real data.
    transport._capabilities &= ~Capability.HOME_FAILURE_DIAGNOSTICS
    transport._publish_status(replace(simulator.status(), sensor_bits=0x4040))
    assert transport.home_sensor_snapshot() == (0, 0x40, False)


def test_timing_quantization_never_exceeds_firmware_speed_limits() -> None:
    transport = OctopusBufferedTransport(port="FAKE")
    previous = (0, 0, 0, 0, 0, 0)
    # At 100 Hz, choose one-sample deltas above each axis-specific firmware
    # ceiling. Integer trajectory sampling must never inflate the transmitted
    # max-speed field beyond the matched 80% envelope.
    deltas = tuple(limit // 100 + 2 for limit in transport.SPEED_LIMITS_STEPS_S)
    point = Setpoint(
        positions_steps=deltas,
        speeds_steps_s=(200, 200, 200, 200, 200, 200),
        io_bits=0,
        command=int(CommandCode.MOVE),
    )

    bounded = transport._bounded_timed_setpoint(point, previous)

    assert bounded.speeds_steps_s == transport.SPEED_LIMITS_STEPS_S
    assert all(
        speed <= limit
        for speed, limit in zip(
            bounded.speeds_steps_s, transport.SPEED_LIMITS_STEPS_S, strict=True
        )
    )


def test_transport_refuses_previous_motion_envelope(monkeypatch):
    from parol6.protocol.octopus_buffered import Capability
    simulator = BufferedControllerSimulator(profile_crc32c=crc32c(PROFILE.path.read_bytes()))
    simulator.capabilities &= ~Capability.UPSTREAM_80_ENVELOPE
    install_fake(monkeypatch, simulator)
    transport = OctopusBufferedTransport(port="FAKE")
    assert not transport.connect()
    assert not transport.is_connected()
