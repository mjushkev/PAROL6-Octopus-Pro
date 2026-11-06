import asyncio
from types import SimpleNamespace
from unittest.mock import Mock, AsyncMock
import pytest
import numpy as np

@pytest.mark.asyncio
async def test_failed_preview_records_attempt_and_does_not_retry(monkeypatch):
    from waldo_commander.components import simulation_engine as mod
    engine = mod.SimulationEngine()
    tab = SimpleNamespace(id='test', dry_run=SimpleNamespace(last_sim_joints_deg=None,
          playback=SimpleNamespace(is_active=False), tool_selections=[]), log=[])
    programs = SimpleNamespace(active=tab, active_id='test', get=lambda key: tab)
    status = SimpleNamespace(tool=SimpleNamespace(key='NONE',variant_key=''), editing_mode=False, joints=SimpleNamespace(angles=SimpleNamespace(deg=np.zeros(6))))
    monkeypatch.setattr(mod, 'waldoctl', SimpleNamespace(commander=SimpleNamespace(programs=programs,status=status,client=SimpleNamespace(tcp_offset=AsyncMock(return_value=[0,0,0])))))
    textarea=SimpleNamespace(value='broken source')
    monkeypatch.setattr(mod, 'ui_state', SimpleNamespace(textareas_by_tab={'test':textarea},active_textarea=textarea,active_robot=SimpleNamespace(joints=SimpleNamespace(count=6))))
    monkeypatch.setattr(mod, 'robot_state', SimpleNamespace(homed=False, speeds=np.zeros(6)))
    monkeypatch.setattr(mod, 'playback_coordination', SimpleNamespace(sim_pose_override=False))
    monkeypatch.setattr(mod, 'is_any_program_running', lambda:False)
    monkeypatch.setattr(mod, 'playback', SimpleNamespace(sim_loading_progress=None,
        snapshot_joints_to=lambda t:setattr(t.dry_run,'last_sim_joints_deg',np.zeros(6)),on_simulation_complete=lambda:None))
    async def fail(*args,**kwargs): return 'Robot not homed'
    monkeypatch.setattr(mod.path_visualizer,'update_path_visualization',fail)
    monkeypatch.setattr(mod,'decorations',Mock())
    monkeypatch.setattr(mod,'log_panel',Mock())
    await engine.run_simulation('test')
    engine.schedule_debounced_simulation=Mock()
    for _ in range(10): await engine.check_position_changed()
    engine.schedule_debounced_simulation.assert_not_called()
    status.joints.angles.deg[:] = 10
    await engine.check_position_changed()
    engine.schedule_debounced_simulation.assert_not_called()
    mod.robot_state.homed=True
    mod.robot_state.speeds[:] = 1
    await engine.check_position_changed()
    engine.schedule_debounced_simulation.assert_not_called()
    mod.robot_state.speeds[:] = 0
    await engine.check_position_changed()
    engine.schedule_debounced_simulation.assert_called_once()

@pytest.mark.asyncio
async def test_preview_cancellation_reaps_process(monkeypatch):
    from waldo_commander.services import isolated_preview as mod
    class Process:
        returncode=None
        killed=False
        async def wait(self):
            if self.killed: return self.returncode
            await asyncio.Event().wait()
        def kill(self): self.killed=True; self.returncode=-1
    process=Process()
    async def create(*args,**kwargs): return process
    monkeypatch.setattr(mod.asyncio,'create_subprocess_exec',create)
    task=asyncio.create_task(mod.run_preview(('while True: pass',)))
    await asyncio.sleep(.01)
    task.cancel()
    with pytest.raises(asyncio.CancelledError): await task
    assert process.killed

@pytest.mark.asyncio
async def test_preview_timeout_reaps_process(monkeypatch):
    from waldo_commander.services import isolated_preview as mod
    class Process:
        returncode=None
        killed=False
        async def wait(self):
            if self.killed: return self.returncode
            await asyncio.Event().wait()
        def kill(self): self.killed=True; self.returncode=-1
    process=Process()
    async def create(*args,**kwargs): return process
    monkeypatch.setattr(mod.asyncio,'create_subprocess_exec',create)
    with pytest.raises(asyncio.TimeoutError): await mod.run_preview(('while True: pass',),timeout=.01)
    assert process.killed


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", [None, "Robot not homed", "cancel", "exception"])
async def test_loading_clears_for_every_outcome(monkeypatch, outcome):
    from waldo_commander.components import simulation_engine as mod
    engine = mod.SimulationEngine()
    class EmptyWidget:
        visible=False
        is_deleted=False
        def __bool__(self): return False
        def set_text(self, text): self.text=text
    loading = EmptyWidget()
    monkeypatch.setattr(mod, 'waldoctl', SimpleNamespace(commander=SimpleNamespace(
        programs=SimpleNamespace(get=lambda key:None,active_id='test'))))
    monkeypatch.setattr(mod, 'ui_state', SimpleNamespace(textareas_by_tab={
        'test':SimpleNamespace(value='pass')}))
    monkeypatch.setattr(mod, 'playback', SimpleNamespace(
        sim_loading_progress=loading))
    monkeypatch.setattr(mod,'decorations',Mock())
    monkeypatch.setattr(mod,'log_panel',Mock())
    async def simulate(*args, **kwargs):
        assert loading.visible
        if outcome=='cancel': raise asyncio.CancelledError()
        if outcome=='exception': raise RuntimeError('worker died')
        return outcome
    monkeypatch.setattr(mod.path_visualizer,'update_path_visualization',simulate)
    if outcome in ('cancel','exception'):
        with pytest.raises(asyncio.CancelledError if outcome=='cancel' else RuntimeError):
            await engine.run_simulation('test')
    else:
        await engine.run_simulation('test')
    assert not loading.visible


def test_rejected_preview_move_returns_false_and_deduplicates():
    from waldo_commander.services.path_preview_client import PathPreviewClient
    from parol6.client.dry_run_client import DryRunRobotClient
    client=PathPreviewClient(DryRunRobotClient, initial_homed=False)
    for _ in range(30):
        assert client.move_l([0,150,230,0,0,0], speed=.1, accel=.1) is False
    assert len(client.accumulated_errors)==1
    assert 'not homed' in client.accumulated_errors[0].lower()
    assert not client.segment_collector

def test_partial_preview_failure_is_not_reported_as_success():
    from waldo_commander.services.path_preview_client import PathPreviewClient
    from parol6.client.dry_run_client import DryRunRobotClient, DryRunResult
    from parol6.utils.error_catalog import make_error
    from parol6.utils.error_codes import ErrorCode
    client=PathPreviewClient(DryRunRobotClient)
    result=DryRunResult(tcp_poses=np.zeros((2,6)),end_joints_rad=np.zeros(6),duration=1,
                       error=SimpleNamespace(title='IK partial path failure'),valid=np.array([True,False]))
    client._client=SimpleNamespace(move_l=lambda *a,**k:result)
    assert client.move_l([0]*6,speed=.1) is False
    assert len(client.accumulated_errors)==1
    assert any(not s['is_valid'] for s in client.segment_collector)
