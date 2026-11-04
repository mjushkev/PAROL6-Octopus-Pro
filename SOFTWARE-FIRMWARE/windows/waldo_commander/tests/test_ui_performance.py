import pytest

from waldo_commander.services.ui_performance import SceneUpdateThrottle


def test_scene_update_throttle_coalesces_50hz_status_to_25hz():
    throttle = SceneUpdateThrottle(max_hz=25.0)
    ticks = [index * 0.02 for index in range(50)]

    updates = [throttle.should_update(tick) for tick in ticks]

    assert sum(updates) == 25
    assert updates[0]
    assert not updates[1]


def test_scene_update_throttle_reset_sends_next_pose_immediately():
    throttle = SceneUpdateThrottle(max_hz=25.0)
    assert throttle.should_update(4.0)
    assert not throttle.should_update(4.02)

    throttle.reset()

    assert throttle.should_update(4.02)


@pytest.mark.parametrize("rate", [0.0, -1.0, float("nan"), float("inf")])
def test_scene_update_throttle_rejects_invalid_rate(rate):
    with pytest.raises(ValueError):
        SceneUpdateThrottle(max_hz=rate)
