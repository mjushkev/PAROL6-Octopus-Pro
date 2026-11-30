"""Approved audit regressions. Fake transports only; no live host or UI server."""
import ast
import asyncio
from collections import deque
from dataclasses import replace
import json
import logging
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[5]
UI = ROOT / "SOFTWARE-FIRMWARE/windows/waldo_commander/waldo_commander"


def ui_code(relative, name, **namespace):
    """Execute the production class/function without starting NiceGUI's app."""
    tree = ast.parse((UI / relative).read_text())
    node = next(n for n in tree.body if getattr(n, "name", None) == name)
    module = ast.Module(body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0), node], type_ignores=[])
    namespace.update(asyncio=asyncio, Path=Path, logger=logging.getLogger(name))
    exec(compile(ast.fix_missing_locations(module), str(UI / relative), "exec"), namespace)
    return namespace[name]


def test_failed_planner_invalidates_late_segments():
    from parol6.server.segment_player import SegmentPlayer
    from parol6.server.motion_planner import ErrorSegment, TrajectorySegment
    from parol6.server.state import ControllerState
    from parol6.utils.error_catalog import make_error
    from parol6.utils.error_codes import ErrorCode
    queue = deque()
    planner = Mock(poll_segment=lambda: queue.popleft() if queue else None)
    player = SegmentPlayer(planner)
    state = ControllerState()
    state.next_command_index = 4
    queue.append(ErrorSegment(1, make_error(ErrorCode.MOTN_TICK_FAILED, detail="test")))
    assert not player.tick(state)
    queue.append(TrajectorySegment(3, np.ones((2, 6), dtype=np.int32), .02))
    assert not player.tick(state)
    assert not player.active
    assert state.queued_segments == 0
    planner.cancel.assert_called_once()


@pytest.mark.parametrize("method,args", [("move_j", ([0]*6,)), ("move_l", ([0]*6,))])
def test_blocking_motion_rejects_completion_timeout(method, args):
    from parol6.client.async_client import AsyncRobotClient
    client = object.__new__(AsyncRobotClient)
    client._send = AsyncMock(return_value=7)
    client.wait_command = AsyncMock(return_value=False)
    with pytest.raises(TimeoutError, match="Command 7"):
        asyncio.run(getattr(client, method)(*args, wait=True, speed=.5))


def test_step_wrapper_does_not_emit_complete_after_timeout():
    from waldo_commander.services.stepping_client import SteppingClientWrapper
    client = Mock(move_j=Mock(return_value=7), wait_command=Mock(return_value=False))
    io = Mock(check_should_pause=Mock(return_value=False))
    wrapped = SteppingClientWrapper(client, io)
    with pytest.raises(TimeoutError):
        wrapped.move_j([0]*6)
    assert io.emit_event.call_args_list == [(("start", "move_j"),)]
    io.increment_step_count.assert_not_called()


def test_missing_control_file_never_releases_a_step(tmp_path):
    from waldo_commander.services.stepping_client import StepIO
    io = StepIO("audit-offline")
    io._control_file = tmp_path / "absent.json"
    with pytest.raises(RuntimeError, match="session disappeared"):
        io._step_released()


def test_same_tool_reselection_resets_live_and_dry_run_offsets():
    from parol6.server.state import ControllerState
    from parol6.client.dry_run_client import DryRunRobotClient
    state = ControllerState()
    state.set_tool("NONE")
    state._tcp_offset_m = (0, 0, .08)
    state.set_tool("NONE")
    assert state.tcp_offset_m == (0, 0, 0)
    client = DryRunRobotClient()
    client.select_tool("NONE")
    client.set_tcp_offset(0, 0, 80)
    client.select_tool("NONE")
    assert client.tcp_offset() == [0, 0, 0]
    assert client.state.tcp_offset_m == (0, 0, 0)


def test_preview_seeds_tool_and_tcp_before_first_command():
    from parol6.client.dry_run_client import DryRunRobotClient
    from waldo_commander.services.path_preview_client import PathPreviewClient
    preview = PathPreviewClient(DryRunRobotClient, initial_tool=("NONE", ""), initial_tcp_mm=[0, 0, 80])
    assert preview.tcp_offset() == [0, 0, 80]
    assert preview._client.state.tcp_offset_m == (0, 0, .08)
    assert preview._client._planner.state.tcp_offset_m == (0, 0, .08)


