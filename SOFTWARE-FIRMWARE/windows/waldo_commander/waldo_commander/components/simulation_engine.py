"""Simulation engine: debounced + on-position-change path preview runs.

Drives the path-visualizer service off the active textarea and pushes
diagnostics / line-tooltips / target anchors straight to the ``decorations``
singleton. Calls into ``decorations`` and ``playback`` are direct rather than
listener-routed because they are imperative UI operations on a known recipient,
not state mutations — a state round-trip would be pure ceremony.
"""

from __future__ import annotations

import asyncio
import logging
import time

import numpy as np
import waldoctl
from nicegui import ui
from waldoctl import LogEntry

from waldo_commander.components.editor_decorations import decorations
from waldo_commander.components.log_panel import log_panel
from waldo_commander.components.playback import playback
from waldo_commander.services.path_visualizer import UNCHANGED, path_visualizer
from waldo_commander.services.programs import is_any_program_running
from waldo_commander.state import (
    playback_coordination,
    simulation_state,
    robot_state,
    ui_state,
)

logger = logging.getLogger(__name__)


def manual_jog_active() -> bool:
    """Held input remains active even during a zero-speed status sample."""
    return any(bool(getattr(getattr(ui_state, name, None), 'active', False))
               for name in ('joint_jog_timer', 'cart_jog_timer'))


def get_home_joints_rad() -> list[float]:
    """Get home position in radians from the active robot."""
    return ui_state.active_robot.joints.home.rad.tolist()


def default_python_snippet() -> str:
    """Initial pre-filled Python code. Bare RobotClient() follows the GUI's
    controller when run from the editor and the backend defaults standalone."""
    backend = ui_state.active_robot.backend_package
    if backend == "parol6":
        return '''import time
import sys
import math
from parol6 import RobotClient
from parol6.hardware_profile import PROFILE

rbt = RobotClient()
# Home and Ready manually before playback. Home is not the Cartesian work pose.
preview_class = getattr(sys.modules.get(
    "waldo_commander.services.path_preview_client"), "PathPreviewClient", ())
if isinstance(rbt, preview_class):
    rbt.teleport(list(PROFILE.default_work_pose_deg))
else:
    status = rbt.status()
    if (status is None or not status.homed
            or len(status.speeds) != 6
            or any(not math.isfinite(v) or abs(v) > 0.01 for v in status.speeds)
            or len(status.angles) != 6
            or any(not math.isfinite(a) or abs(a-b) > 0.5
                   for a,b in zip(status.angles, PROFILE.default_work_pose_deg))
            or rbt.queue() != []):
        rbt.close()
        raise RuntimeError("Home, then Ready Cartesian; wait until stopped before playing.")

# Capture or record moves below this line.

# Return to Ready Cartesian
rbt.move_j(angles=[0, 30, 30, 53, -170, 30], speed=0.5, accel=0.5, r=0, wait=True)
'''
    return f"""import time
from {backend} import RobotClient

rbt = RobotClient()

print("Moving to home position...")
rbt.home()

status = rbt.status()
print(f"Robot status: {{status}}")
"""


def is_default_script(content: str) -> bool:
    """Check if content matches the default script template (whitespace-insensitive)."""
    if not content:
        return False

    def normalize(s: str) -> str:
        return "".join(s.split())

    return normalize(content) == normalize(default_python_snippet())


