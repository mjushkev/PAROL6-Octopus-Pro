"""Endpoint feedback lag regressions; no hardware connection."""
from unittest.mock import Mock
import numpy as np
from parol6.hardware_profile import PROFILE, COMMISSIONING_MAX_DEG_S
from parol6.server.motion_planner import TrajectorySegment
from parol6.server.segment_player import SegmentPlayer
from parol6.server.state import ControllerState
from parol6.server.transports.octopus_buffered_transport import OctopusBufferedTransport
from parol6.protocol.octopus_buffered import Setpoint


def setup_player():
    planner=Mock(); planner.poll_segment.return_value=None
    player=SegmentPlayer(planner); state=ControllerState()
    target=np.array([-1298,19543,7976,2204,-5952,1214])
    samples=np.tile(target,(4,1)); samples[:,1]=[19481,19541,19542,19543]
    player._buffer.append(TrajectorySegment(command_index=7,trajectory_steps=samples,duration=.04))
    state.Position_in[:]=target
    for _ in samples: assert player.tick(state)
    state.Position_in[1]-=636
    return player,state,target


def test_endpoint_does_not_inject_a_second_acceleration():
    player,state,target=setup_player()
    transport=OctopusBufferedTransport()
    for _ in range(10):
        assert player.tick(state)
        assert not state.Speed_out.any()
        point=transport._bounded_timed_setpoint(Setpoint(tuple(state.Position_out),tuple(state.Speed_out)),tuple(target))
        assert not any(point.speeds_steps_s)
        assert np.array_equal(state.Position_out,target)
    state.Position_in[:]=target
    assert not player.tick(state)
    assert state.completed_command_index==7


def test_host_requires_timed_firmware_before_enabling_motion():
    from parol6.protocol.octopus_buffered import Capability, REQUIRED_CAPABILITIES
    assert REQUIRED_CAPABILITIES & Capability.TIMED_SAMPLE_PLAYBACK
