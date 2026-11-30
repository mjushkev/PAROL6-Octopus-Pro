"""Offline regressions for planner math and preview/jog competition."""
from types import SimpleNamespace

import numpy as np
import pytest
from pinokin import IKSolver, Robot
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from parol6 import PAROL6_ROBOT
from parol6.portable_kinematics import _error_jacobian


def test_weighted_pose_derivative_with_changed_tool():
    model = Robot(PAROL6_ROBOT.robot._urdf_path, ee_frame=PAROL6_ROBOT.robot._ee_frame)
    tool = np.eye(4)
    tool[:3, 3] = [.02, -.03, .08]
    tool[:3, :3] = Rotation.from_euler('xyz', [.2, -.3, .4]).as_matrix()
    model.set_tool_transform(tool)
    solver = IKSolver(model)
    solver.set_we([1, 2, .3, .7, 1.3, 2])
    rng = np.random.default_rng(972)
    for _ in range(100):
        q, target_q = rng.uniform(model.lower_limits, model.upper_limits, (2, 6))
        target = model.fkine(target_q)
        delta = np.eye(6) * 1e-6
        numeric = np.column_stack([(solver._error(q+d, target)-solver._error(q-d, target))/2e-6 for d in delta])
        np.testing.assert_allclose(_error_jacobian(solver, q, target), numeric, atol=2e-7, rtol=0)
    target = model.fkine(q)
    numeric = np.column_stack([(solver._error(q+d, target)-solver._error(q-d, target))/2e-6 for d in delta])
    np.testing.assert_allclose(_error_jacobian(solver, q, target), numeric, atol=2e-7, rtol=0)
    assert np.isfinite(_error_jacobian(solver, q, model.fkine(q))).all()


def test_bounded_solver_agrees_with_original_derivative(monkeypatch):
    import pinokin._core as core
    model = PAROL6_ROBOT.robot
    rng = np.random.default_rng(483)
    for _ in range(12):
        q = rng.uniform(model.lower_limits+.05, model.upper_limits-.05)
        target = model.fkine(q)
        seed = q + rng.uniform(-.02, .02, 6)
        fast = IKSolver(model, tol=1e-10, max_iter=100, max_restarts=0)
        assert fast.solve(target, seed)
        with monkeypatch.context() as original:
            original.setattr(core, 'least_squares', least_squares)
            original.setattr(Robot, '_transform', Robot._parol6_original_transform)
            reference = IKSolver(model, tol=1e-10, max_iter=100, max_restarts=0)
            assert reference.solve(target, seed)
        np.testing.assert_allclose(fast.q, reference.q, atol=2e-5, rtol=0)
        assert np.all(fast.q >= model.lower_limits)
        assert np.all(fast.q <= model.upper_limits)


def test_planner_warmup_preserves_tool():
    from parol6.server.motion_planner import warmup_cartesian_planner
    before = PAROL6_ROBOT.robot._tool.copy()
    warmup_cartesian_planner()
    np.testing.assert_array_equal(PAROL6_ROBOT.robot._tool, before)


@pytest.mark.asyncio
@pytest.mark.parametrize('timer', ['joint_jog_timer', 'cart_jog_timer'])
async def test_held_jog_suppresses_preview_even_at_zero_speed(monkeypatch, timer):
    from waldo_commander.components import simulation_engine as mod
    monkeypatch.setattr(mod, 'ui_state', SimpleNamespace(**{timer: SimpleNamespace(active=True)}))
    monkeypatch.setattr(mod, 'robot_state', SimpleNamespace(homed=True, speeds=np.zeros(6)))
    assert mod.manual_jog_active()
    # No program or GUI access is permitted while a hold is active.
    monkeypatch.setattr(mod, 'waldoctl', None)
    await mod.SimulationEngine().run_simulation('test')
