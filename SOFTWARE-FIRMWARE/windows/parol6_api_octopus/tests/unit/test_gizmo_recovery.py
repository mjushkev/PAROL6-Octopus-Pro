"""Offline live-stream boundary and UI lifecycle regressions."""
import ast
import asyncio
import inspect
import time
from contextlib import nullcontext
import logging
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, AsyncMock

import numpy as np
import pytest

from parol6.commands import servo_commands as servo
from parol6.commands.base import ExecutionStatusCode
from parol6.hardware_profile import PROFILE
from parol6.config import deg_to_steps
from parol6.protocol.wire import ServoLCmd, CommandCode
from parol6.protocol.octopus_buffered import ControllerState as FW, Fault
from parol6.server.state import ControllerState
from tests.unit.test_gravity_fault_recovery import session, frame, publish


def test_boundary_closes_stream_and_next_valid_target_works(monkeypatch):
    state = ControllerState()
    state.enabled = True
    state.Homed_in.fill(1)
    deg_to_steps(PROFILE.default_work_pose_deg, state.Position_in)
    command = servo.ServoLCommand(ServoLCmd(pose=[100, 200, 300, 0, 0, 0]))
    command.setup(state)
    solve = Mock(return_value=SimpleNamespace(success=False, q=None, violations='J6 would leave safe zone'))
    monkeypatch.setattr(servo, 'solve_ik', solve)
    before = state.Position_out.copy()
    assert command.execute_step(state) == ExecutionStatusCode.FAILED
    assert state.Command_out == CommandCode.IDLE
    np.testing.assert_array_equal(state.Position_out, before)
    assert state.enabled and state.Homed_in.all()
    assert 'Reach limit:' in str(state.error)
    assert not state.cartesian_streaming_executor.active
    assert solve.call_args.kwargs['streaming'] is True
    # A fresh valid request is accepted with no Reset/Home and no dead CSE.
    solve.return_value = SimpleNamespace(success=True, q=np.deg2rad(PROFILE.default_work_pose_deg), violations=None)
    valid = servo.ServoLCommand(ServoLCmd(pose=[100, 200, 300, 0, 0, 0]))
    valid.setup(state)
    assert valid.execute_step(state) != ExecutionStatusCode.FAILED
    assert state.enabled and state.Homed_in.all()


def test_boundary_finish_preserves_reference_and_accepts_new_stream(monkeypatch):
    sim, serial, transport = session(monkeypatch)
    frame(transport, CommandCode.HOME)
    publish(sim, serial, transport)
    for position in range(transport.BATCH_POINTS):
        frame(transport, CommandCode.MOVE, position)
    frame(transport, CommandCode.IDLE)
    sim.advance(150)
    publish(sim, serial, transport)
    assert sim.faults == Fault.NONE
    assert sim.state & FW.HOMED and sim.state & FW.MOTORS_ENABLED
    assert transport.reference_is_valid()
    for position in range(20, 20 + transport.BATCH_POINTS):
        frame(transport, CommandCode.MOVE, position)
    frame(transport, CommandCode.IDLE)
    sim.advance(150)
    assert sim.faults == Fault.NONE
    assert sim.positions[0] == 20 + transport.BATCH_POINTS - 1


def handlers():
    path = Path(__file__).resolve().parents[3] / 'waldo_commander/waldo_commander/components/control.py'
    scope = dict(asyncio=asyncio, logger=logging.getLogger(__name__), ui=Mock(),
        motion_recorder=Mock(), ui_state=SimpleNamespace(cart_jog_timer=SimpleNamespace(active=True)))
    tree = ast.parse(path.read_text(encoding='utf-8'))
    names = ['_handle_tcp_cartesian_move_start', '_handle_tcp_cartesian_move_end', 'update_motion_error']
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in names:
            exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), 'exec'), scope)
    return scope


def panel():
    return SimpleNamespace(_tcp_drag_active=True, _tcp_drag_generation=1,
        _tcp_latest_pose=[1]*6, _tcp_last_sent_pose=None, _tcp_send_busy=False,
        _cart_pressed_axes={}, _schedule_jog_end_wait=Mock(),
        cart_jog_tick=AsyncMock(), _movement_allowed=lambda **kw: True,
        _clear_active_jog_inputs=Mock())


def test_short_drag_flushes_before_release():
    ctx, p = handlers(), panel()
    asyncio.run(ctx['_handle_tcp_cartesian_move_end'](p))
    p.cart_jog_tick.assert_awaited_once()
    assert not p._tcp_drag_active and p._tcp_latest_pose is None
    p._schedule_jog_end_wait.assert_called_once()


