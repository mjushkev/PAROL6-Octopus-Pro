"""Owner RC11 home/button/model-only amendment; no hardware access."""
import ast
import asyncio
import logging
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import numpy as np
import pytest

from parol6.hardware_profile import PROFILE, MODEL_ZERO_OFFSET_DEG
from tests.unit.test_stop_and_ready import control_method


@pytest.mark.parametrize("outcome", ["success", "reset_rejected", "home_rejected", "fault", "stopped"])
def test_home_recovers_then_references_without_ready_move(outcome):
    client = SimpleNamespace(reset=AsyncMock(return_value=outcome != "reset_rejected"),
        home=AsyncMock(return_value=-1 if outcome == "home_rejected" else 1), move_j=AsyncMock())
    panel = SimpleNamespace(client=client, _movement_allowed=lambda: True,
                            _clear_active_jog_inputs=Mock(), _stop_generation=0)
    if outcome == "fault":
        client.home.side_effect = RuntimeError("switch not found")
    if outcome == "stopped":
        async def reset_then_stop():
            panel._stop_generation += 1
            return True
        client.reset.side_effect = reset_then_stop
    notices = Mock()
    context = dict(waldoctl=SimpleNamespace(commander=SimpleNamespace(status=SimpleNamespace(editing_mode=False))),
                   logger=logging.getLogger(__name__), ui=notices, motion_recorder=Mock())
    asyncio.run(control_method("send_home", context)(panel))
    client.move_j.assert_not_called()
    if outcome in ("reset_rejected", "stopped"):
        client.home.assert_not_called()
    else:
        client.home.assert_awaited_once_with(wait=True, timeout=610.0)
    if outcome in ("reset_rejected", "home_rejected", "fault"):
        assert any(call.kwargs.get("color") == "negative" for call in notices.notify.call_args_list)


def test_standby_changed_without_changing_ready_or_joint_limits():
    np.testing.assert_array_equal(PROFILE.standby_deg, [0, 0, 0, 0, -50, 0])
    np.testing.assert_array_equal(PROFILE.default_work_pose_deg, [0, 30, 30, 53, -170, 30])
    assert MODEL_ZERO_OFFSET_DEG[3] == -126.5625


def test_actual_renderer_lambda_adds_half_turn_without_mutating_joint_input():
    path = Path(__file__).resolve().parents[3] / "waldo_commander/waldo_commander/services/urdf_scene/urdf_scene.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    expression = next(node for node in ast.walk(tree) if isinstance(node, ast.Lambda)
                      and any(arg.arg == "offset" for arg in node.args.args))
    for offset in (0.0, np.pi):
        renderer = eval(compile(ast.Expression(expression), str(path), "eval"),
                        dict(joint=SimpleNamespace(axis=[0, 0, 1]),
                             visual_offset=offset, rot_joint=lambda axis, q: (axis, q)))
        q = 0.25
        assert renderer(q)[1] == q + offset
        assert q == 0.25
