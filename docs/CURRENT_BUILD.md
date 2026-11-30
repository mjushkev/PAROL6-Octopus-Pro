# Current build — 2026-11-29

## Latest operating status — 2026-11-29

RC25 upstream80 host/firmware capability and profile handshake succeeded on
COM4 at 22:40 (profile CRC 715F0746). This confirms protocol compatibility,
not an on-device binary readback. UI background device discovery and planner
performance fixes are installed; 230 focused offline checks passed.

**Unresolved:** Home failed twice at stage 2/2 on J6 preflight at 22:41.
J6 sensor homing remains disabled. Preflight still verifies its driver; the
generic fault-128 "limit" label does not establish a switch collision. Motor
power state and detailed driver failure cause remain unconfirmed. Do not bypass
the driver checks or automatically retry Reset/Home.

For laptop setup follow SETUP.md. The COM port is machine-specific. Git does
not include the installed Python environment, UI storage, ignored local
programs/.runtime content or firmware binaries. Transfer required owner programs
and settings separately; do not copy an existing virtual environment.


This is the operating specification for `PAROL6-MATTJ-001`. It supersedes older
settings in chronological notes. Machine-readable authority:
[`robot.mattj.calibrated.json`](../SOFTWARE-FIRMWARE/config/robot.mattj.calibrated.json).
Both calibration copies are byte-pinned by `.gitattributes`: newline conversion
alone changes the SHA256/CRC32C and can prevent the hardware handshake.

## Hardware and motion

| Item | Selected configuration |
| --- | --- |
| Controller | BIGTREETECH Octopus Pro V1.1 H723 (`BTT_OCTOPUS_PRO_V1_1_H723ZE`) |
| J1/J2 motor | `3-17HE19-2004S`; MKS Servo42C; `CR_OPEN`, MStep=32, active-low enable |
| J1/J2 local current recommendation | 1600 / 1800 mA; verify on the actual driver; not host telemetry |
| J3/J4/J5 | `5-17HS15-1504S-X1`; TMC2209; 700 mA firmware run current |
| J6 | `17HE08-1004S`; TMC2209; 450 mA run current. The RC24 J6-freewheel variant releases both coils at standstill after the driver delay. |
| TMC microstepping | 16 |
| Host/link | Windows PC, Python 3.12; direct USB normally on COM4 |
| Tool | NONE; gripper deferred |
| Printer/material | Bambu Lab P2S, 0.4 mm nozzle, SUNLU PLA+ 2.0 |
| E-stop | Owner reports physical main-power removal; software stop holds torque |
| Position feedback | Commanded step counts; no host encoder integration |

The Servo42C boards contain encoders, but the current CR_OPEN release does not
use them as joint-position feedback. Stalls, slip and output backlash can make
counted position differ from physical position.

The owner-selected J6-freewheel firmware also releases J6 during stationary
program pauses and software stops. External wrist rotation while released is
invisible to Commander. Restore the physical J6 reference before relying on
its displayed angle after displacement. The original RC24 image keeps its
previous wrist hold setting. Installing the variant is a separate hardware step.

| Joint | Pulses/degree | Minimum | Maximum | Home behavior |
| --- | ---: | ---: | ---: | --- |
| J1 | 114 | −230° | 35° | Manual temporary zero; Auto only after sensor repair/verification |
| J2 | 356 | 0° | 119.536° | Release, seek, back off, slowly latch minimum zero |
| J3 | 161 | 0° | 90.329° | Release, seek, back off, slowly latch minimum zero |
| J4 | 36 | 0° | 232.694° | Two-pass home, positive sensor-clear position as zero |
| J5 | 36 | −254.25° | 0° | Latch zero, then −50° standby |
| J6 | 89 | −180° | 180° | Sensor homing disabled; temporary reference; never continuous |

Full selected envelope: **80% of upstream API angular limits** (RC25).

| Joint | Maximum °/s | Maximum °/s² |
| --- | ---: | ---: |
| J1 | 105.469 | 316.406 |
| J2 | 56.250 | 168.750 |
| J3 | 79.579 | 238.737 |
| J4 | 112.500 | 337.500 |
| J5 | 112.500 | 337.500 |
| J6 | 121.500 | 364.500 |

Hold-to-jog retains 80% of these configured joint speeds. Cartesian maxima are
160 mm/s, 80°/s, 440 mm/s² and 220°/s². These are software limits, not measured motor maxima.
Loaded shoulder moves may need lower acceleration.

## Home, Ready and limits

- Home groups: **J1 + J2**, then **J3 + J4 + J5 + J6**. Manual J1 and disabled
  J6 sensor homing are skipped within their groups.
- RC23 travel: **12°/s**; margin **3.6°/s**; final latch/J4 clear **2.52°/s**.
  Fast-phase acceleration **12°/s²**; margin **6°/s²**; latch/clear **4.2°/s²**.
- Ready: **`[0, 30, 30, 53, -170, 30]`°**. UI speed cap **0.50**, acceleration
  cap **0.25**; lower slider settings remain respected.