class SimulationEngine:
    """Owns debounced + on-position-change path preview runs.

    Construction registers no listeners — call sites schedule simulations
    directly.
    """

    def __init__(self) -> None:
        self._simulation_debounce_timer: ui.timer | None = None
        self._debounce_delay: float = 1.0  # seconds of idle before running
        self._attempted_homed: dict[str, bool] = {}
        self._loading_run: object | None = None

    def cleanup(self) -> None:
        """Per-page cleanup — cancel any pending debounced simulation so it
        doesn't fire against a dead client."""
        if self._simulation_debounce_timer is not None:
            self._simulation_debounce_timer.cancel(with_current_invocation=True)
            self._simulation_debounce_timer = None

    def reset_for_test(self) -> None:
        """Restore field defaults by replaying ``__init__`` on this instance."""
        self.cleanup()
        type(self).__init__(self)

    # ---- Core simulation run ----

    async def run_simulation(self, tab_id: str | None = None) -> str | None:
        """Run the simulation for the current script.

        Resolves ``tab_id`` to the active tab when omitted, then captures
        the launching tab's textarea so post-sim decoration writes
        (diagnostics, line metadata, target anchors) land on that tab
        even if the user has switched away by the time the sim completes.
        """
        if tab_id is None:
            tab_id = waldoctl.commander.programs.active_id
        if tab_id is None:
            return None
        if manual_jog_active():
            return None

        textarea = ui_state.textareas_by_tab.get(tab_id)
        content = textarea.value if textarea else ""
        if not content:
            return None

        # Record attempted inputs even on failure; otherwise the position timer
        # endlessly retries the same rejected path after Play finishes.
        tab = waldoctl.commander.programs.get(tab_id)
        if tab is not None:
            playback.snapshot_joints_to(tab)
            self._attempted_homed[tab_id] = robot_state.homed

        loading = playback.sim_loading_progress
        loading_run = object()
        self._loading_run = loading_run
        if loading is not None:
            loading.visible = True
        try:
            error = await path_visualizer.update_path_visualization(
                content, tab_id=tab_id
            )
        finally:
            # An older cancelled run may finish cleanup after its replacement
            # starts. It must not hide the replacement's progress indicator.
            if self._loading_run is loading_run:
                self._loading_run = None
                if loading is not None and not loading.is_deleted:
                    loading.visible = False

        # Keep the starting snapshot. If the robot moved while planning, a
        # preview of the old position must be regenerated once it is stationary.
        tab = waldoctl.commander.programs.get(tab_id) if tab_id else None

        if error == UNCHANGED:
            return None

        # Gate to the active tab: a background tab's sim completing must not reset
        # the on-screen tab's playback state (same rule as the tool-selection
        # block below).
        if tab is not None and tab.id == waldoctl.commander.programs.active_id:
            playback.on_simulation_complete()

        # Only apply the script's initial tool selection when this sim's program
        # is on screen — a background tab's sim must not swap the visible scene /
        # live tool out from under the program the user switched to.
        sim_tool_selections = (
            tab.dry_run.tool_selections
            if tab is not None and tab.id == waldoctl.commander.programs.active_id
            else []
        )
        if sim_tool_selections and ui_state.urdf_scene:
            first_sel = sim_tool_selections[0]
            if first_sel.segment_index < 0:
                tool_key = first_sel.tool_key
                variant_key = first_sel.variant_key or None
                ui_state.urdf_scene.apply_tool(
                    tool_key, variant_key=variant_key
                )

        if error:
            line = f"[SIM ERROR] {error}"
            sim_tab = waldoctl.commander.programs.get(tab_id) if tab_id else None
            if sim_tab is not None:
                sim_tab.log.append(
                    LogEntry(timestamp=time.time(), stream="stderr", text=line)
                )
            if sim_tab is None or sim_tab.id == waldoctl.commander.programs.active_id:
                log_panel.push(line)

        decorations.apply_diagnostics(error, tab_id)
        decorations.push_line_metadata(tab_id)
        decorations.push_target_positions(tab_id)

        return error

    def schedule_debounced_simulation(self, tab_id: str | None = None) -> None:
        """Schedule a debounced simulation run when code changes.

        Cancels any pending *or running* simulation and schedules a new one
        after the debounce delay.  ``cancel(with_current_invocation=True)``
        aborts both the debounce sleep and an in-progress simulation
        subprocess, so edits never pile up stale simulations.
        """
        if tab_id is None:
            tab_id = waldoctl.commander.programs.active_id
        if not tab_id:
            return

        if self._simulation_debounce_timer is not None:
            logger.debug("DEBOUNCE: Cancelling pending/running simulation")
            self._simulation_debounce_timer.cancel(with_current_invocation=True)
            self._simulation_debounce_timer = None

        async def run_simulation_quietly():
            try:
                # Skip simulation for the default snippet. Checked inside the
                # debounced callback so the O(K) whitespace-normalize runs once
                # per idle window, not on every keystroke.
                tab = waldoctl.commander.programs.get(tab_id)
                if tab and is_default_script(tab.source):
                    playback.snapshot_joints_to(tab)
                    self._attempted_homed[tab_id] = robot_state.homed
                    tab.dry_run.final_joints_rad = list(get_home_joints_rad())
                    tab.dry_run.path_segments = []
                    tab.dry_run.targets = []
                    tab.dry_run.tool_actions = []
                    tab.dry_run.tool_selections = []
                    tab.dry_run.total_steps = 0
                    if tab_id == waldoctl.commander.programs.active_id:
                        simulation_state.notify_changed()
                        playback.update_scrub_segments()
                    return
                logger.debug("DEBOUNCE: Starting simulation...")
                await self.run_simulation(tab_id=tab_id)
                logger.debug("DEBOUNCE: Simulation completed successfully")
            except asyncio.CancelledError:
                logger.debug("DEBOUNCE: Simulation cancelled by newer edit")
            except Exception as e:
                logger.error("Auto-simulation failed: %s", e, exc_info=True)
                ui.notify(f"Simulation error: {e}", color="negative", timeout=3000)
            finally:
                if self._simulation_debounce_timer is my_timer:
                    self._simulation_debounce_timer = None

        logger.debug(
            "DEBOUNCE: Scheduling new timer with delay=%.3fs", self._debounce_delay
        )
        my_timer = ui.timer(self._debounce_delay, run_simulation_quietly, once=True)
        self._simulation_debounce_timer = my_timer

    async def check_position_changed(self) -> None:
        """Periodically check if robot position changed and re-run path preview."""
        active_tab = waldoctl.commander.programs.active
        is_playback_active = (
            active_tab is not None and active_tab.dry_run.playback.is_active
        )
        if (
            is_any_program_running()
            or manual_jog_active()
            or waldoctl.commander.status.editing_mode
            or self._simulation_debounce_timer is not None
            or playback_coordination.sim_pose_override
            or is_playback_active
        ):
            return
        if not active_tab or active_tab.dry_run.last_sim_joints_deg is None:
            return

        # Joint updates during homing cannot make a rejected preview valid.
        # Retry once the home reference is established and the arm has stopped.
        # Code edits still get their own preview (and may contain home()).
        if not robot_state.homed or np.any(np.abs(robot_state.speeds) > 0.01):
            return

        textarea = ui_state.active_textarea
        if not textarea or not textarea.value:
            return

        try:
            offset = await waldoctl.commander.client.tcp_offset()
            if offset is None or len(offset) != 3:
                return
        except Exception:
            return
        tool = waldoctl.commander.status.tool
        current_config = (tool.key or "NONE", tool.variant_key or "", *offset)
        # The readback can yield; do not restart a preview if Play began meanwhile.
        if is_any_program_running() or manual_jog_active() or self._simulation_debounce_timer is not None:
            return
        current_deg = waldoctl.commander.status.joints.angles.deg[
            : ui_state.active_robot.joints.count
        ]
        if (np.max(np.abs(current_deg - active_tab.dry_run.last_sim_joints_deg)) > 0.5
                or self._attempted_homed.get(active_tab.id) != robot_state.homed
                or path_visualizer.initial_configs.get(active_tab.id) != current_config):
            self.schedule_debounced_simulation()


simulation: SimulationEngine = SimulationEngine()
