import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import math
import pytest

ROOT=Path(__file__).resolve().parents[3]/'waldo_commander/waldo_commander'

def capture_namespace():
 tree=ast.parse((ROOT/'components/editor.py').read_text())
 cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and any(isinstance(x,ast.FunctionDef) and x.name=='capture_new_point' for x in n.body))
 fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='capture_new_point')
 ns=dict(ast=ast,math=math,is_any_program_running=lambda:False,is_any_program_recording=lambda:False,
 ui=SimpleNamespace(notify=Mock()),ui_state=SimpleNamespace(active_textarea=SimpleNamespace(value='rbt = RobotClient()\n'),capture_move_type='joints',active_robot=SimpleNamespace(joints=SimpleNamespace(count=6))),
 robot_state=SimpleNamespace(homed=True,speeds=[0]*6),
 waldoctl=SimpleNamespace(commander=SimpleNamespace(status=SimpleNamespace(connected=True,joints=SimpleNamespace(angles=[0]*6)))),
 motion_recorder=SimpleNamespace(_get_current_angles=Mock(return_value=[1,2,3,4,5,6]),capture_current_pose=Mock()))
 exec(compile(ast.Module(body=[fn],type_ignores=[]),'capture','exec'),ns)
 return ns

@pytest.mark.parametrize('mode',['joints','cartesian'])
def test_camera_always_appends_selected_mode(mode):
 ns=capture_namespace();ns['ui_state'].capture_move_type=mode
 ns['capture_new_point'](object())
 ns['motion_recorder'].capture_current_pose.assert_called_once_with(mode,append=True)

@pytest.mark.parametrize('bad',['unhomed','moving','disconnected','missing','nan','playing','recording'])
def test_capture_rejects_invalid_state(bad):
 ns=capture_namespace()
 if bad=='unhomed':ns['robot_state'].homed=False
 if bad=='moving':ns['robot_state'].speeds[1]=.02
 if bad=='disconnected':ns['waldoctl'].commander.status.connected=False
 if bad=='missing':ns['waldoctl'].commander.status.joints.angles=[]
 if bad=='nan':ns['motion_recorder']._get_current_angles.return_value[0]=float('nan')
 if bad=='playing':ns['is_any_program_running']=lambda:True
 if bad=='recording':ns['is_any_program_recording']=lambda:True
 ns['capture_new_point'](object())
 ns['motion_recorder'].capture_current_pose.assert_not_called()
 ns['ui'].notify.assert_called_once()

def test_camera_records_joint_angles_not_cartesian_pose(monkeypatch):
 from waldo_commander.services import motion_recorder as mod
 recorder=mod.MotionRecorder()
 monkeypatch.setattr(recorder,'_get_current_angles',lambda:[1,2,3,4,5,6])
 monkeypatch.setattr(recorder,'_get_wrf_pose',lambda:[100,200,300,40,50,60])
 monkeypatch.setattr(mod,'waldoctl',SimpleNamespace(commander=SimpleNamespace(settings=SimpleNamespace(jog=SimpleNamespace(speed=70,accel=40)))))
 joint=recorder.current_pose_snippet('joints');line=recorder.current_pose_snippet('cartesian')
 assert joint=='rbt.move_j([1.00, 2.00, 3.00, 4.00, 5.00, 6.00], speed=0.7, accel=0.4)'
 assert 'move_l([100.000, 200.000, 300.000' in line

def test_append_preserves_existing_point_despite_cursor_on_it(monkeypatch):
 from waldo_commander.services import motion_recorder as mod
 from waldo_commander.components.editor_decorations import decorations
 textarea=SimpleNamespace(value='rbt = RobotClient()\nrbt.move_j([1,2,3,4,5,6])\n')
 original=textarea.value
 monkeypatch.setattr(mod,'ui_state',SimpleNamespace(active_textarea=textarea))
 monkeypatch.setattr(mod,'active_cursor_line',lambda:2)
 monkeypatch.setattr(mod,'advance_active_cursor',Mock())
 monkeypatch.setattr(decorations,'flash_editor_lines',Mock())
 recorder=mod.MotionRecorder()
 recorder._insert_snippet('rbt.move_j([6,5,4,3,2,1])',append=True)
 recorder._insert_snippet('rbt.move_l([100,200,300,0,0,0])',append=True)
 assert textarea.value.startswith(original)
 assert textarea.value.count('rbt.move_j(')==2
 assert textarea.value.rstrip().endswith('rbt.move_l([100,200,300,0,0,0])')
 compile(textarea.value,'captured','exec')

def test_captures_stay_before_default_ready_return(monkeypatch):
 from waldo_commander.services import motion_recorder as mod
 from waldo_commander.components.editor_decorations import decorations
 ending='# Return to Ready Cartesian\nrbt.move_j(angles=[0,30,30,53,-170,30], speed=0.5, accel=0.5, r=0, wait=True)\n'
 textarea=SimpleNamespace(value='rbt = RobotClient()\n\n'+ending)
 monkeypatch.setattr(mod,'ui_state',SimpleNamespace(active_textarea=textarea))
 monkeypatch.setattr(mod,'active_cursor_line',lambda:999)
 monkeypatch.setattr(mod,'advance_active_cursor',Mock())
 monkeypatch.setattr(decorations,'flash_editor_lines',Mock())
 recorder=mod.MotionRecorder()
 recorder._insert_snippet('rbt.move_j([1,2,3,4,5,6])',append=True)
 recorder._insert_snippet('rbt.move_j([6,5,4,3,2,1])',append=True)
 recorder._insert_snippet('time.sleep(1)')
 assert textarea.value.endswith(ending)
 assert textarea.value.index('[1,2,3,4,5,6]') < textarea.value.index('[6,5,4,3,2,1]') < textarea.value.index('# Return')
 compile(textarea.value,'captures','exec')