def test_preview_completion_never_selects_live_tool():
    tool = NS(segment_index=-1, tool_key="NONE", variant_key="")
    tab = NS(id="test", dry_run=NS(tool_selections=[tool]))
    live = NS(select_tool=AsyncMock())
    scene = Mock()
    cls = ui_code("components/simulation_engine.py", "SimulationEngine",
                  waldoctl=NS(commander=NS(programs=NS(active_id="test", get=lambda key: tab))),
                  ui_state=NS(textareas_by_tab={"test": NS(value="pass")}, urdf_scene=scene,
                              control_panel=NS(client=live)),
                  robot_state=NS(homed=True), playback=NS(snapshot_joints_to=Mock(),
                  sim_loading_progress=None, on_simulation_complete=Mock()),
                  path_visualizer=NS(update_path_visualization=AsyncMock(return_value=None)),
                  UNCHANGED="unchanged", decorations=Mock(), manual_jog_active=lambda: False)
    asyncio.run(cls().run_simulation("test"))
    live.select_tool.assert_not_called()
    scene.apply_tool_everywhere.assert_not_called()
    scene.apply_tool.assert_called_once_with("NONE", variant_key=None)


def test_preview_budget_interrupts_during_collection():
    from waldo_commander.services.preview_budget import PreviewBudget, PreviewLimit
    items = PreviewBudget(3).collector()
    with pytest.raises(PreviewLimit):
        for index in range(10000):
            items.append(index)
    assert items == [0, 1, 2]


def test_preview_full_geometry_and_timing_comparison():
    from waldoctl import PathSegment
    from dataclasses import asdict
    visualizer = ui_code("services/path_visualizer.py", "PathVisualizer", asdict=asdict)
    a = PathSegment(color="#fff", is_valid=True, line_number=1, points=[(0, 0, 0), (1, 1, 0), (2, 0, 0)])
    b = replace(a, points=[(0, 0, 0), (1, -1, 0), (2, 0, 0)])
    assert not visualizer._segments_match([a], [b])
    assert not visualizer._segments_match([a], [replace(a, estimated_duration=42)])
    fingerprint = ui_code("services/urdf_scene/urdf_scene.py", "_segment_fingerprint")
    assert fingerprint([a], 0, 0) != fingerprint([b], 0, 0)


def test_toppra_failure_never_falls_back_to_linear(monkeypatch):
    from parol6.motion import trajectory as t
    monkeypatch.setattr(t.algo, "TOPPRA", Mock(side_effect=RuntimeError("infeasible")))
    builder = t.TrajectoryBuilder(t.JointPath(np.array([[0]*6, [.1]*6])), "toppra")
    with pytest.raises(RuntimeError, match="Constrained trajectory planning failed"):
        builder._build_toppra_trajectory()


def test_failed_save_keeps_tab_and_original_file(tmp_path, monkeypatch):
    import os
    import tempfile
    cls = ui_code("components/file_operations.py", "FileOperationsMixin", ui=Mock(), os=os, tempfile=tempfile)
    editor = cls()
    editor.PROGRAM_DIR = tmp_path / "programs"
    editor._update_dirty_dot = Mock()
    editor._do_close_tab = Mock()
    target = tmp_path / "external" / "example.py"
    target.parent.mkdir()
    target.write_text("original")
    tab = NS(filename="example.py", file_path=str(target), source="edited", mark_saved=Mock())
    dialog = Mock()
    monkeypatch.setattr(Path, "replace", Mock(side_effect=PermissionError("locked")))
    asyncio.run(editor._save_tab_and_close(tab, dialog))
    assert target.read_text() == "original"
    tab.mark_saved.assert_not_called()
    dialog.close.assert_not_called()
    editor._do_close_tab.assert_not_called()
    monkeypatch.undo()
    assert asyncio.run(editor._save_tab(tab))
    assert target.read_text() == "edited"
    assert not editor.PROGRAM_DIR.exists()


def test_program_stop_orders_producer_then_final_ack_then_cleanup():
    events = []
    async def stop(): events.append("stop"); return 1
    async def reap(handle): events.append("reap")
    cls = ui_code("components/script_execution.py", "ScriptExecutionController",
                  waldoctl=NS(commander=NS(client=NS(stop=stop))), stop_script=reap)
    owner = cls()
    owner.script_handle = {"proc": Mock()}
    owner.signal_pause = lambda: events.append("pause")
    owner._reset_state = lambda: events.append("cleanup")
    asyncio.run(owner._stop_locked())
    assert events == ["pause", "stop", "reap", "stop", "cleanup"]


def test_stop_failure_retains_ownership_and_ipc():
    cls = ui_code("components/script_execution.py", "ScriptExecutionController",
                  waldoctl=NS(commander=NS(client=NS(stop=AsyncMock(return_value=0)))), stop_script=AsyncMock())
    owner = cls()
    handle = {"proc": Mock()}
    owner.script_handle = handle
    owner._reset_state = Mock()
    with pytest.raises(RuntimeError, match="not confirmed"):
        asyncio.run(owner._stop_locked())
    assert owner.script_handle is handle
    owner._reset_state.assert_not_called()


