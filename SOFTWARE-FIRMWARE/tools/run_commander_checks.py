"""Run the focused no-hardware regression set, including UI methods in isolation."""
from pathlib import Path
import os
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
API_TESTS = ROOT / 'SOFTWARE-FIRMWARE/windows/parol6_api_octopus/tests/unit'
ENV = dict(os.environ, PAROL6_FAKE_SERIAL='1', PAROL6_COLLISION_CHECK='0',
           PAROL6_ALLOW_NO_COLLISION='1', PAROL6_TRANSPORT='mock')
TESTS = [
    'test_device_discovery.py', 'test_preview_kinematics.py', 'test_stutter_regressions.py', 'test_limit_retention.py', 'test_joint_jog_reference.py',
    'test_gravity_fault_recovery.py', 'test_octopus_buffered_transport.py',
    'test_octopus_buffered_protocol.py', 'test_joint_limit_roundtrip.py',
    'test_owner_hardware_profile.py', 'test_camera_teaching.py',
    'test_recorded_program_startup.py', 'test_first_home_command.py',
    'test_endpoint_tracking_rate.py', 'test_interview_endpoint_sampling.py', 'test_tcp_offset_ack.py',
    'test_udp_waypoint_payload.py', 'test_approved_audit.py',
    'test_stop_and_ready.py', 'test_tcp_offset.py', 'test_commander_preview_lifecycle.py',
]

if __name__ == '__main__':
    paths = [str(API_TESTS / name) for name in TESTS]
    paths += [str(ROOT / 'SOFTWARE-FIRMWARE/firmware/octopus_h723_commander/tests')]
    result = subprocess.run([sys.executable, '-m', 'pytest', '-q', '--tb=short', *paths],
                            cwd=ROOT, env=ENV)
    if result.returncode:
        raise SystemExit(result.returncode)
    # Avoid Commander's browser fixtures for a pure callback regression.
    test = ROOT / 'SOFTWARE-FIRMWARE/windows/waldo_commander/tests/test_ready_reentrancy.py'
    runpy.run_path(str(test))['test_ready_ignores_duplicate_until_endpoint_and_releases_after_failure']()
    print('Ready speed, acceleration, endpoint and reentry checks passed.')
