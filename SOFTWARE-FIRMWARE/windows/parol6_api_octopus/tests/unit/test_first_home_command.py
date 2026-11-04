"""First Home survives startup/reset; actual cancelled output stays discarded."""
from queue import Queue, Empty
import pytest
from parol6.server.motion_planner import InlineSegment
from parol6.server.segment_player import SegmentPlayer
from parol6.server.state import ControllerState
from parol6.protocol.wire import HomeCmd, CommandCode

class Planner:
    def __init__(self): self.q=Queue()
    def poll_segment(self):
        try: return self.q.get_nowait()
        except Empty: return None
    def cancel(self): pass

@pytest.mark.parametrize('reset_first',[False,True])
def test_first_home_index_zero_executes(reset_first):
    planner=Planner(); player=SegmentPlayer(planner); state=ControllerState()
    if reset_first: player.cancel(state)
    state.next_command_index=1
    planner.q.put(InlineSegment(0,HomeCmd()))
    assert player.tick(state)
    assert state.Command_out==CommandCode.HOME
    assert state.executing_command_index==0

def test_cancelled_zero_is_discarded_but_next_home_executes():
    planner=Planner(); player=SegmentPlayer(planner); state=ControllerState()
    state.next_command_index=1
    player.cancel(state)
    planner.q.put(InlineSegment(0,HomeCmd()))
    assert not player.tick(state)
    state.next_command_index=2
    planner.q.put(InlineSegment(1,HomeCmd()))
    assert player.tick(state)
    assert state.Command_out==CommandCode.HOME
    assert state.executing_command_index==1