def test_duplicate_play_is_reserved_before_await():
    cls = ui_code("components/script_execution.py", "ScriptExecutionController", ui=Mock(), is_any_program_running=lambda: False)
    async def exercise():
        owner = cls()
        entered, release = asyncio.Event(), asyncio.Event()
        launches = []
        async def launch(paused):
            launches.append(paused)
            entered.set()
            await release.wait()
        owner._start_locked = launch
        first = asyncio.create_task(owner.start())
        await entered.wait()
        await owner.start()
        release.set()
        await first
        assert launches == [False]
    asyncio.run(exercise())


def test_effective_calibration_mismatch_rejects_connection(monkeypatch):
    from parol6.hardware_profile import PROFILE
    from parol6.protocol.octopus_buffered import crc32c, calibration_fingerprint
    from parol6.protocol.octopus_simulator import BufferedControllerSimulator
    from parol6.server.transports.octopus_buffered_transport import OctopusBufferedTransport
    from tests.unit.test_octopus_buffered_transport import install_fake
    joints = json.loads(PROFILE.path.read_text())["joints"]
    assert calibration_fingerprint(joints) == 0x35C6EEA7
    joints[1]["home_raw"] = "+"
    sim = BufferedControllerSimulator(profile_crc32c=crc32c(PROFILE.path.read_bytes()),
                                      calibration_crc32c=calibration_fingerprint(joints))
    install_fake(monkeypatch, sim)
    transport = OctopusBufferedTransport(port="FAKE")
    assert not transport.connect()
    assert not sim.handshake_complete


def test_disconnected_mode_switch_is_not_success(monkeypatch):
    monkeypatch.setenv("PAROL6_FAKE_SERIAL", "1")
    import threading
    from parol6.server import transport_manager as tm
    manager = tm.TransportManager(threading.Event())
    disconnected = Mock(is_connected=Mock(return_value=False))
    manager.transport = disconnected
    monkeypatch.setattr(tm, "create_and_connect_transport", lambda **kw: disconnected)
    assert manager.switch_simulator_mode(False)[0] is False
    assert manager.switch_to_port("FAKE") is False


def test_jog_acceleration_fraction_changes_actual_ramp():
    from tests.unit.test_joint_jog_reference import state_at
    from parol6.config import LIMITS
    from parol6.commands.basic_commands import JogJCommand
    from parol6.protocol.wire import JogJCmd
    def ramp(accel):
        state = state_at(LIMITS.joint.position.deg.mean(axis=1))
        command = JogJCommand(JogJCmd(speeds=[.8, 0, 0, 0, 0, 0], duration=10, accel=accel))
        command.do_setup(state)
        initial = state.Position_in.copy()
        for _ in range(10):
            command.execute_step(state)
        return state.Position_out[0] - initial[0]
    assert ramp(.2) < ramp(.8)


@pytest.mark.parametrize("homed,connected,age,override,expected", [
    (True, True, .1, False, True), (False, True, .1, False, False),
    (True, False, .1, False, False), (True, True, 2, False, False),
    (True, True, .1, True, False),
])
def test_home_output_uses_only_trusted_position(homed, connected, age, override, expected):
    import time
    status = NS(connected=connected, last_update=time.time()-age, editing_mode=False,
                joints=NS(angles=NS(deg=[0]*6)))
    automation = NS(home_output_enabled=True, _home_out_on=not expected,
                    _home_write_inflight=False, home_tolerance_deg=.1)
    writes = []
    tick = ui_code("main.py", "_home_output_tick", np=np, time=time,
                   waldoctl=NS(commander=NS(status=status)), automation_state=automation,
                   robot_state=NS(homed=homed), playback_coordination=NS(sim_pose_override=override),
                   ui_state=NS(active_robot=NS(digital_outputs=2, joints=NS(home=NS(deg=[0]*6)))),
                   HOME_OUTPUT_HYSTERESIS_DEG=.1,
                   _write_home_output=lambda value: writes.append(value),
                   background_tasks=NS(create=lambda *a, **kw: None))
    tick()
    assert writes == [int(expected)]


def test_mcp_approval_identity_includes_parameters_and_mode():
    import json
    identities = []
    status = NS(simulator_active=False)
    gate = ui_code("mcp/tools/control.py", "require_actuation", json=json,
                   require_control=lambda: None, control_mode=lambda: NS(auto_approves_motion=False),
                   waldoctl=NS(commander=NS(status=status)), require_action_approval=identities.append)
    gate("move", speed=.5, accel=.2)
    gate("move", speed=.5, accel=.8)
    gate("run", source_sha256="original", program_id="a")
    gate("run", source_sha256="edited", program_id="a")
    status.simulator_active = True
    gate("move", speed=.5, accel=.2)
    assert len(set(identities)) == 5


