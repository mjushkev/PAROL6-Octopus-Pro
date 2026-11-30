"""Verify shared acceleration against the original portable FK and Jacobian."""
import numpy as np
from scipy.spatial.transform import Rotation

from pinokin import Robot
from parol6 import PAROL6_ROBOT
from waldo_commander.services import preview_kinematics as fast


def test_owner_fk_and_numerical_jacobian_agree(monkeypatch):
    reference = Robot._parol6_original_transform
    model = Robot(PAROL6_ROBOT.robot._urdf_path,
                  ee_frame=PAROL6_ROBOT.robot._ee_frame)
    rng = np.random.default_rng(503)
    poses = rng.uniform(model.lower_limits, model.upper_limits, size=(80, model.nq))
    with monkeypatch.context() as original:
        original.setattr(Robot, '_transform', reference)
        original.setattr(Robot, 'jacob0', Robot._parol6_original_jacob0)
        expected_fk = [model.fkine(q) for q in poses]
        expected_jac = [model.jacob0(q) for q in poses]
    monkeypatch.setattr(Robot, '_transform', fast._transform)
    for q, fk, jac in zip(poses, expected_fk, expected_jac):
        np.testing.assert_allclose(model.fkine(q), fk, rtol=0, atol=2e-14)
        np.testing.assert_allclose(model.jacob0(q), jac, rtol=0, atol=2e-8)
    # Tool changes must take effect immediately, not retain a cached TCP.
    tool = np.eye(4)
    tool[:3, :3] = Rotation.from_euler('xyz', [.3, -.2, .5]).as_matrix()
    tool[:3, 3] = [.1, -.03, .02]
    model.set_tool_transform(tool)
    np.testing.assert_allclose(model.fkine(poses[0]), reference(model, poses[0]), atol=2e-14)
    model.clear_tool_transform()
    np.testing.assert_allclose(model.fkine(poses[0]), expected_fk[0], atol=2e-14)


def test_mixed_joint_chain_and_reload_agree(monkeypatch):
    reference = Robot._parol6_original_transform
    # Non-unit revolute/prismatic axes and fixed transforms exercise URDF
    # behavior beyond the six revolute joints of this owner's robot.
    urdf = '''<robot name="test">
    <joint name="r" type="revolute"><parent link="base"/><child link="one"/>
    <origin xyz=".2 -.1 .3" rpy=".4 -.7 .8"/><axis xyz="1 2 3"/>
    <limit lower="-3" upper="3" velocity="1"/></joint>
    <joint name="p" type="prismatic"><parent link="one"/><child link="two"/>
    <origin xyz=".1 .2 .3" rpy=".1 .2 .3"/><axis xyz="2 -1 1"/>
    <limit lower="-.5" upper=".5" velocity="1"/></joint>
    <joint name="f" type="fixed"><parent link="two"/><child link="tip"/>
    <origin xyz="0 .1 .2" rpy=".3 .1 .2"/></joint></robot>'''
    model = Robot.from_urdf_string(urdf, 'tip')
    monkeypatch.setattr(Robot, '_transform', fast._transform)
    for a in np.linspace(-3, 3, 30):
        q = [a, a/10]
        np.testing.assert_allclose(model.fkine(q), reference(model, q), atol=2e-14)
    model._load(urdf.replace('1 2 3', '0 0 0'), 'tip')
    np.testing.assert_allclose(model.fkine([.8, .2]), reference(model, [.8, .2]), atol=2e-14)


def test_live_and_preview_share_the_verified_transform():
    assert Robot._transform is fast._transform


def test_native_backend_is_left_alone(monkeypatch):
    import pinokin
    monkeypatch.setattr(pinokin, 'Robot', type('NativeRobot', (), {}))
    assert fast.enable() is False
