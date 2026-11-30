"""Timed playback against the actual pinned AccelStepper implementation."""
import os
import re
import subprocess
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]

def function(source):
 a=source.index('bool p6_apply_setpoint(')
 return source[a:source.index('\nvoid p6_start_next_home_axis',a)]

def test_actual_stepper_tracking_and_limits(tmp_path):
 compiler=os.environ.get('PAROL6_NATIVE_CXX')
 if not compiler:pytest.skip('PAROL6_NATIVE_CXX required')
 lib=ROOT/'.pio/libdeps/octopus_h723_commander/AccelStepper/src'
 if not lib.exists():
  # Fresh clones have no PlatformIO downloads. Use the retained, same-version
  # upstream library for this native-only harness; the MCU build stays pinned.
  lib=ROOT.parents[2]/'PAROL6 control board main software/lib/AccelStepper-master/src'
 code=(ROOT/'tests/timed_stream_harness.cpp').read_text().replace('// PRODUCTION_FUNCTIONS',function((ROOT/'src/main.cpp').read_text()))
 source=(ROOT/'src/main.cpp').read_text()
 for name in ('kServoMaximumPulseRate', 'kCoordinatedMaximumDegreesPerSecond', 'kCoordinatedMaximumAccelerationDegreesPerSecond2'):
  body=re.search(name+r' = \{([^}]+)',source).group(1)
  code=re.sub(name+r'\{[^}]+}',name+'{'+body+'}',code)
 code=code.replace('max_speed[a]=45*kPulsesPerDegree[a];max_accel[a]=120*kPulsesPerDegree[a];','max_speed[a]=kCoordinatedMaximumDegreesPerSecond[a]*kPulsesPerDegree[a];max_accel[a]=kCoordinatedMaximumAccelerationDegreesPerSecond2[a]*kPulsesPerDegree[a];')
 generated=tmp_path/'timed.cpp';generated.write_text(code)
 exe=tmp_path/'timed.exe'
 subprocess.run([compiler,'-std=c++17','-DARDUINO=10800','-I'+str(ROOT/'tests'),'-I'+str(ROOT/'include'),'-I'+str(lib),str(generated),str(lib/'AccelStepper.cpp'),'-o',str(exe)],check=True,timeout=60)
 env=dict(os.environ);env['PATH']=str(Path(compiler).parent)+os.pathsep+env['PATH']
 subprocess.run([str(exe)],check=True,env=env,timeout=30)

def test_timed_service_and_protocol_gate():
 source=(ROOT/'src/main.cpp').read_text()
 service=source.split('void p6_service_motion()',1)[1].split('void p6_handle_packet',1)[0]
 assert '->runSpeedToPosition()' in service
 assert '->run()' not in service
 assert service.index('active_home_direction_blocked(axis)')<service.index('->runSpeedToPosition()')
 assert 'checked_limits.accept' in source
 assert 'period_us != p6_period_us' in source
 assert 'timed_sample_playback' in (ROOT/'include/p6b1_protocol.hpp').read_text()
