"""Compile production homing functions with native no-hardware test doubles.

Run with pytest and PAROL6_NATIVE_CXX pointing to a native C++17 compiler.
"""
import os
from pathlib import Path
import re
import subprocess

import pytest

PROJECT = Path(__file__).resolve().parents[1]


def function(source, name):
    match = re.search(
        rf"^(?:bool|void|std::uint16_t|std::uint32_t|std::int32_t|"
        rf"parol6::p6b1::HomeFailureReason) {name}\([^)]*\) \{{",
        source,
        re.M,
    )
    assert match, name
    start = match.start()
    opening = source.index("{", start)
    depth = 1
    for index in range(opening + 1, len(source)):
        depth += (source[index] == "{") - (source[index] == "}")
        if depth == 0:
            return source[start:index + 1]
    raise AssertionError(f"Unclosed function {name}")


@pytest.mark.parametrize('harness_name', ['home_guard'])
def test_native_production_homing(tmp_path, harness_name):
    compiler = os.environ.get("PAROL6_NATIVE_CXX")
    if not compiler:
        pytest.skip("Set PAROL6_NATIVE_CXX to run native firmware behavioral tests")
    source = (PROJECT / "src/main.cpp").read_text()
    functions = "\n\n".join(function(source, name) for name in (
        "stop_stepper_now", "p6_halt_preserving_hold", "p6_hold_state", "p6_latch_fault",
        "p6_reference_can_be_retained", "p6_halt_with_reference_check",
        "home_sensor_active", "coordinated_home_sensor_guard_enabled",
        "p6_home_failure_reason", "p6_record_home_failure",
        "home_sensor_asserted", "active_home_direction_blocked",
        "home_seek_limit_millidegrees", "start_home_phase", "start_home", "service_home", "service_jog", "service_hold"))
    if harness_name == 'home_guard':
        functions += '\n' + '\n'.join(function(source, name) for name in (
            'p6_start_next_home_axis', 'p6_service_home_sequence'))
        functions += '\n' + function(source, 'p6_stop_at_home_boundary')
    harness = (PROJECT / f"tests/{harness_name}_harness.cpp").read_text()
    for name in ('kHomeSpeedScale', 'kHomePrecisionSpeedScale'):
        constant = re.search(rf'^constexpr float {name} = .*;', source, re.M).group()
        harness = re.sub(rf'^constexpr float {name} = .*;', constant, harness, flags=re.M)
    if harness_name == 'home_guard':
        # Use the production stage masks, so changing their order cannot leave
        # the behavioral harness testing a stale, independent copy.
        groups = re.search(r'^constexpr std::array<std::uint8_t, \d+> p6_home_groups = .*;', source, re.M).group()
        harness = re.sub(r'^constexpr std::array<std::uint8_t, \d+> p6_home_groups = .*;', groups, harness, flags=re.M)
    generated = tmp_path / "home_guard.cpp"
    generated.write_text(harness.replace("// PRODUCTION_FUNCTIONS", functions))
    executable = tmp_path / ("home_guard.exe" if os.name == "nt" else "home_guard")
    subprocess.run([compiler, "-std=c++17", "-I", str(PROJECT / "include"),
                    str(generated), "-o", str(executable)], check=True, timeout=60)
    runtime_env = dict(os.environ)
    runtime_env["PATH"] = str(Path(compiler).parent) + os.pathsep + runtime_env.get("PATH", "")
    subprocess.run([str(executable)], check=True, timeout=10, env=runtime_env)


@pytest.mark.parametrize("name", ["service_jog", "service_hold", "service_home",
                                  "service_coordinated", "p6_service_motion"])
def test_every_pulse_service_checks_direction_before_run(name):
    source = (PROJECT / "src/main.cpp").read_text()
    body = function(source, name)
    run = re.search(r"(?:\.|->)(?:run|runSpeedToPosition)\(\)", body)
    assert run
    assert body.index("active_home_direction_blocked(axis)") < run.start()
    # Adding another pulse-producing service requires an explicit guard test.
    assert len(re.findall(r"(?:\.|->)(?:run|runSpeedToPosition)\(\)", source)) == 5


def test_j2_homing_uses_the_standard_owner_motion_profile():
    source = (PROJECT / "src/main.cpp").read_text()
    prepare = function(source, "prepare_raw_move")
    assert "use_j2_gravity_lift_home_envelope" not in prepare
    assert "limit_home_pulse_profile" not in prepare


def test_j2_homing_uses_the_saved_switch_configuration():
    source = (PROJECT / "src/main.cpp").read_text()
    scheduler = function(source, "p6_start_next_home_axis")
    assert "home_configuration_matches_owner" not in scheduler
    assert "owner_configuration_mismatch" not in scheduler
    assert "!home_configured[axis] || !watchdog_ready || !preflight_axis(axis)" in scheduler
    assert "p6_record_home_failure" in scheduler


def test_native_clear_and_hold_stop_do_not_release_or_restore_reference():
    source = (PROJECT / "src/main.cpp").read_text()
    packet = function(source, "p6_handle_packet")
    for kind, next_kind in [("clear", "if (p6_faults !="), ("hold_stop", "if (packet.type == parol6::p6b1::MessageType::hello)")]:
        block = packet.split(f"if (packet.type == parol6::p6b1::MessageType::{kind})", 1)[1].split(next_kind, 1)[0]
        assert "p6_halt_with_reference_check(" in block
        assert "disable_all()" not in block and "enable_axis(" not in block
    enqueue = packet.split("MessageType::enqueue)", 1)[1].split("MessageType::start)", 1)[0]
    assert "!p6_all_homed()" in enqueue
