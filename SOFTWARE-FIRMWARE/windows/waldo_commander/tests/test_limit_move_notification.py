"""Exercise the background limit-button callback without starting a UI/server."""
import ast
import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, MagicMock


def test_limit_error_enters_client_context_and_next_request_can_run():
    source = Path(__file__).parents[1] / 'waldo_commander/components/control.py'
    tree = ast.parse(source.read_text(encoding='utf-8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'ControlPanel')
    method = next(n for n in cls.body if isinstance(n, ast.AsyncFunctionDef) and n.name == 'go_to_joint_limit')
    context = MagicMock()
    notify = Mock(side_effect=lambda *a, **k: context.__enter__.assert_called())
    namespace = dict(waldoctl=SimpleNamespace(commander=SimpleNamespace(status=SimpleNamespace(
        editing_mode=False, joints=SimpleNamespace(angles=SimpleNamespace(deg=[0]*6))))),
        _norm_speed=lambda: .5, _norm_accel=lambda: .4, logger=Mock(), ui=SimpleNamespace(notify=notify))
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(source), 'exec'), namespace)
    panel = SimpleNamespace(_movement_allowed=lambda: True, _n_joints=6,
        _get_joint_limits=lambda i: (0, 30), _ui_client=context,
        client=SimpleNamespace(move_j=AsyncMock(side_effect=[ValueError('test rejection'), 2])))
    async def run():
        await namespace['go_to_joint_limit'](panel, 1, 'max')
        await namespace['go_to_joint_limit'](panel, 1, 'min')
    asyncio.run(run())
    notify.assert_called_once()
    assert panel.client.move_j.await_count == 2
    assert panel.client.move_j.call_args.kwargs == dict(speed=.5, accel=.4)
