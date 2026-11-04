import numpy as np
import pytest
from parol6.commands.basic_commands import JogJCommand
from parol6.protocol.wire import JogJCmd
from parol6.server.state import ControllerState
from parol6.config import LIMITS, deg_to_steps, INTERVAL_S


def state_at(angles):
    s=ControllerState()
    s.Homed_in[:]=1
    deg_to_steps(np.array(angles),s.Position_in)
    return s


def check_samples(samples):
    samples=np.array(samples,dtype=np.int64)
    assert np.all(samples>=LIMITS.joint.position.steps[:,0])
    assert np.all(samples<=LIMITS.joint.position.steps[:,1])
    delta=np.diff(samples,axis=0)
    assert np.all(np.abs(delta)<=LIMITS.joint.hard.velocity_steps*INTERVAL_S+1.000001)
    assert np.all(np.abs(np.diff(delta,axis=0))<=LIMITS.joint.hard.acceleration_steps*INTERVAL_S**2+2.000001)


@pytest.mark.parametrize('axis',range(6))
@pytest.mark.parametrize('direction',[-1,1])
def test_jog_brakes_before_limit_with_delayed_feedback(axis,direction):
    a=LIMITS.joint.position.deg.mean(axis=1)
    a[axis]=LIMITS.joint.position.deg[axis,1 if direction>0 else 0]-direction*2
    s=state_at(a)
    speeds=[0.]*6
    speeds[axis]=direction
    c=JogJCommand(JogJCmd(speeds=speeds,duration=100))
    c.do_setup(s)
    samples=[s.Position_in.copy()]
    for tick in range(130):
        if tick%5==0: c.do_setup(s)  # held-button refresh must not reset motion
        c.execute_step(s)
        samples.append(s.Position_out.copy())
        s.Position_in[:]=samples[max(0,len(samples)-13)]
    check_samples(samples)
    assert abs(samples[-1][axis]-LIMITS.joint.position.steps[axis,1 if direction>0 else 0])<=1


def test_new_jog_discards_cancelled_executor_but_refresh_preserves_continuity():
    s=state_at(LIMITS.joint.position.deg.mean(axis=1))
    se=s.streaming_executor
    se.sync_position(np.zeros(6))
    se.set_jog_velocity(np.ones(6)*.2)
    for _ in range(20): se.tick()
    c=JogJCommand(JogJCmd(speeds=[.5,0,0,0,0,0],duration=100))
    samples=[s.Position_in.copy()]
    for _ in range(50):
        c.do_setup(s)
        c.execute_step(s)
        samples.append(s.Position_out.copy())
        # Feedback deliberately stationary: refreshing must not rewind state.
    check_samples(samples)
    assert samples[-1][0]>samples[0][0]+100

def test_release_and_reverse_stay_continuous():
    s=state_at(LIMITS.joint.position.deg.mean(axis=1))
    c=JogJCommand(JogJCmd(speeds=[.8]*6,duration=100))
    c.do_setup(s)
    samples=[s.Position_in.copy()]
    for tick in range(180):
        if tick in (40,80):
            c.assign_params(JogJCmd(speeds=([-.8]*6 if tick==40 else [0.]*6),duration=100))
            c.do_setup(s)
        c.execute_step(s)
        samples.append(s.Position_out.copy())
        s.Position_in[:]=samples[max(0,len(samples)-13)]
    check_samples(samples)
    np.testing.assert_array_equal(samples[-1],samples[-2])
