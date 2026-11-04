from pathlib import Path
import ast
from types import SimpleNamespace, ModuleType
from unittest.mock import Mock
import sys
import pytest

ROOT=Path(__file__).resolve().parents[3]

def test_recording_template_requires_ready_without_home():
    p=ROOT/'waldo_commander/waldo_commander/components/simulation_engine.py'
    fn=next(n for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='default_python_snippet')
    ns={'ui_state':SimpleNamespace(active_robot=SimpleNamespace(backend_package='parol6'))}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(p),'exec'),ns)
    source=ns['default_python_snippet']()
    compile(source,'template','exec')
    assert 'rbt.home(' not in source
    assert 'not status.homed' in source
    assert 'PROFILE.default_work_pose_deg' in source

@pytest.mark.parametrize('fails',[False,True])
def test_bootstrap_closes_bare_client_even_on_failure(tmp_path,monkeypatch,fails):
    from waldo_commander.services import stepping_bootstrap as boot
    from waldo_commander.services import stepping_client as stepping
    backend=ModuleType('test_recording_backend')
    client=Mock(); backend.RobotClient=Mock(return_value=client)
    monkeypatch.setitem(sys.modules,backend.__name__,backend)
    monkeypatch.setenv('WALDO_BACKEND_PACKAGE',backend.__name__)
    monkeypatch.setenv('WALDO_STEP_SESSION','test_cleanup')
    monkeypatch.setattr(stepping,'StepIO',Mock())
    p=tmp_path/'script.py';p.write_text('from test_recording_backend import RobotClient\nrbt=RobotClient()\n'+("raise RuntimeError('original motion failure')\n" if fails else ''))
    monkeypatch.setattr(sys,'argv',['bootstrap',str(p)])
    if fails:
        with pytest.raises(RuntimeError,match='original motion failure'):boot.main()
    else:boot.main()
    client.close.assert_called_once()
    client.wait_command.assert_not_called()

def test_close_does_not_flush_failed_blend():
    from waldo_commander.services.stepping_client import SteppingClientWrapper
    client=Mock();wrapper=SteppingClientWrapper(client,Mock())
    wrapper._in_blend=True;wrapper._last_blend_index=42
    wrapper.close()
    client.close.assert_called_once();client.wait_command.assert_not_called()
