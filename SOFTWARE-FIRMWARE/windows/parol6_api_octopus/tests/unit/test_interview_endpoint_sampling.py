"""Replay taught motion through the real planner and firmware stream validator."""
import os
from pathlib import Path
import subprocess

import numpy as np
import pytest

from parol6.client.dry_run_client import DryRunRobotClient
from parol6.hardware_profile import PROFILE, COMMISSIONING_MAX_DEG_S, COMMISSIONING_MAX_DEG_S2


@pytest.mark.parametrize('fraction', [.8, 1.0, .5])
def test_taught_interview_path_respects_sampled_limits(fraction, tmp_path):
    client = DryRunRobotClient()
    client.teleport(list(PROFILE.default_work_pose_deg))
    segments = []
    client._trajectory_segment_to_result = lambda segment: segments.append(segment)
    points = [[21.12,44.18,0,70.83,-65.39,30],
              [-46.59,44.18,89.86,126.56,-182.78,30],
              [-46.59,44.18,8.63,3.03,-62.53,30],
              [35,17.38,85.04,184.94,-89.06,30],
              list(PROFILE.default_work_pose_deg)]
    previous = np.rint(np.array(PROFILE.default_work_pose_deg)*PROFILE.pulses_per_degree).astype(np.int64)
    initial = previous.copy()
    all_samples = []
    velocity = COMMISSIONING_MAX_DEG_S*PROFILE.pulses_per_degree
    acceleration = COMMISSIONING_MAX_DEG_S2*PROFILE.pulses_per_degree
    for index, point in enumerate(points):
        scale = fraction if index < 4 else .5
        client.move_j(point, speed=scale, accel=scale)
        samples = segments[-1].trajectory_steps.astype(np.int64)
        np.testing.assert_array_equal(samples[-1], np.rint(np.array(point)*PROFILE.pulses_per_degree))
        # Include the stationary ticks before/after each separate move, as
        # the controller does while waiting for endpoint completion.
        samples = np.vstack([previous, previous, samples, samples[-1], samples[-1]])
        delta = np.diff(samples, axis=0)
        assert np.all(np.abs(delta) <= velocity*.01 + 1.000001), index
        assert np.all(np.abs(np.diff(delta,axis=0)) <= acceleration*.0001 + 2.000001), index
        all_samples.extend(samples.tolist())
        previous = samples[-1]

    compiler = os.environ.get('PAROL6_NATIVE_CXX')
    if not compiler:
        pytest.skip('Native compiler needed for production firmware validator')
    header = Path(__file__).resolve().parents[4]/'firmware/octopus_h723_commander/include'
    source = tmp_path/'validate.cpp'
    source.write_text('''#include "stream_limits.hpp"
#include <iostream>
int main() {
  parol6::StreamLimits limits;
  std::array<int32_t,6> p;
  std::array<double,6> v,a;
  for(auto& x:p) std::cin>>x;
  for(auto& x:v) std::cin>>x;
  for(auto& x:a) std::cin>>x;
  limits.reset(p);
  while(std::cin>>p[0]) {
    for(int j=1;j<6;++j) std::cin>>p[j];
    if(!limits.accept(p,10000,v,a)) return 1;
  }
}''', encoding='utf-8')
    exe=tmp_path/'validate.exe'
    subprocess.run([compiler,'-std=c++17','-I'+str(header),str(source),'-o',str(exe)],check=True,timeout=60)
    rows=[initial.tolist(),velocity.tolist(),acceleration.tolist(),*all_samples]
    data='\n'.join(' '.join(map(str,row)) for row in rows)
    env=dict(os.environ,PATH=str(Path(compiler).parent)+os.pathsep+os.environ['PATH'])
    subprocess.run([str(exe)],input=data,text=True,env=env,check=True,timeout=30)
