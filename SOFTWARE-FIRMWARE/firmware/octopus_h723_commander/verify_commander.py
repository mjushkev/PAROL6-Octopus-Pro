Import("env")

from pathlib import Path
import json
import re
import struct
from elftools.elf.elffile import ELFFile

APPLICATION_ORIGIN = 0x08020000
APPLICATION_LIMIT = 0x08040000
ALLOWED_GPIO_PINS = {
    "PF13", "PF12", "PF14", "PG0", "PG1", "PF15",
    "PF11", "PG3", "PG5", "PC6", "PG4", "PC1", "PA2", "PC7",
    "PF9", "PF10", "PG2", "PF2", "PC13", "PF0", "PF1", "PE4",
    "PG6", "PG9", "PG10", "PG11", "PG12", "PG13", "PG14", "PG15",
    "PF4", "PF5", "PF6", "PF7", "PC0",
}

def verify_firmware(source, target, env):
    del source
    elf_path = Path(str(target[0]))
    project_dir = Path(env.subst("$PROJECT_DIR"))
    with elf_path.open("rb") as elf_file:
        elf = ELFFile(elf_file)
        vector = elf.get_section_by_name(".isr_vector")
        if vector is None or int(vector["sh_addr"]) != APPLICATION_ORIGIN:
            raise RuntimeError("Commander vector is not at 0x08020000")
        for section in elf.iter_sections():
            address = int(section["sh_addr"])
            size = int(section["sh_size"])
            if 0x08000000 <= address < 0x08080000 and (
                address < APPLICATION_ORIGIN or address + size > APPLICATION_LIMIT
            ):
                raise RuntimeError("Commander flash section outside sector 1")
        symbol_table = elf.get_section_by_name(".symtab")
        symbol_names = {symbol.name for symbol in symbol_table.iter_symbols()} if symbol_table else set()
    application = (project_dir / "src" / "main.cpp").read_text(encoding="utf-8")
    home_direction_guard = (project_dir / "include" / "home_direction_guard.hpp").read_text(encoding="utf-8")
    home_fault_context = (project_dir / "include" / "home_fault_context.hpp").read_text(encoding="utf-8")
    owner_profile_path = project_dir.parent.parent / "config" / "robot.mattj.calibrated.json"
    owner_profile = json.loads(owner_profile_path.read_text(encoding="utf-8"))
    effective_bytes = bytearray()
    for joint in owner_profile["joints"]:
        flags = 49 | (2 if joint["home_raw"] == "+" else 0)
        flags |= 4 if joint["positive_raw"] == "+" else 0
        flags |= 8 if joint["sensor_active_level"] == "HIGH" else 0
        effective_bytes.extend(struct.pack("<iiHB", round(joint["minimum_deg"] * 1000),
                                           round(joint["maximum_deg"] * 1000),
                                           joint["pulses_per_degree"], flags))
    fingerprint = 0xFFFFFFFF
    for byte in effective_bytes:
        fingerprint ^= byte
        for _ in range(8):
            fingerprint = (fingerprint >> 1) ^ (0x82F63B78 if fingerprint & 1 else 0)
    fingerprint ^= 0xFFFFFFFF
    if f"kOwnerCalibrationCrc32c = 0x{fingerprint:08X}U" not in application:
        raise RuntimeError("Effective calibration fingerprint differs from owner profile")
    owner_j2 = owner_profile["joints"][1]
    if owner_j2.get("home_raw") != "-" or owner_j2.get("sensor_active_level") != "LOW":
        raise RuntimeError("J2 home safety constants do not match the selected owner profile")
    api_profile_path = (
        project_dir.parent.parent / "windows" / "parol6_api_octopus" / "parol6"
        / "profiles" / "robot.mattj.calibrated.json"
    )
    api_profile = json.loads(api_profile_path.read_text(encoding="utf-8"))
    if api_profile != owner_profile:
        raise RuntimeError("Commander and API owner profiles are not synchronized")
    storage = (project_dir / "src" / "calibration_store.cpp").read_text(encoding="utf-8")
    storage_header = (project_dir / "include" / "calibration_store.hpp").read_text(encoding="utf-8")
    used_pins = set(re.findall(r"\bP[A-K](?:[0-9]|1[0-5])\b", application))
    if used_pins != ALLOWED_GPIO_PINS:
        raise RuntimeError(f"motion RC pin set changed: {sorted(used_pins)}")
    protocol = (project_dir / "src" / "p6b1_protocol.cpp").read_text(encoding="utf-8")
    protocol_header = (project_dir / "include" / "p6b1_protocol.hpp").read_text(encoding="utf-8")
    platform_config = (project_dir / "platformio.ini").read_text(encoding="utf-8")
    if 'PAROL6_FIRMWARE_VERSION="1.0.0-commander-rc25-upstream80"' not in platform_config:
        raise RuntimeError("Commander version macro is not pinned")
    for invariant in (
        "steppers[axis]->runSpeedToPosition()", "checked_limits.accept",
        "period_us != p6_period_us", "stepper.setMaxSpeed(hard_rate)",
        "p6_stream_limits = checked_limits",
        "0U, 0U, 700U, 700U, 700U, 450U", "kMaximumJogMilliDegrees = 10000",
        "freewheel_at_standstill = axis == 5U",
        "driver.rms_current(kRunCurrentMa[axis], freewheel_at_standstill ? 0.0F : 0.35F)",
        "driver.en_spreadCycle(false)", "if (freewheel_at_standstill) {",
        "driver.freewheel(1U)",
        "kDirectionDiscoveryJogMilliDegrees = 2000",
        "kServoMaximumPulseRate = {12023.4375F, 20025.0F}",
        "kJ2MaximumPulseAcceleration = 60075.0F", "kServoPulseWidthUs = 8U",
        "kJ6SensorHomeEnabled = false",
        "kHostMotionTimeoutMs = 2000U", "j1_home=sensor_or_manual_temporary",
        "kHoldKeepaliveTimeoutMs = 400U", "kMotorHoldTimeoutMs = 2000U",
        "kMaximumHoldTravelMilliDegrees = 45000",
        "kMaximumHoldSpeedMilliDegreesPerSecond = 45000", "hold_keepalive_timeout",
        "kLimitTestInsetMilliDegrees = 10000", "LIMIT_TEST_VERIFIED",
        "kMinimumCoordinatedDurationMs = 500U",
        "kMaximumCoordinatedDurationMs = 60000U",
        "105.46875F, 56.25F, 79.578947F, 112.5F, 112.5F, 121.5F",
        "316.40625F, 168.75F, 238.736842F, 337.5F, 337.5F, 364.5F",
        "COORDINATED_MOVE_VERIFIED", "RELEASE_COORDINATED_HOLD_VERIFIED",
        "PAROL6_COORDINATED_STARTED", "PAROL6_COORDINATED_DONE",
        "coordinated_rate_exceeds_owner_cap",
        "kHomeSeekMilliDegrees = 270000", "sensor_not_found_within_joint_search_bound",
        "home_seek_limit_millidegrees", "span + kHomeBackoffMilliDegrees",
        "kHomeSpeedScale = 2.00F", "kHomePrecisionSpeedScale = 1.20F",
        "home_speed_percent=200", "home_travel_mdeg_s=12000", "home_latch_mdeg_s=2520",
        "home_acceleration_percent=100", "acceleration_scale = -1.0F",
        "kHomeInitialReleaseMilliDegrees = 30000", "sensor_stuck_active_30deg",
        "j4_sensor_stuck_active_30deg", "FINAL_CLEAR_POSITIVE",
        "kJ5PostHomeStandbyMilliDegrees = -50000",
        "POST_HOME_STANDBY_MINUS_50", "j5_sensor_failed_to_clear",
        "j5_sensor_retriggered_during_standby", "j5_sensor_stuck_active_30deg",
        "automatic_home_boundary_is_minimum",
        "kHomeBoundaryGuardMilliDegrees = 2000",
        "home_sensor_transition_is_safe",
        "active_home_direction_blocked",
        "home_sensor_asserted(axis) ? HomePhase::initial_backoff",
        "p6_record_home_failure",
        "p6_home_fault_context", "stop_states[index].raw",
        "position_is_near_home_boundary",
        "INTERFACE_VERIFIED", "SAVE_CALIBRATION_VERIFIED", "HOLD_POSITION_VERIFIED",
        "hold_release_rejected", "disable_all();",
        "handoff_motor_hold_to_motion", "result=handoff driver_disabled=0",
        "PAROL6_MOTION_STARTED", "PAROL6_MOTION_DONE", "PAROL6_HOME",
        "CAL_CONFIG", "CAL_LIMIT", "CAL_RESET", "RAW_JOG", "MANUAL_HOME",
        "SET_CURRENT_POSITION_ZERO_TEMPORARY", "PAROL6_MANUAL_HOME",
        "manual_home_j1_only", "manual_home_temporary",
        "DIRECTION_DISCOVERY_VERIFIED", "PAROL6_RAW_JOG_STARTED",
        "raw_jog_requires_unhomed_axis", "logical_target_is_safe",
        "maximum_soft_limit", "minimum_soft_limit", "print_calibration",
        "kJ1HardMinimumMilliDegrees = -230000",
        "kJ1HardMaximumMilliDegrees = 35000", "apply_j1_hardcoded_limits",
        "has_automatic_home_boundary", "apply_automatic_home_boundary",
        "guarded_axis_sensor_changed", "home_boundary_is_automatic",
        "PG6, PG10, PG12, PG11, PG9, PG13",
        "kP6b1ProfileCrc32c = 0x715F0746U",
        "kP6b1QueueCapacity = 512U",
        "kP6b1WatchdogMs = 250U",
        "configure_owner_servo_interfaces",
        "p6_halt_preserving_hold", "p6_hold_state", "homed.fill(false)",
        "p6_latch_fault(parol6::p6b1::queue_underrun)",
        "p6_stop_at_home_boundary", "parol6::p6b1::boundary_stopped",
        "p6_handle_packet", "p6_service_protocol", "p6_service_motion",
        "p6_j1_auto_home", "p6_home_groups = {0x03U, 0x3CU}",
    ):
        if invariant not in application:
            raise RuntimeError(f"Commander safety invariant absent: {invariant}")
    if "home_direction_blocked" not in home_direction_guard:
        raise RuntimeError("active home direction guard is missing")
    if "owner_configuration_mismatch = 11U" not in home_fault_context:
        raise RuntimeError("home failure diagnostic schema is missing")
    for invariant in (
        "kMagic = {'P', '6', 'B', '1'}", "kMaximumPayload = 4096U",
        "priority_stop = 1U << 2U", "queue_watchdog = 1U << 3U",
        "graceful_finish_hold = 1U << 6U", "finish = 12U",
        "active_home_direction_guard = 1U << 7U",
        "gravity_hold_recovery = 1U << 8U", "hold_stop = 13U",
        "idle_reference_retention = 1U << 9U", "timed_sample_playback = 1U << 10U",
        "j1_manual_auto_home = 1U << 5U", "SetpointQueue",
        "boundary_stop_retention = 1U << 12U", "boundary_stopped = 1U << 7U",
    ):
        if invariant not in protocol_header:
            raise RuntimeError(f"P6B1 header invariant absent: {invariant}")
    for invariant in (
        "0x82F63B78U", "expected_crc != actual_crc", "output.write",
        "decode_setpoint", "payload_size > kMaximumPayload",
    ):
        if invariant not in protocol:
            raise RuntimeError(f"P6B1 codec invariant absent: {invariant}")
    for forbidden in ("analogWrite(", "tone(", "HAL_GPIO_Init(", "LL_GPIO_Init("):
        if forbidden in application:
            raise RuntimeError(f"forbidden motion RC output API: {forbidden}")
    if "j1_home_hard_locked" in application:
        raise RuntimeError("J1 homing unexpectedly remains locked")
    for invariant in (
        "kSlotAAddress = 0x08040000U", "kSlotBAddress = 0x08060000U",
        "kStorageEnd = 0x08080000U", "sizeof(CalibrationRecord) == 128U",
        "kCalibrationMagic", "kHardwarePulsesPerDegree",
    ):
        if invariant not in storage_header:
            raise RuntimeError(f"calibration storage invariant absent: {invariant}")
    for invariant in (
        "HAL_FLASH_Program", "HAL_FLASHEx_Erase", "record_crc32c",
        "CompatibilityConfigRecord", "record_valid(verified)",
    ):
        if invariant not in storage:
            raise RuntimeError(f"calibration persistence invariant absent: {invariant}")
    for required in (
        "HAL_IWDG_Init", "HAL_IWDG_Refresh", "HAL_FLASH_Program", "HAL_FLASHEx_Erase",
        "_ZN12AccelStepper3runEv", "_ZN14TMC2209Stepper4IOINEv",
        "_ZN14TMC2208Stepper9freewheelEh",
    ):
        if required not in symbol_names:
            raise RuntimeError(f"Commander required symbol absent: {required}")
    firmware_bytes = elf_path.read_bytes()
    for required in (b"PAROL6 Commander 1.0",):
        if required not in firmware_bytes:
            raise RuntimeError(f"Commander identity string absent: {required!r}")
    print("PAROL6 Commander firmware verification passed: P6B1 CRC/sequence queue, 250 ms watchdog, owner profile lock, calibrated homing, and fixed flash boundary")

env.AddPostAction("$BUILD_DIR/${PROGNAME}.elf", verify_firmware)
