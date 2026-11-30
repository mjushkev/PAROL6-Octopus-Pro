# PAROL6 · Octopus Pro

**A six-axis desktop robot, adapted to an Octopus Pro H723 controller and a Windows motion-control stack.**

[![Firmware](https://img.shields.io/badge/firmware-RC25-blue)](docs/CURRENT_BUILD.md)
[![Host](https://img.shields.io/badge/host-Windows%20%2B%20Python-blue)](docs/SETUP.md)
[![Checks](https://github.com/mjushkev/PAROL6-Octopus-Pro/actions/workflows/validate.yml/badge.svg)](https://github.com/mjushkev/PAROL6-Octopus-Pro/actions)
[![License](https://img.shields.io/badge/license-GPLv3-green)](LICENSE)

This is my working adaptation of [Source Robotics' PAROL6](https://github.com/Source-Robotics/PAROL6-Desktop-robot-arm).
It combines a custom controller port, measured joint calibration, a hybrid
Servo42C/TMC2209 drive arrangement, and an adapted [Waldo Commander](https://github.com/Jepson2k/Waldo-Commander)
interface for teaching and running Python movement programs.

The repository also serves as the engineering handoff for this robot. The
[current build](docs/CURRENT_BUILD.md) and [agent handoff](docs/AGENT_HANDOFF.md)
describe the actual configuration, source authority and remaining work.

## What I built

- **Controller port:** H723 firmware for six coordinated STEP/DIR axes, grouped
  sensor homing, stored calibration and holding torque between moves.
- **Host/controller link:** a CRC32C-protected P6B1 USB protocol with sequence
  checks, buffered trajectories, a 250 ms watchdog and an exact owner-profile
  checksum handshake.
- **Programming workflow:** joint and Cartesian jogging, camera-button point
  capture, Python editing/playback and offline 3D toolpath previews.
- **Owner-specific UI:** hold-to-jog, joint-limit controls, Home/Ready/Position
  Unknown/program indicators, switch indicators and individually colored model
  components.
- **Motion improvements:** timed sample playback to remove endpoint creep,
  braking toward joint boundaries and recoverable expected limit stops.

```mermaid
flowchart LR
    UI[Waldo Commander browser UI] --> HOST[Windows Python backend: FK / IK / planning]
    HOST -->|USB: P6B1| MCU[Octopus Pro V1.1 H723]
    MCU --> SERVO[J1-J2: Servo42C CR_OPEN]
    MCU --> TMC[J3-J6: TMC2209]
    SWITCH[Home / limit switches] --> MCU
```

## The robot

| Component | This build |
| --- | --- |
| Controller | BIGTREETECH Octopus Pro V1.1 H723 |
| J1–J2 | `3-17HE19-2004S` motors, MKS Servo42C in local `CR_OPEN` mode |
| J3–J5 | `5-17HS15-1504S-X1` motors, TMC2209 drivers |
| J6 | `17HE08-1004S` motor, TMC2209 driver; ±180° cable bound |
| Host | Windows PC; Python 3.12; local browser interface |
| Printed parts | SUNLU PLA+ 2.0; Bambu Lab P2S; 0.4 mm nozzle |
| Tool | No gripper in the current operating configuration |

![Original PAROL6 mechanical design](Images/img3.png)

*Upstream PAROL6 reference image from Source Robotics, not a photograph of this custom build.*

## Current status

The owner has reported successful homing, jogging, taught programs, joint-limit
checks and stop behavior on earlier revisions. **RC24 is the current source and offline-built image; it is not yet SD-staged.
RC23 is the previous staged image. Installation and physical verification of RC24
have not been confirmed.**

RC23 sets homing travel to **12°/s**, retains the **2.52°/s** final latch, and
includes RC22's recoverable boundary stops. Ready has a **50% speed cap** and
**25% acceleration cap**. The selected program envelope is **45°/s and 120°/s²**;
these are owner-selected software limits, not measured hardware maxima.

Physical collision checking is unavailable in the portable Windows runtime and
is outside the owner's selected scope. Programs require manual clearance review.
Position is derived from commanded steps; the host does not receive encoder
position feedback. Thermal, endurance and physical model-mapping qualification
remain incomplete. See [validation and open work](docs/CURRENT_BUILD.md#validation-and-open-work).

## Get started

```powershell
git clone https://github.com/mjushkev/PAROL6-Octopus-Pro.git
cd PAROL6-Octopus-Pro
.\SOFTWARE-FIRMWARE\windows\Install-PAROL6-Commander.ps1
.\SOFTWARE-FIRMWARE\windows\Start-PAROL6-Commander.ps1 -Mode Simulator
```

The installer requires internet access. Start with the simulator; hardware setup,
firmware building and offline checks are documented in [Setup](docs/SETUP.md).
The [saved owner showcase](examples/showcase_final.py) is configuration-specific
and includes full-speed moves near joint limits. Review it before any execution.

## Documentation

| Start here | Purpose |
| --- | --- |
| [Current build](docs/CURRENT_BUILD.md) | Hardware, wiring, limits, Home/Ready and version evidence |
| [Agent handoff](docs/AGENT_HANDOFF.md) | How another agent should resume work |
| [Setup and checks](docs/SETUP.md) | Install, simulate, build and test |
| [Repository map](docs/REPOSITORY_MAP.md) | Active stack versus historical tools |
| [Project knowledge](PAROL6_PROJECT_KNOWLEDGE.md) | Detailed source review and chronological decisions |
| [Changelog](SOFTWARE-FIRMWARE/CHANGELOG.md) | Changes through RC24 |
| [Cleanup record](docs/REPOSITORY_CLEANUP.md) | What was removed and why |

## Credit and reuse

The mechanics and original firmware are by **Source Robotics / Petar Crnjak**.
The interface and API build on **Jepson2k's Waldo Commander, PAROL6 Python API,
waldoctl and Pinokin**, and TOPP-RA. My work is the owner-specific H723
integration, configuration, workflow adaptations and fixes described above.
Pinned revisions and license records are in
[THIRD_PARTY_LOCK.md](SOFTWARE-FIRMWARE/THIRD_PARTY_LOCK.md) and
[UPSTREAM_MANIFEST.json](SOFTWARE-FIRMWARE/UPSTREAM_MANIFEST.json).

See [LICENSE](LICENSE) and individual third-party notices. Some mechanical and
model artifacts have distinct terms; GPLv3 must not be assumed to cover every
upstream asset. Read [SAFETY_WARNING_AND_DISCLAIMER.md](SAFETY_WARNING_AND_DISCLAIMER.md)
before physical work. This is experimental machinery, not a certified safety system.