- Expected switch contact near the calibrated home boundary stops motion,
  holds torque, retains counted position and cancels queued work. A fresh retreat
  is allowed. Interrupted programs report `MOTN_LIMIT_REACHED`.
- Unexpected contact, invalid streamed samples, watchdog faults, E-stop and USB
  loss retain reference-invalidation behavior. Do not auto-retry Home, auto-clear
  faults or assume a stall preserved physical position.

## Wiring essentials

| Axis | STEP / DIR / ENABLE | Home input |
| --- | --- | --- |
| J1 | PF13 / PF12 / PF14 | PG6 |
| J2 | PG0 / PG1 / PF15 | PG10 (STOP2) |
| J3 | PF11 / PG3 / PG5 | PG12 (STOP4) |
| J4 | PG4 / PC1 / PA2 | PG11 |
| J5 | PF9 / PF10 / PG2 | PG9 (STOP1) |
| J6 | PC13 / PF0 / PF1 | PG13; sensor home disabled |

Mechanical inputs are active LOW. Physical J2/J3/J5 cable routing above is
owner-verified and overrides older sequential connector tables. Extra stops use
PG14/PG15. Check production `main.cpp` and the profile before wiring.

## Firmware and installation evidence

| Field | Current record |
| --- | --- |
| Source/image | `1.0.0-commander-rc25-upstream80` |
| Application origin | `0x08020000`; calibration in separate flash sectors |
| Profile CRC32C | `715F0746` |
| Profile SHA256 | `9cd6c8c17e541a9e6d69dcd686dbb7a5414c46ae30a6f446dbfec503286cc394` |
| Image bytes | 64,620 |
| Image SHA256 | `d3ca2a234f2f9e9719c9f8a11f2c87d07ba16c4696f63a743a3013c602c0d36c` |
| Current image deployment | RC25 staged at D:/firmware.bin; read-back verified 2026-11-29; installation pending |
| Previous staging | RC23 at `D:\firmware.bin`, read-back verified 2026-11-04 |
| Preserved card image | RC21-matching `FIRMWARE.CUR`, SHA256 `8f0e7c34928113588d82fac2cc0e0eb0a131f26fab35d8d252d0c459fed1ed0f` |
| Installed board firmware | **Not verified as RC25**; staging is not flashing evidence |

Host/firmware must support `UPSTREAM_80_ENVELOPE`, `EFFECTIVE_CALIBRATION` and `BOUNDARY_STOP_RETENTION` plus the existing timed
playback, hold, watchdog and profile capabilities. Never remove handshake
requirements simply to connect an old image. Rebuilt image bytes can differ
with tooling; use the new build's manifest rather than asserting this historical hash.

RC24 adds a six-axis effective-calibration fingerprint (`35C6EEA7`) to HELLO.
It covers runtime limits, pulse scales, configured/min/max flags, direction and
switch polarity after applying the existing J1/J6 hard limits. It does not
rewrite flash calibration or change homing behavior. RC23 and older firmware
cannot satisfy this new host contract. Keep the rollback host and firmware paired.

## Validation and open work

Recorded evidence: 115 focused RC22 checks (native firmware, AccelStepper, real
IK jogging, transport, boundary retreat and delayed feedback); 11 RC23 native
checks plus Ready speed/acceleration/reentry regression; successful build/ELF
verification. Earlier owner-reported motion results are not RC23 qualification.

Pending: deploy the matching RC25 host/firmware pair and confirm installation, supervised Home/Ready and boundary-retreat
checks, loaded thermal/endurance/repeatability measurements and physical model
mapping. J1 sensor repair remains unconfirmed. Physical collision checking is
unavailable and intentionally out of scope; program clearance is reviewed manually.
No automatic stall detection is claimed.

The last recorded host launch returned HTTP 200 without startup Reset while
COM4 was absent. Inspect live USB state again before troubleshooting. The
[acceptance ledger](../SOFTWARE-FIRMWARE/PROJECT_ACCEPTANCE.md) and
[changelog](../SOFTWARE-FIRMWARE/CHANGELOG.md) retain dated evidence.


2026-11-06 approved audit implementation: see [AUDIT_IMPLEMENTATION.md](AUDIT_IMPLEMENTATION.md)
for the 20 findings, offline test results, deployment boundary and one-command
source rollback. The live host session and installed firmware were not restarted
or flashed during this work. Current local source therefore differs from the
still-running host. The isolated fake-controller/UI startup returned HTTP 200.


2026-11-29 RC25: owner reports prior tests verified and requests 80% upstream limits.
See [SPEED_ENVELOPE_RC25.md](SPEED_ENVELOPE_RC25.md) for exact source, conversion,
rollback and deployment. That report is not physical validation of these new limits.
Current source retains the J6 freewheel change. Homing rates and joint travel limits are unchanged.
Ready fractions remain 0.50/0.25, so its absolute motion can be faster.


2026-11-29 latest runtime: RC25 profile previously handshook successfully on COM4 (715F0746). Host performance changes now deployed; see PERFORMANCE_FIX_20261129.md. Current restart finds COM4 absent. Offline validation passed; physical smoothness remains pending.
