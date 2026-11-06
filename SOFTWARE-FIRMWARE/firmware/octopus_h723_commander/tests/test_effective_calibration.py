"""Compile the production calibration fingerprint and protocol CRC on the host."""
import json
import os
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_effective_calibration_native(tmp_path):
    compiler = os.environ.get("PAROL6_NATIVE_CXX")
    if not compiler:
        pytest.skip("PAROL6_NATIVE_CXX required")
    profile = json.loads((ROOT.parents[1] / "config/robot.mattj.calibrated.json").read_text())
    initializers = []
    for j in profile["joints"]:
        flags = 49 | (2 if j["home_raw"] == "+" else 0) | (4 if j["positive_raw"] == "+" else 0) | (8 if j["sensor_active_level"] == "HIGH" else 0)
        initializers.append("{%d,%d,%d,%d,0}" % (round(j["minimum_deg"]*1000), round(j["maximum_deg"]*1000), j["pulses_per_degree"], flags))
    source = (ROOT / "src/main.cpp").read_text()
    function = source[source.index("std::uint32_t p6_effective_calibration_crc()"):source.index("void p6_handle_packet(")]
    # Only the Arduino Print abstraction needs a host stub. CRC, serializers,
    # record layout and effective-record fingerprint are production code.
    (tmp_path / "Arduino.h").write_text("#pragma once\n#include <cstddef>\n#include <cstdint>\nstruct Print { std::size_t write(const std::uint8_t*, std::size_t n) { return n; } };\n")
    harness = '''#include <cassert>
#include "calibration_store.hpp"
#include "p6b1_protocol.hpp"
parol6::calibration::CalibrationRecord calibration_record;
''' + function + '''
int main() {
 calibration_record.joints = {{INITIALIZERS}};
 const auto baseline = calibration_record;
 assert(p6_effective_calibration_crc() == 0x35C6EEA7U);
 for (int axis=0; axis<6; ++axis) {
   for (int bit=0; bit<6; ++bit) {
     calibration_record = baseline;
     calibration_record.joints[axis].flags ^= 1U << bit;
     assert(p6_effective_calibration_crc() != 0x35C6EEA7U);
   }
   calibration_record = baseline;
   ++calibration_record.joints[axis].minimum_millidegrees;
   assert(p6_effective_calibration_crc() != 0x35C6EEA7U);
   calibration_record = baseline;
   ++calibration_record.joints[axis].maximum_millidegrees;
   assert(p6_effective_calibration_crc() != 0x35C6EEA7U);
   calibration_record = baseline;
   ++calibration_record.joints[axis].pulses_per_degree;
   assert(p6_effective_calibration_crc() != 0x35C6EEA7U);
 }
 calibration_record = baseline;
 ++calibration_record.sequence;
 assert(p6_effective_calibration_crc() == 0x35C6EEA7U);
}
'''
    harness = harness.replace("INITIALIZERS", ",".join(initializers))
    cpp = tmp_path / "calibration.cpp"
    cpp.write_text(harness)
    exe = tmp_path / "calibration.exe"
    subprocess.run([compiler, "-std=c++17", "-I"+str(tmp_path), "-I"+str(ROOT/"include"), str(cpp), str(ROOT/"src/p6b1_protocol.cpp"), "-o", str(exe)], check=True, timeout=60)
    subprocess.run([str(exe)], check=True, timeout=30, env=dict(os.environ, PATH=str(Path(compiler).parent)+os.pathsep+os.environ["PATH"]))
