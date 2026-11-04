"""Offline joint hold/step input state regressions; no controller process."""
import ast
import asyncio
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock


def setup(mode):
    source = Path(__file__).parents[1] / 'waldo_commander/components/control.py'
    tree = ast.parse(source.read_text(encoding='utf-8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'ControlPanel')
    method = next(n for n in cls.body if isinstance(n, ast.AsyncFunctionDef) and n.name == 'set_joint_pressed')
    timer = NS(active=False)
    ns = dict(asyncio=asyncio, logger=Mock(), motion_recorder=Mock(),
        ui_state=NS(joint_jog_timer=timer), _norm_speed=lambda: .5, _norm_accel=lambda: .4,
        waldoctl=NS(commander=NS(status=NS(editing_mode=False,joints=NS(angles=NS(deg=[0]*6))),
            settings=NS(jog=NS(joint_step_deg=1)))))
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(source), 'exec'), ns)
    panel = NS(_joint_jog_mode=mode, _joint_step_pressed=set(), _joint_click_hold=Mock(),
        _movement_allowed=lambda **k: True, _joint_right_btns={}, _joint_left_btns={},
        _schedule_jog_end_wait=Mock(), _apply_pressed_style=Mock(), _joint_cadence=Mock(),
        _jog_pressed_pos=[False]*6, _jog_pressed_neg=[False]*6, _n_joints=6,
        _joint_step_lock=asyncio.Lock(), _safe_step_value=float, _get_joint_limits=lambda i: (-30,30),
        client=NS(move_j=AsyncMock()))
    return panel,timer,ns['set_joint_pressed']


def test_hold_starts_immediately_and_never_enqueues_click_move():
    async def run():
        p,t,f=setup('hold')
        await f(p,0,'pos',True)
        assert t.active and p._jog_pressed_pos[0]
        await f(p,0,'neg',True)
        assert not p._jog_pressed_pos[0] and p._jog_pressed_neg[0]
        await f(p,0,'neg',False)
        assert not t.active
        p.client.move_j.assert_not_awaited()
    asyncio.run(run())


def test_step_only_moves_on_real_release_and_cancel_discards_it():
    async def run():
        p,t,f=setup('step')
        await f(p,0,'pos',True)
        assert not t.active
        await f(p,0,'pos',False,cancelled=True)
        await f(p,0,'pos',False)
        p.client.move_j.assert_not_awaited()
        await f(p,0,'pos',True)
        await f(p,0,'pos',False)
        await f(p,0,'pos',False)
        p.client.move_j.assert_awaited_once()
        assert p.client.move_j.call_args.args[0][0] == 1
    asyncio.run(run())


def test_pointer_cancel_stops_hold():
    async def run():
        p,t,f=setup('hold')
        await f(p,2,'pos',True)
        await f(p,2,'pos',False,cancelled=True)
        assert not t.active and not any(p._jog_pressed_pos)
        p.client.move_j.assert_not_awaited()
    asyncio.run(run())
