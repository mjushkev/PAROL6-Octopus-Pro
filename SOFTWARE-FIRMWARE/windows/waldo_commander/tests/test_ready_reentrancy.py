import ast
import asyncio
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock


def test_ready_ignores_duplicate_until_endpoint_and_releases_after_failure():
    async def run():
        path = Path(__file__).parents[1] / 'waldo_commander/components/control.py'
        tree = ast.parse(path.read_text(encoding='utf-8'))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'ControlPanel')
        method = next(n for n in cls.body if isinstance(n, ast.AsyncFunctionDef) and n.name == 'reset_to_default')
        env = dict(waldoctl=NS(commander=NS(status=NS(editing_mode=False))),
                   ui=Mock(), logger=Mock(), motion_recorder=Mock(),
                   PROFILE=NS(default_work_pose_deg=[0,30,30,53,-170,30]),
                   _norm_speed=lambda:.5, _norm_accel=lambda:.5)
        exec(compile(ast.Module(body=[method], type_ignores=[]), str(path), 'exec'), env)
        entered, release = asyncio.Event(), asyncio.Event()
        async def move(*args, **kwargs):
            assert kwargs['wait'] is True
            assert kwargs['speed'] == .5
            assert kwargs['accel'] == .25
            entered.set()
            await release.wait()
            raise RuntimeError('endpoint fault')
        p = NS(_movement_allowed=lambda:True, _clear_active_jog_inputs=Mock(),
               client=NS(reset=AsyncMock(return_value=True), status=AsyncMock(return_value=NS(homed=False)),
                         home=AsyncMock(return_value=1), move_j=AsyncMock(side_effect=move)))
        f=env['reset_to_default']
        first=asyncio.create_task(f(p))
        await entered.wait()
        await f(p)
        p.client.reset.assert_awaited_once()
        p.client.home.assert_awaited_once()
        p.client.move_j.assert_awaited_once()
        release.set()
        await first
        assert not p._ready_in_progress
        env['motion_recorder'].record_action.assert_not_called()
        assert 'endpoint fault' in env['ui'].notify.call_args.args[0]
    asyncio.run(run())