def test_new_drag_clears_old_target():
    ctx, p = handlers(), panel()
    ctx['_handle_tcp_cartesian_move_start'](p)
    assert p._tcp_latest_pose is None and p._tcp_drag_generation == 2


@pytest.mark.parametrize('interruption', ['stop', 'new_drag'])
def test_release_never_replays_after_interruption(interruption):
    ctx, p = handlers(), panel()
    async def run():
        p._tcp_send_busy = True
        task = asyncio.create_task(ctx['_handle_tcp_cartesian_move_end'](p))
        await asyncio.sleep(0)
        p._tcp_drag_generation += 1
        p._tcp_drag_active = interruption == 'new_drag'
        p._tcp_latest_pose = [2]*6 if p._tcp_drag_active else None
        await task
    asyncio.run(run())
    p.cart_jog_tick.assert_not_awaited()
    assert p._tcp_drag_active == (interruption == 'new_drag')


def test_async_error_is_visible_without_sending_stop_or_reset():
    ctx, p = handlers(), panel()
    ctx['update_motion_error'](p, 'Reach limit: J6')
    ctx['update_motion_error'](p, 'Reach limit: J6')
    ctx['ui'].notify.assert_called_once()
    p._clear_active_jog_inputs.assert_called_once()


def test_streaming_solver_uses_bounded_local_search(monkeypatch):
    from parol6.utils import ik
    from parol6 import PAROL6_ROBOT
    monkeypatch.setattr(ik, '_cached_robot_id', -1)
    factory = Mock(wraps=ik._IKSolver)
    monkeypatch.setattr(ik, '_IKSolver', factory)
    ik._ensure_cache(PAROL6_ROBOT.robot)
    assert factory.call_args_list[-1].kwargs['max_restarts'] == 0
    assert factory.call_args_list[-1].kwargs['max_iter'] == 6


def test_live_ik_tracks_small_valid_targets_and_recovers_after_unreachable():
    from parol6.utils.ik import solve_ik
    from parol6 import PAROL6_ROBOT
    robot = PAROL6_ROBOT.robot
    q = np.deg2rad(PROFILE.default_work_pose_deg)
    for _ in range(30):
        target_q = q + np.deg2rad([0.03, 0.02, 0.02, 0.02, 0.01, 0.02])
        result = solve_ik(robot, robot.fkine(target_q), q, streaming=True)
        assert result.success
        q = result.q.copy()
    unreachable = np.eye(4)
    unreachable[:3, 3] = [100, 100, 100]
    assert not solve_ik(robot, unreachable, q, streaming=True).success
    assert solve_ik(robot, robot.fkine(q), q, streaming=True).success


def test_scene_awaits_short_drag_release_callback():
    path = Path(__file__).resolve().parents[3] / 'waldo_commander/waldo_commander/services/urdf_scene/urdf_scene.py'
    tree = ast.parse(path.read_text(encoding='utf-8'))
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == '_handle_transform_event')
    scope = dict(inspect=inspect, logger=logging.getLogger(__name__),
                 RobotAppearanceMode=SimpleNamespace(EDITING='editing'))
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), 'exec'), scope)
    cb = AsyncMock()
    scene = SimpleNamespace(scene=Mock(), _appearance_mode='live',
                            _joint_controls_suspended=False,
                            _tcp_cartesian_move_end_callback=cb)
    asyncio.run(scope['_handle_transform_event'](scene, SimpleNamespace(object_name='tcp:ball', type='transform_end')))
    cb.assert_awaited_once()


def test_gizmo_sends_single_flight_and_ignores_stale_completion():
    from tests.unit.test_stop_and_ready import control_method
    ctx = dict(global_phase_timer=SimpleNamespace(phase=lambda name: nullcontext()),
               _norm_speed=lambda: 0.1, _norm_accel=lambda: 0.1, time=time,
               logger=logging.getLogger(__name__), ui=Mock())
    tick = control_method('cart_jog_tick', ctx)
    p = panel()
    p.JOG_TICK_S = 0.1
    p.CADENCE_WARN_WINDOW = 1
    p.CADENCE_TOLERANCE = 0.1
    p._cart_cadence = Mock()
    p._get_first_pressed_axis = lambda: None
    async def run():
        release = asyncio.Event()
        async def send(*a, **kw):
            await release.wait()
            return 1
        p.client = SimpleNamespace(servo_l=AsyncMock(side_effect=send))
        first = asyncio.create_task(tick(p))
        await asyncio.sleep(0)
        await tick(p)
        assert p.client.servo_l.await_count == 1
        p._tcp_drag_generation += 1  # Stop/Home/new drag supersedes request
        p._tcp_latest_pose = None
        p._tcp_drag_active = False
        release.set()
        await first
        assert p._tcp_last_sent_pose is None and not p._tcp_send_busy
    asyncio.run(run())
