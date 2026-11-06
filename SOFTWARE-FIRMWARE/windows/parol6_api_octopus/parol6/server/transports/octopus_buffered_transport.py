"""Guarded USB transport for P6B1 firmware on BTT Octopus Pro.

The class preserves the controller's existing transport interface while using
P6B1 internally. It will not report a connection until the firmware proves its
capabilities and exact owner-profile checksum.
"""

from __future__ import annotations

import logging
import json
import time

import numpy as np
import serial

from parol6.hardware_profile import COMMISSIONING_MAX_DEG_S, PROFILE
from parol6.protocol.octopus_buffered import (
    Capability,
    ControllerState,
    ErrorCode,
    Fault,
    Hello,
    MessageType,
    Packet,
    ProtocolError,
    REQUIRED_CAPABILITIES,
    Setpoint,
    SetpointBatch,
    Status,
    StreamDecoder,
    crc32c,
    calibration_fingerprint,
    decode_ack,
    decode_error,
)
from parol6.protocol.wire import CommandCode


logger = logging.getLogger(__name__)


class OctopusBufferedTransport:
    """Buffered absolute-step transport with fail-closed capability gating."""

    # Prime 120 ms before START, then send each produced sample immediately.
    # Late/blocked producers still fail closed; never replay an old sample to
    # conceal a starving stream or extend the independent watchdog deadline.
    BATCH_POINTS = 12
    REFILL_POINTS = 1  # Once primed, do not withhold another 40 ms of samples.
    PERIOD_US = 10_000
    HANDSHAKE_TIMEOUT_S = 1.0
    HEARTBEAT_INTERVAL_S = 0.1
    MOTION_COMMANDS = (
        int(CommandCode.MOVE), int(CommandCode.JOG), int(CommandCode.TELEPORT)
    )
    # Match the firmware's validator exactly. Position samples are integer
    # steps, so a correctly rate-limited trajectory can occasionally advance
    # one extra step in a 10 ms sample. That quantization must not inflate the
    # transmitted max-speed field beyond the firmware limit.
    SPEED_LIMITS_STEPS_S = tuple(
        int(COMMISSIONING_MAX_DEG_S[axis] * PROFILE.pulses_per_degree[axis] + 1.0)
        for axis in range(6)
    )

    def __init__(self, port: str | None = None, baudrate: int = 2_000_000, timeout: float = 0) -> None:
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial: serial.Serial | None = None
        self._connected = False
        self._decoder = StreamDecoder()
        self._sequence = 1
        self._tick = 0
        self._pending: list[Setpoint] = []
        self._started = False
        self._last_command = int(CommandCode.IDLE)
        self._last_home_mask = -1
        self._last_reconnect_attempt = 0.0
        self.reconnect_interval = 1.0
        self._latest_payload = bytearray(52)
        self._latest_view = memoryview(self._latest_payload)
        self._frame_version = 0
        self._frame_ts = 0.0
        self._last_status: Status | None = None
        self._status_monotonic = 0.0
        self._last_sent_positions: tuple[int, int, int, int, int, int] | None = None
        self._queue_depth = 0
        self._queue_capacity = 0
        self._profile_crc = crc32c(PROFILE.path.read_bytes())
        self._calibration_crc = calibration_fingerprint(json.loads(PROFILE.path.read_text())["joints"])
        self._capabilities = Capability(0)
        self._last_tx_monotonic = 0.0
        self._fault_latched = False
        self._fault_detail = ""
        self._reference_required = True
        self._reference_sequence = 0
        self._boundary_stopped = False

    def _next_packet(self, message_type: MessageType, payload: bytes = b"") -> Packet:
        packet = Packet(message_type, self._sequence, payload)
        self._sequence = (self._sequence + 1) & 0xFFFFFFFF
        if self._sequence == 0:
            self._sequence = 1
        return packet

    def _write_packet(self, message_type: MessageType, payload: bytes = b"") -> bool:
        if self.serial is None or not self.serial.is_open:
            return False
        try:
            packet = self._next_packet(message_type, payload)
            if message_type in (MessageType.HOME, MessageType.CLEAR, MessageType.HOLD_STOP, MessageType.STOP):
                self._reference_sequence = packet.sequence
            self.serial.write(packet.encode())
            self._last_tx_monotonic = time.monotonic()
            return True
        except (serial.SerialException, OSError) as exc:
            logger.error("P6B1 serial write failed: %s", exc)
            self.disconnect()
            return False

    def connect(self, port: str | None = None) -> bool:
        if port:
            self.port = port
        if not self.port:
            logger.warning("No Octopus serial port specified")
            return False
        self.disconnect()
        try:
            self.serial = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=0.02,
                write_timeout=0.25,
            )
            if hasattr(self.serial, "reset_input_buffer"):
                self.serial.reset_input_buffer()
            self._decoder = StreamDecoder()
            request = Hello(REQUIRED_CAPABILITIES, 0, 250, self._profile_crc, self._calibration_crc)
            hello_packet = self._next_packet(MessageType.HELLO, request.encode())
            self.serial.write(hello_packet.encode())
            deadline = time.perf_counter() + self.HANDSHAKE_TIMEOUT_S
            while time.perf_counter() < deadline:
                chunk = self.serial.read(4096)
                if not chunk:
                    continue
                for packet in self._decoder.feed(chunk):
                    if packet.message_type is MessageType.ERROR:
                        _, code, detail = decode_error(packet.payload)
                        raise ProtocolError(f"firmware rejected capability handshake: {code.name} ({detail})")
                    if packet.message_type is not MessageType.HELLO_ACK:
                        continue
                    response = Hello.decode(packet.payload)
                    missing = REQUIRED_CAPABILITIES & ~response.capabilities
                    if missing:
                        raise ProtocolError(f"firmware lacks required P6B1 capabilities: {missing!s}")
                    if response.profile_crc32c != self._profile_crc:
                        raise ProtocolError("firmware owner-profile checksum does not match Commander")
                    if response.calibration_crc32c != self._calibration_crc:
                        raise ProtocolError(
                            f"effective firmware calibration mismatch: board={response.calibration_crc32c:08X} "
                            f"owner={self._calibration_crc:08X}; inspect stored calibration before motion")
                    self._queue_capacity = response.queue_capacity
                    self._capabilities = response.capabilities

                    # A reconnect discards queued motion WITHOUT clearing a
                    # fault or releasing the gravity-loaded motor holds.
                    clear_packet = self._next_packet(MessageType.HOLD_STOP)
                    self._reference_sequence = clear_packet.sequence
                    self.serial.write(clear_packet.encode())
                    clear_deadline = time.perf_counter() + self.HANDSHAKE_TIMEOUT_S
                    while time.perf_counter() < clear_deadline:
                        clear_chunk = self.serial.read(4096)
                        if not clear_chunk:
                            continue
                        for clear_response in self._decoder.feed(clear_chunk):
                            if clear_response.message_type is MessageType.ERROR:
                                rejected, code, detail = decode_error(clear_response.payload)
                                if rejected == clear_packet.sequence:
                                    raise ProtocolError(
                                        f"firmware rejected safe session clear: {code.name} ({detail})"
                                    )
                                continue
                            if clear_response.message_type is not MessageType.ACK:
                                continue
                            acknowledged, depth, capacity, state = decode_ack(clear_response.payload)
                            if acknowledged != clear_packet.sequence:
                                continue
                            if depth != 0 or state & (ControllerState.RUNNING | ControllerState.ARMED | ControllerState.HOMED):
                                raise ProtocolError(
                                    "firmware did not stop and invalidate position on session handoff"
                                )
                            self._fault_latched = bool(state & ControllerState.FAULT)
                            self._fault_detail = "Firmware fault persists across reconnect; Reset then Home required" if self._fault_latched else ""
                            self._queue_depth = depth
                            self._queue_capacity = capacity
                            break
                        else:
                            continue
                        break
                    else:
                        raise ProtocolError("P6B1 safe session clear timed out")

                    self._connected = True
                    self._last_tx_monotonic = time.monotonic()
                    logger.info(
                        "P6B1 firmware verified on %s (queue=%d watchdog=%dms profile=%08x)",
                        self.port, response.queue_capacity, response.watchdog_ms, response.profile_crc32c,
                    )
                    return True
            raise ProtocolError(
                "P6B1 handshake timed out; commissioning firmware 0.9.1 and upstream PAROL6 firmware are not compatible"
            )
        except (serial.SerialException, OSError, ProtocolError) as exc:
            logger.error("Octopus P6B1 connection refused: %s", exc)
            self.disconnect()
            return False

    def disconnect(self) -> None:
        self._connected = False
        self._boundary_stopped = False
        self._reference_required = True
        self._reference_sequence = 0
        self._last_command = int(CommandCode.IDLE)
        self._last_home_mask = -1
        self._tick = 0
        self._frame_ts = 0.0
        self._latest_payload[:] = bytes(len(self._latest_payload))
        self._pending.clear()
        self._started = False
        self._last_sent_positions = None
        self._last_status = None
        self._status_monotonic = 0.0
        self._capabilities = Capability(0)
        self._queue_depth = 0
        self._queue_capacity = 0
        self._last_tx_monotonic = 0.0
        if self.serial is not None:
            try:
                if self.serial.is_open:
                    self.serial.close()
            except (serial.SerialException, OSError):
                pass
        self.serial = None

    def is_connected(self) -> bool:
        return bool(self._connected and self.serial is not None and self.serial.is_open)

    def home_sensor_snapshot(self) -> tuple[int, int, bool] | None:
        """Return (raw levels, debounced levels, raw-supported) from live P6B1 status.

        This only reads the most recently received controller frame. It never
        sends a serial command, and drops snapshots that are older than 500 ms.
        Input 1 occupies the MSB; input 2/J2 is bit 6 (0x40).
        """
        status = self._last_status
        if (
            not self.is_connected()
            or status is None
            or time.monotonic() - self._status_monotonic > 0.5
        ):
            return None
        raw_supported = bool(
            self._capabilities & Capability.HOME_FAILURE_DIAGNOSTICS
        )
        return (
            status.raw_sensor_bits if raw_supported else 0,
            status.stable_sensor_bits,
            raw_supported,
        )

    def auto_reconnect(self) -> bool:
        if self.is_connected() or not self.port:
            return False
        now = time.monotonic()
        if now - self._last_reconnect_attempt < self.reconnect_interval:
            return False
        self._last_reconnect_attempt = now
        return self.connect(self.port)

    @staticmethod
    def _pack_bits(values: np.ndarray) -> int:
        result = 0
        for index in range(min(8, len(values))):
            result |= int(bool(values[index])) << (7 - index)
        return result

    def write_frame(
        self,
        position_out: np.ndarray,
        speed_out: np.ndarray,
        command_out: int,
        affected_joint_out: np.ndarray,
        inout_out: np.ndarray,
        timeout_out: int,
        gripper_data_out: np.ndarray,
    ) -> bool:
        del timeout_out, gripper_data_out
        if not self.is_connected():
            return False

        command = int(command_out)
        if command == int(CommandCode.DISABLE):
            if self._last_command != command:
                self.priority_stop()
            self._last_command = command
            return True
        if command == int(CommandCode.ENABLE):
            if self._last_command != command:
                self._pending.clear()
                self._started = False
                self._reference_required = True
                if not self._write_packet(MessageType.CLEAR):
                    return False
            self._last_command = command
            return self._heartbeat(self._pack_bits(inout_out))
        if self._fault_latched:
            self._pending.clear()
            self._started = False
            return self._heartbeat(self._pack_bits(inout_out))
        if self._boundary_stopped:
            return self._heartbeat(self._pack_bits(inout_out))
        if command != int(CommandCode.HOME) and self._last_command in self.MOTION_COMMANDS and command not in self.MOTION_COMMANDS:
            if not self._flush_pending():
                return False
            if self._started and not self._write_packet(MessageType.FINISH):
                return False
            self._started = False
        if command == int(CommandCode.HOME):
            home_mask = self._pack_bits(affected_joint_out)
            if self._last_command != command or self._last_home_mask != home_mask:
                # HOME must not drain a remembered Cartesian target first.
                # Cancel both queues while preserving hold, then reference.
                if not self.priority_stop():
                    return False
                self._reference_required = True
                self._latest_payload[36] = 0
                payload = bytes([home_mask])
                if not self._write_packet(MessageType.HOME, payload):
                    return False
                self._last_home_mask = home_mask
            self._last_command = command
            return self._heartbeat(self._pack_bits(inout_out))
        if command not in self.MOTION_COMMANDS:
            self._last_command = command
            return self._heartbeat(self._pack_bits(inout_out))

        if self._reference_required:
            self._pending.clear()
            return self._heartbeat(self._pack_bits(inout_out))

        point = Setpoint(
            tuple(int(value) for value in position_out[:6]),  # type: ignore[arg-type]
            tuple(abs(int(value)) for value in speed_out[:6]),  # type: ignore[arg-type]
            io_bits=self._pack_bits(inout_out),
            command=command,
        )
        self._pending.append(point)
        self._last_command = command
        flush_threshold = self.REFILL_POINTS if self._started else self.BATCH_POINTS
        if len(self._pending) < flush_threshold:
            return True
        return self._flush_pending()

    def _heartbeat(self, io_bits: int) -> bool:
        """Keep long-running homing alive without weakening the 250 ms watchdog."""
        if time.monotonic() - self._last_tx_monotonic < self.HEARTBEAT_INTERVAL_S:
            return True
        return self._write_packet(MessageType.IO, int(io_bits & 0xFFFF).to_bytes(2, "little"))

    def _flush_pending(self) -> bool:
        if not self._pending:
            return True
        previous = self._last_sent_positions
        if previous is None and self._last_status is not None:
            previous = self._last_status.positions_steps
        if previous is None:
            previous = self._pending[0].positions_steps
        timed_points: list[Setpoint] = []
        for point in self._pending:
            timed_points.append(self._bounded_timed_setpoint(point, previous))
            previous = point.positions_steps
        points = tuple(timed_points)
        self._last_sent_positions = previous
        self._pending.clear()
        batch = SetpointBatch(self._tick, self.PERIOD_US, points)
        self._tick += len(points)
        if not self._write_packet(MessageType.ENQUEUE, batch.encode()):
            return False
        if not self._started:
            if not self._write_packet(MessageType.START):
                return False
            self._started = True
        return True

    def _bounded_timed_setpoint(
        self,
        point: Setpoint,
        previous: tuple[int, int, int, int, int, int],
    ) -> Setpoint:
        """Add timing-derived rates without violating owner speed limits.

        The derived rate is useful when the planner's reported rate rounds
        down, but it is only a max-speed hint. Clamping that hint preserves the
        calibrated motion cap and prevents an otherwise valid one-step jog
        from being rejected as ``INVALID_PAYLOAD`` by the firmware.
        """
        derived = tuple(
            (
                abs(point.positions_steps[axis] - previous[axis]) * 1_000_000
                + self.PERIOD_US
                - 1
            )
            // self.PERIOD_US
            for axis in range(6)
        )
        speeds = tuple(
            min(
                self.SPEED_LIMITS_STEPS_S[axis],
                max(point.speeds_steps_s[axis], derived[axis]),
            )
            for axis in range(6)
        )
        return Setpoint(  # type: ignore[arg-type]
            point.positions_steps, speeds, point.io_bits, point.command
        )

    def priority_stop(self) -> bool:
        """Stop pulses, retaining a reference only if firmware proves idle."""
        return self._halt_ack(MessageType.HOLD_STOP, b"\x01")

    def release_motors(self) -> bool:
        """Explicit torque release after the controller has been stopped."""
        return self._halt_ack(MessageType.STOP, b"")

    def reference_is_valid(self) -> bool:
        return self.is_connected() and not self._reference_required and not self._fault_latched

    def boundary_stop_pending(self) -> bool:
        return self._boundary_stopped and not self._fault_latched

    def acknowledge_boundary_stop(self) -> bool:
        """Called only after the host discards the interrupted command stream."""
        if not self.boundary_stop_pending():
            return False
        if not self.priority_stop() or not self.reference_is_valid():
            self._fault_latched = True
            self._fault_detail = "Boundary stop acknowledgement failed; position unknown, Reset then Home required"
            return False
        self._boundary_stopped = False
        self._last_sent_positions = self._last_status.positions_steps
        self._last_command = int(CommandCode.IDLE)
        return True

    def _halt_ack(self, kind: MessageType, payload: bytes) -> bool:
        self._pending.clear()
        self._started = False
        self._last_command = int(CommandCode.DISABLE)
        self._reference_required = True
        self._latest_payload[36] = 0
        self._last_sent_positions = None
        if not self._write_packet(kind, payload):
            return False
        return self._wait_halt_ack(self._reference_sequence, clear_fault=False,
                                   allow_reference=bool(payload), require_release=kind is MessageType.STOP)

    def set_j1_home_mode(self, mode: str) -> bool:
        normalized = mode.strip().upper()
        if normalized not in ("MANUAL", "AUTO"):
            raise ValueError("J1 home mode must be MANUAL or AUTO")
        return self._write_packet(
            MessageType.SET_J1_HOME_MODE,
            bytes([0 if normalized == "MANUAL" else 1]),
        )

    def poll_read(self) -> bool:
        if not self.is_connected() or self.serial is None:
            return False
        try:
            waiting = int(getattr(self.serial, "in_waiting", 0))
            if waiting <= 0:
                return False
            chunk = self.serial.read(min(waiting, 4096))
            observed = False
            for packet in self._decoder.feed(chunk):
                if packet.message_type is MessageType.STATUS:
                    self._publish_status(Status.decode(packet.payload))
                    observed = True
                elif packet.message_type is MessageType.ACK:
                    _, self._queue_depth, self._queue_capacity, _ = decode_ack(packet.payload)
                elif packet.message_type is MessageType.ERROR:
                    rejected, code, detail = decode_error(packet.payload)
                    logger.error("P6B1 firmware error %s for sequence %d (detail=%d)", code.name, rejected, detail)
                    # A controller fault is not a disconnected USB cable.
                    # Keep telemetry flowing, latch locally and never auto-CLEAR.
                    self._fault_latched = True
                    self._fault_detail = f"{code.name} (detail={detail}); position unknown, Reset then Home required"
                    self._reference_required = True
                    self._pending.clear()
                    self._started = False
            return observed
        except (serial.SerialException, OSError, ProtocolError) as exc:
            logger.error("P6B1 serial read failed: %s", exc)
            self.disconnect()
            return False

    @staticmethod
    def _put_i24(out: bytearray, offset: int, value: int) -> None:
        value = max(-0x800000, min(0x7FFFFF, int(value))) & 0xFFFFFF
        out[offset] = (value >> 16) & 0xFF
        out[offset + 1] = (value >> 8) & 0xFF
        out[offset + 2] = value & 0xFF

    def _publish_status(self, status: Status) -> None:
        if status.acknowledged_sequence < self._reference_sequence:
            return  # A pre-stop status must never restore the old homed pose.
        self._fault_latched |= bool(status.faults or status.state & ControllerState.FAULT)
        if self._fault_latched:
            fault_name = (
                "limit" if status.faults & Fault.LIMIT else
                "watchdog" if status.faults & Fault.WATCHDOG else
                "emergency stop" if status.faults & Fault.ESTOP else
                "controller"
            )
            detail = f"Firmware fault {int(status.faults)} ({fault_name})"
            context = status.home_fault_context
            if 1 <= context.joint <= 6:
                joint_index = context.joint - 1
                joint_profile = PROFILE.joints[joint_index]
                sensor_mask = 1 << (7 - joint_index)
                active_high = joint_profile.sensor_active_level.upper() == "HIGH"
                stable_level_high = bool(status.stable_sensor_bits & sensor_mask)
                raw_level_high = bool(status.raw_sensor_bits & sensor_mask)
                stable_active = stable_level_high == active_high
                raw_active = raw_level_high == active_high
                stable_text = "active" if stable_active else "inactive"
                raw_text = "active" if raw_active else "inactive"
                stage = f"{context.stage}/2" if context.stage else "unknown"
                detail += (
                    f"; Home failed on J{context.joint} during "
                    f"{context.phase_name} (stage {stage}; {context.reason_name}; "
                    f"switch raw={raw_text}, debounced={stable_text}; "
                    f"stable input levels=0x{status.stable_sensor_bits:02X}, "
                    f"raw input levels=0x{status.raw_sensor_bits:02X})"
                )
            detail += "; position unknown. Inspect the switch and joint before Reset/Home"
            self._fault_detail = detail
            self._reference_required = True
            self._pending.clear()
            self._started = False
        elif status.state & ControllerState.HOMED:
            self._reference_required = False
            if status.state & ControllerState.BOUNDARY_STOPPED:
                self._boundary_stopped = True
                self._pending.clear()
                self._started = False
                self._last_sent_positions = None
        out = self._latest_payload
        for index, value in enumerate(status.positions_steps):
            self._put_i24(out, index * 3, value)
        for index, value in enumerate(status.speeds_steps_s):
            self._put_i24(out, 18 + index * 3, value)
        out[36] = 0xFC if status.state & ControllerState.HOMED and not self._reference_required else 0
        # The stock 52-byte frame uses this byte for [IN1, IN2, OUT1, OUT2,
        # ESTOP, reserved...], not for the six joint home sensors. Copying
        # sensor_bits here made J5 (axis index 4) masquerade as the physical
        # E-stop. This owner's E-stop removes controller power, so a live P6B1
        # session is the positive evidence that E-stop is released. Joint
        # sensors remain available in the native P6B1 Status object and are
        # never aliased into the Commander E-stop channel.
        out[37] = 0x08
        out[38] = 0xFF if status.faults & (Fault.WATCHDOG | Fault.ESTOP) else 0
        out[39] = 0xFF if status.faults else 0
        out[40] = 0
        out[41] = self._queue_depth & 0xFF
        for index in range(42, 52):
            out[index] = 0
        self._last_status = status
        self._status_monotonic = time.monotonic()
        self._frame_version += 1
        self._frame_ts = time.time()

    def get_latest_frame_view(self) -> tuple[memoryview | None, int, float]:
        if self._last_status is None:
            return None, 0, 0.0
        return self._latest_view, self._frame_version, self._frame_ts

    def home_requires_reference(self) -> bool:
        """Physical HOME is always sensor referencing, never a pose-return move."""
        return True

    def fault_reason(self) -> str | None:
        return self._fault_detail if self._fault_latched else None

    def clear_fault(self) -> bool:
        """Clear faults; retain only a still-valid stationary firmware reference."""
        self._pending.clear()
        self._started = False
        self._reference_required = True
        self._last_sent_positions = None
        self._latest_payload[36] = 0
        if not self._write_packet(MessageType.CLEAR, b"\x01"):
            return False
        acknowledged = self._wait_halt_ack(self._reference_sequence, clear_fault=True, allow_reference=True)
        if acknowledged:
            self._last_command = int(CommandCode.ENABLE)
        return acknowledged

    def _wait_halt_ack(self, expected_sequence: int, *, clear_fault: bool,
                       allow_reference: bool, require_release: bool = False) -> bool:
        deadline = time.monotonic() + self.HANDSHAKE_TIMEOUT_S
        while self.serial is not None and time.monotonic() < deadline:
            chunk = self.serial.read(4096)
            for packet in self._decoder.feed(chunk):
                if packet.message_type is MessageType.ACK:
                    sequence, depth, capacity, state = decode_ack(packet.payload)
                    if sequence != expected_sequence:
                        continue
                    if depth or state & (ControllerState.RUNNING | ControllerState.ARMED):
                        return False
                    if clear_fault and state & ControllerState.FAULT:
                        return False
                    if require_release and state & (ControllerState.MOTORS_ENABLED | ControllerState.HOMED):
                        return False
                    self._queue_depth, self._queue_capacity = depth, capacity
                    if clear_fault:
                        self._fault_latched = False
                        self._fault_detail = ""
                    self._reference_required = not (
                        allow_reference and not self._fault_latched and
                        not state & ControllerState.FAULT and state & ControllerState.HOMED)
                    self._latest_payload[36] = 0 if self._reference_required else 0xFC
                    return True
                elif packet.message_type is MessageType.ERROR:
                    sequence, _, _ = decode_error(packet.payload)
                    if sequence == expected_sequence:
                        return False
        return False
