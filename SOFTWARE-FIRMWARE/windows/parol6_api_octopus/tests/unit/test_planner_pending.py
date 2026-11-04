import queue
import numpy as np
from parol6.server.motion_planner import MotionPlanner, PlanCommand, InlineSegment, TrajectorySegment
from parol6.protocol.wire import DelayCmd


def test_pending_covers_planning_output_and_blended_commands():
    p = MotionPlanner()
    p._command_queue = queue.Queue()
    p._segment_queue = queue.Queue()
    for i in (1,2,3):
        p.submit(PlanCommand(command_index=i, params=DelayCmd(seconds=0.1)))
    assert p.pending
    assert p.poll_segment() is None
    assert p.pending
    p._segment_queue.put(TrajectorySegment(1, np.zeros((2,6),dtype=np.int32), .01, blend_consumed_indices=[2]))
    p.poll_segment()
    assert p.pending
    p._segment_queue.put(InlineSegment(3, DelayCmd(seconds=.1)))
    p.poll_segment()
    assert not p.pending
    p.submit(PlanCommand(command_index=4, params=DelayCmd(seconds=.1)))
    p.cancel()
    assert not p.pending
    p.submit(PlanCommand(command_index=5, params=DelayCmd(seconds=.1)))
    p._segment_queue.put(InlineSegment(4, DelayCmd(seconds=.1)))
    p.poll_segment()
    assert p.pending  # stale cancelled output cannot clear new work

def test_commands_accepted_before_playback_preserve_predicted_endpoint():
    import ast
    from pathlib import Path
    from types import SimpleNamespace as NS
    from parol6.config import deg_to_steps
    from parol6.hardware_profile import PROFILE
    from parol6.protocol.wire import MoveJCmd
    from parol6.server.motion_planner import PlannerWorker
    tree = ast.parse((Path(__file__).parents[2] / 'parol6/server/controller.py').read_text(encoding='utf-8'))
    assignment = next(n for n in ast.walk(tree) if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == 'segment_idle' for t in n.targets))
    condition = compile(ast.Expression(assignment.value), '<controller idle>', 'eval')
    p = MotionPlanner()
    p._command_queue, p._segment_queue = queue.Queue(), queue.Queue()
    controller = NS(_planner=p, _segment_player=NS(active=False))
    home = np.zeros(6, dtype=np.int32)
    deg_to_steps(np.array(PROFILE.standby_deg), home)
    for index in (1,2):
        idle = eval(condition, {'self':controller})
        p.submit(PlanCommand(command_index=index,
                 params=MoveJCmd(angles=list(PROFILE.default_work_pose_deg), speed=.25, accel=.25),
                 position_in=home.copy() if idle else None, homed=True if idle else None))
    output=queue.Queue()
    worker=PlannerWorker(output)
    worker.process_command(p._command_queue.get_nowait())
    first=output.get_nowait()
    worker.process_command(p._command_queue.get_nowait())
    second=output.get_nowait()
    assert isinstance(first, TrajectorySegment)
    assert isinstance(second, TrajectorySegment)
    np.testing.assert_array_equal(second.trajectory_steps[0], first.trajectory_steps[-1])
    np.testing.assert_array_equal(second.trajectory_steps[-1], first.trajectory_steps[-1])
