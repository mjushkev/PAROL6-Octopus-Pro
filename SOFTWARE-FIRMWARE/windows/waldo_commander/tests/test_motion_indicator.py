from waldo_commander.services.motion_indicator import (
    MotionIndicatorState,
    derive_motion_indicator_state,
)


READY_POSE = [0.0, 30.0, 30.0, 53.0, -170.0, 30.0]


def _state(**overrides):
    values = {
        "available": True,
        "homed": True,
        "last_status_time": 100.0,
        "program_executing": False,
        "action_executing": False,
        "joint_angles_deg": READY_POSE,
        "joint_speeds_deg_s": [0.0] * 6,
        "ready_pose_deg": READY_POSE,
        "now": 100.1,
    }
    values.update(overrides)
    return derive_motion_indicator_state(**values)


def test_unknown_wins_when_unavailable_unhomed_or_stale():
    assert _state(available=False) is MotionIndicatorState.POSITION_UNKNOWN
    assert (
        _state(available=False, program_executing=True)
        is MotionIndicatorState.POSITION_UNKNOWN
    )
    assert _state(homed=False) is MotionIndicatorState.POSITION_UNKNOWN
    assert _state(now=102.0) is MotionIndicatorState.POSITION_UNKNOWN


def test_program_execution_has_its_own_state():
    assert (
        _state(program_executing=True)
        is MotionIndicatorState.EXECUTING_PROGRAM
    )


def test_ready_requires_the_configured_pose_and_a_stop():
    assert _state() is MotionIndicatorState.READY
    assert (
        _state(joint_angles_deg=[0.0, 31.5, 30.0, 53.0, -170.0, 30.0])
        is MotionIndicatorState.HOMED
    )
    assert (
        _state(joint_speeds_deg_s=[0.0, 1.0, 0.0, 0.0, 0.0, 0.0])
        is MotionIndicatorState.HOMED
    )
    assert _state(action_executing=True) is MotionIndicatorState.HOMED


def test_invalid_position_sample_is_unknown():
    assert (
        _state(joint_angles_deg=[0.0] * 5)
        is MotionIndicatorState.POSITION_UNKNOWN
    )
    assert (
        _state(joint_speeds_deg_s=[0.0, 0.0, float("nan"), 0.0, 0.0, 0.0])
        is MotionIndicatorState.POSITION_UNKNOWN
    )
    assert (
        _state(
            joint_speeds_deg_s=[0.0, 0.0, float("nan"), 0.0, 0.0, 0.0],
            program_executing=True,
        )
        is MotionIndicatorState.POSITION_UNKNOWN
    )