def test_mcp_joint_move_passes_complete_action_to_approval():
    received = []
    move = ui_code("mcp/tools/motion.py", "move_j",
                   mcp=NS(tool=lambda **kw: lambda function: function),
                   require_actuation=lambda description, **parameters: received.append(parameters),
                   waldoctl=NS(commander=NS(client=NS(move_j=AsyncMock(return_value=1)))),
                   _dispatched=lambda value, verb: value)
    asyncio.run(move([0]*6, speed=.7, accel=.3, wait=True))
    assert received == [dict(angles=[0]*6, speed=.7, accel=.3, wait=True)]


def test_mode_switch_does_not_disconnect_without_stop_ack():
    from tests.unit.test_stop_and_ready import controller_stub
    from parol6.server.state import ControllerState
    from parol6.commands.system_commands import SimulatorCommand
    from parol6.protocol.wire import SimulatorCmd
    controller = controller_stub()
    controller._transport_mgr.is_connected.return_value = True
    controller._transport_mgr.priority_stop.return_value = False
    state = ControllerState()
    state.Homed_in.fill(1)
    controller._handle_system_command(SimulatorCommand(SimulatorCmd(on=False)), state, ("FAKE", 0))
    controller._transport_mgr.switch_simulator_mode.assert_not_called()
    controller._reply_ok.assert_not_called()
    assert not state.Homed_in.any()


def test_disposable_preview_preserves_tcp_and_bounds_infinite_collection():
    from waldo_commander.services.isolated_preview import run_preview
    program = '''from parol6 import RobotClient
rbt = RobotClient()
assert rbt.tcp_offset() == [0, 0, 80]
while True:
    rbt.select_tool("NONE")
'''
    result = asyncio.run(run_preview((program, None, 5, "parol6", None, None, None, ("NONE", ""), True, [0, 0, 80]), timeout=30))
    assert result["truncated"]
    assert "limit" in result["error"]
    assert len(result["tool_selections"]) == 5


@pytest.mark.skipif(__import__("sys").platform != "win32", reason="Windows process-tree regression")
def test_stop_reaps_windows_launcher_and_child(tmp_path):
    import sys
    import psutil
    from waldo_commander.services.script_runner import stop_script
    async def exercise():
        marker = tmp_path / "child.pid"
        script = tmp_path / "producer.py"
        script.write_text("import subprocess,sys,time\nfrom pathlib import Path\n"
                          "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'])\n"
                          f"Path({str(marker)!r}).write_text(str(p.pid))\n"
                          "time.sleep(60)\n")
        proc = await asyncio.create_subprocess_exec(sys.executable, str(script), creationflags=0x08000000)
        handle = dict(proc=proc, stdout_task=asyncio.create_task(asyncio.sleep(0)), stderr_task=asyncio.create_task(asyncio.sleep(0)))
        try:
            for _ in range(100):
                if marker.exists(): break
                await asyncio.sleep(.05)
            assert marker.exists()
            child = psutil.Process(int(marker.read_text()))
            await stop_script(handle)
            assert proc.returncode is not None
            assert not child.is_running()
        finally:
            if proc.returncode is None:
                await stop_script(handle)
    asyncio.run(exercise())


@pytest.mark.skipif(__import__("sys").platform != "win32", reason="Windows job regression")
def test_stop_job_reaps_child_after_parent_exits(tmp_path):
    import sys
    import psutil
    from waldo_commander.services.script_runner import stop_script
    from waldo_commander.services.windows_process_job import create_process_job
    async def exercise():
        marker = tmp_path / "child.pid"
        script = tmp_path / "parent.py"
        script.write_text("import subprocess,sys,time\nfrom pathlib import Path\n"
                          "time.sleep(.3)\n"
                          "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'])\n"
                          f"Path({str(marker)!r}).write_text(str(p.pid))\n")
        job = create_process_job()
        proc = await asyncio.create_subprocess_exec(sys.executable, str(script), creationflags=0x08000000)
        job.assign(proc.pid)
        handle = dict(proc=proc, job=job, stdout_task=asyncio.create_task(asyncio.sleep(0)), stderr_task=asyncio.create_task(asyncio.sleep(0)))
        try:
            for _ in range(100):
                if marker.exists() and proc.returncode is not None: break
                await asyncio.sleep(.05)
            assert proc.returncode == 0
            child = psutil.Process(int(marker.read_text()))
            await stop_script(handle)
            for _ in range(100):
                if not child.is_running(): break
                await asyncio.sleep(.01)
            assert not child.is_running()
        finally:
            job.close()
    asyncio.run(exercise())
