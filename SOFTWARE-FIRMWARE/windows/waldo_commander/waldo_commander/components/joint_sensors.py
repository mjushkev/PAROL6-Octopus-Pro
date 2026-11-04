"""Compact, read-only indicators for the six configured joint inputs."""

from __future__ import annotations

import time
from typing import Any

from nicegui import ui
from parol6.hardware_profile import PROFILE

from waldo_commander.state import robot_state

LIVE_STATUS_MAX_AGE_S = 0.5
_ACTIVE_COLOR = "#facc15"
_CLEAR_COLOR = "#cbd5e1"
_UNKNOWN_COLOR = "#64748b"
_UNSET = object()


def joint_sensor_is_active(sensor_bits: int, joint_index: int) -> bool:
    """Decode one debounced joint input using its configured active level.

    P6B1 stores debounced electrical levels in the low byte, MSB-first, with
    J1 on input 1 through J6 on input 6. The high raw-input byte is ignored.
    """
    if not 0 <= joint_index < len(PROFILE.joints):
        raise IndexError("joint_index must identify J1 through J6")

    mask = 1 << (7 - joint_index)
    level_high = bool((int(sensor_bits) & 0xFF) & mask)
    active_high = PROFILE.joints[joint_index].sensor_active_level.upper() == "HIGH"
    return level_high == active_high


class JointSensorIndicators:
    """Update six simple active/clear indicators while the I/O tab is open."""

    def __init__(self) -> None:
        self._leds: list[Any] = []
        self._labels: list[Any] = []
        self._summary: Any | None = None
        self._timer: Any | None = None
        self._last_live: bool | None = None
        self._last_states: list[object] = [_UNSET] * len(PROFILE.joints)

    def build(self) -> None:
        with ui.column().classes("w-full gap-2").mark("joint-sensor-indicators"):
            with ui.row().classes("w-full items-center justify-between"):
                ui.label("Joint limit / home inputs").classes(
                    "text-sm font-medium"
                )
                self._summary = ui.label("NO DATA").classes(
                    "text-xs text-gray-400"
                ).mark("joint-sensor-summary")

            with ui.element("div").classes(
                "grid w-full grid-cols-3 gap-2"
            ).mark("joint-sensor-grid"):
                for joint_index, joint in enumerate(PROFILE.joints):
                    with ui.row().classes(
                        "min-h-12 items-center gap-2 rounded-md border "
                        "border-white/10 bg-white/5 px-2 py-1"
                    ):
                        led = ui.element("span").classes(
                            "h-3 w-3 shrink-0 rounded-full"
                        ).mark(f"joint-sensor-j{joint_index + 1}-led")
                        label = ui.label("—").classes(
                            "text-xs text-gray-400"
                        ).mark(f"joint-sensor-j{joint_index + 1}-state")
                        ui.label(joint.joint).classes(
                            "ml-auto text-sm font-semibold"
                        )
                        self._leds.append(led)
                        self._labels.append(label)

        self._timer = ui.timer(0.15, self._refresh, active=False)
        self._refresh()

    def set_visible(self, visible: bool) -> None:
        """Refresh immediately on open and stop polling while the tab is hidden."""
        if self._timer is None:
            return
        if visible:
            self._refresh()
        self._timer.active = visible

    def _refresh(self) -> None:
        if self._summary is None or len(self._leds) != len(PROFILE.joints):
            return

        now = time.monotonic()
        received_at = robot_state.home_sensor_status_received_at
        is_live = (
            robot_state.home_sensor_valid
            and received_at > 0.0
            and now - received_at <= LIVE_STATUS_MAX_AGE_S
        )
        if is_live != self._last_live:
            self._summary.set_text("LIVE" if is_live else "NO DATA")
            summary_color = "#94a3b8" if is_live else _UNKNOWN_COLOR
            self._summary.style(f"color: {summary_color}")
            self._last_live = is_live

        for joint_index, (led, label) in enumerate(
            zip(self._leds, self._labels)
        ):
            active = (
                joint_sensor_is_active(robot_state.home_sensor_bits, joint_index)
                if is_live
                else None
            )
            if active == self._last_states[joint_index]:
                continue
            self._last_states[joint_index] = active

            if active is None:
                label.set_text("—")
                label.style(f"color: {_UNKNOWN_COLOR}")
                led.style(
                    f"background-color: {_UNKNOWN_COLOR}; box-shadow: none"
                )
                continue

            color = _ACTIVE_COLOR if active else _CLEAR_COLOR
            label.set_text("ACTIVE" if active else "CLEAR")
            label.style(f"color: {color}")
            led.style(
                f"background-color: {color}; "
                f"box-shadow: 0 0 7px {color}66"
            )
