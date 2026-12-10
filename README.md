# PAROL6 · Custom Robot Control & Integration

**A working six-axis desktop robot—from printed mechanics and motor wiring to embedded firmware, motion planning, and a browser-based programming interface.**

Built on Source Robotics' PAROL6 design, this project adapts the robot to an
**Octopus Pro H723 controller**, a mixed **Servo42C / TMC2209** drive system,
and a customized **Waldo Commander** software stack.

**[▶ Watch the robot run · Demo Routine](docs/media/demo-routine.mp4)**

[Engineering highlights](#engineering-highlights) · [System architecture](#system-architecture) · [Setup](docs/SETUP.md) · [Agent handoff](docs/AGENT_HANDOFF.md)

[![Eight-second preview of the physical robot executing the demo routine](docs/media/demo-preview.gif)](docs/media/demo-routine.mp4)

*An eight-second excerpt at normal speed. Click to open the full demo (MP4, approximately 40 MB).*

### The physical build

<table>
  <tr>
    <td width="50%"><a href="docs/media/front-view.jpg"><img src="docs/media/front-view.jpg" alt="Front view of the assembled PAROL6 robot with its control enclosure and emergency-stop button" width="100%"></a></td>
    <td width="50%"><a href="docs/media/back-view.jpg"><img src="docs/media/back-view.jpg" alt="Rear view showing motor drivers, cable routing, controller and electronics enclosure" width="100%"></a></td>
  </tr>
  <tr>
    <td align="center"><b>The assembled robot</b></td>
    <td align="center"><b>Drives, wiring & controller integration</b></td>
  </tr>
</table>

*Owner-supplied photos of this build. Click either photo for full resolution.*

## Engineering highlights

My work focuses on integrating the physical robot with a customized control
system, building on the credited open-source mechanics and software.

| Area | Work in this project |
| --- | --- |
| **Mechanical & electrical integration** | Printed and assembled the arm; integrated the Octopus enclosure, mixed motor drivers, joint switches and cable routing; calibrated joint travel for this build. |
| **Embedded control · C++ / STM32** | Adapted six-axis STEP/DIR control to the H723, with grouped homing, stored calibration, timed trajectory playback and joint-boundary handling. |
| **Host/controller communication** | Integrated buffered USB motion streaming with CRC32C checks, sequence validation, a watchdog and a matching hardware-profile handshake. |
| **Motion planning · Python** | Adapted joint and Cartesian motion to the calibrated robot; improved portable forward/inverse kinematics performance and fixed trajectory endpoint sampling. |
| **Operator workflow** | Customized Waldo Commander with hold-to-jog, taught-point capture, Python program playback, offline 3D toolpaths, joint/sensor indicators and model appearance controls. |
| **Verification & maintainability** | Added regression coverage across the host and firmware, documented configuration and recovery procedures, and preserved a portable handoff for future development. |

### Results

- **Working hardware:** on December 9, 2026, I confirmed that tests of the latest software and firmware were completely successful. See the [acceptance record](SOFTWARE-FIRMWARE/PROJECT_ACCEPTANCE.md#owner-acceptance--2026-12-09).
- **Faster Cartesian planning:** warm planning for the measured test program decreased from **3.43–4.05 s to 0.58–0.77 s** in offline comparisons.
- **More responsive UI:** moving camera discovery off the UI thread reduced measured discovery-related heartbeat gaps from **1.45–1.63 s to 23–24 ms** in an isolated test.
- **Regression coverage:** the latest recorded focused offline suite passed **230 checks**, covering Commander, the Python API and native firmware behavior.

The performance figures describe specific offline measurements, not guaranteed
cycle times. Method and scope: [performance notes](docs/PERFORMANCE_FIX_20261129.md).

## System architecture

```mermaid
flowchart LR
    UI[Waldo Commander browser UI] --> HOST[Python: kinematics and trajectory planning]
    HOST -->|Buffered USB motion| MCU[Octopus Pro H723: C++ firmware]
    MCU --> SERVO[J1–J2: MKS Servo42C]
    MCU --> TMC[J3–J6: TMC2209]
    SWITCH[Joint switches] --> MCU
    MCU -->|Status and counted position| UI
```

The PC plans motion and provides the programming interface. The controller
executes timed steps and handles joint inputs, homing and motion faults.

| Build detail | Configuration |
| --- | --- |
| Robot | Six-axis PAROL6, printed in SUNLU PLA+ 2.0 |
| Controller | BIGTREETECH Octopus Pro V1.1 · STM32H723 |
| Drives | MKS Servo42C on J1–J2; TMC2209 on J3–J6 |
| Software | Windows · Python 3.12 · C++ firmware · Waldo Commander · TOPP-RA |
| Current release | RC25 upstream80; joint speed/acceleration limits set to 80% of the upstream API limits |
| Programming | Jog and capture joint positions, edit Python moves, preview toolpaths, run the routine |

Exact wiring, per-joint limits, homing behavior and release fingerprints are in
[Current build](docs/CURRENT_BUILD.md). Position is tracked from commanded steps;
this build does not provide host encoder feedback or automatic collision checking.

## Explore the project

| If you want to… | Start here |
| --- | --- |
| See the robot in motion | [Demo Routine](docs/media/demo-routine.mp4) |
| Inspect the embedded implementation | [H723 firmware](SOFTWARE-FIRMWARE/firmware/octopus_h723_commander/src/main.cpp) |
| Inspect planning and execution | [Python API and motion backend](SOFTWARE-FIRMWARE/windows/parol6_api_octopus/parol6) |
| Inspect the operator interface | [Waldo Commander adaptation](SOFTWARE-FIRMWARE/windows/waldo_commander/waldo_commander) |
| Install or run the simulator | [Setup and checks](docs/SETUP.md) |
| Continue development as an agent | [Agent handoff](docs/AGENT_HANDOFF.md), then [current build](docs/CURRENT_BUILD.md) and [project knowledge](PAROL6_PROJECT_KNOWLEDGE.md) |
| Navigate source, CAD and historical material | [Repository map](docs/REPOSITORY_MAP.md) |
| Review an example movement program | [Owner showcase](examples/showcase_final.py) · [Program-creation guidance](skills/parol6-movement-programs/SKILL.md) |

## Credit & reuse

The original **PAROL6 mechanical design and firmware** are by
[Source Robotics / Petar Crnjak](https://github.com/Source-Robotics/PAROL6-Desktop-robot-arm).
The interface and API build on
[Jepson2k's Waldo Commander](https://github.com/Jepson2k/Waldo-Commander),
PAROL6 Python API, waldoctl, Pinokin and TOPP-RA. This repository documents my
hardware integration, controller adaptation, workflow changes and fixes;
it does not claim the upstream designs as original work.

See [third-party revisions and licenses](SOFTWARE-FIRMWARE/THIRD_PARTY_LOCK.md),
[LICENSE](LICENSE), and the individual asset notices. Read the
[safety notes](SAFETY_WARNING_AND_DISCLAIMER.md) before physical operation.
This is a personal robotics project, not a certified safety system.
