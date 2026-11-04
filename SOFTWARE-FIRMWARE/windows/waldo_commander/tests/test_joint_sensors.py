"""Tests for the six live joint input indicators in the I/O panel."""

import asyncio

from nicegui.testing import User

from parol6.hardware_profile import PROFILE
from tests.helpers.wait import wait_for_app_ready
from waldo_commander.components.joint_sensors import joint_sensor_is_active


def test_joint_input_decoder_uses_stable_msb_first_bits_and_profile_polarity() -> None:
    for joint_index, joint in enumerate(PROFILE.joints):
        mask = 1 << (7 - joint_index)
        active_high = joint.sensor_active_level.upper() == "HIGH"
        stable_active = mask if active_high else 0
        stable_clear = 0 if active_high else mask

        # The raw high byte cannot override a debounced input state.
        assert joint_sensor_is_active((0xFF << 8) | stable_active, joint_index)
        assert not joint_sensor_is_active((0xFF << 8) | stable_clear, joint_index)


async def test_io_panel_shows_indicators_for_joints_one_through_six(user: User) -> None:
    await user.open("/")
    await wait_for_app_ready()

    user.find(marker="tab-io").click()
    await asyncio.sleep(0)

    await user.should_see("Joint limit / home inputs")
    await user.should_see(marker="joint-sensor-grid")
    for joint_number in range(1, 7):
        await user.should_see(marker=f"joint-sensor-j{joint_number}-state")
