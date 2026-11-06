# Current build — 2026-11-06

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
| J6 | `17HE08-1004S`; TMC2209; 450 mA firmware run current |
| TMC microstepping | 16 |
| Host/link | Windows PC, Python 3.12; direct USB normally on COM4 |
| Tool | NONE; gripper deferred |
| Printer/material | Bambu Lab P2S, 0.4 mm nozzle, SUNLU PLA+ 2.0 |
| E-stop | Owner reports physical main-power removal; software stop holds torque |
| Position feedback | Commanded step counts; no host encoder integration |

The Servo42C boards contain encoders, but the current CR_OPEN release does not
use them as joint-position feedback. Stalls, slip and output backlash can make
counted position differ from physical position.

| Joint | Pulses/degree | Minimum | Maximum | Home behavior |
| --- | ---: | ---: | ---: | --- |
| J1 | 114 | −230° | 35° | Manual temporary zero; Auto only after sensor repair/verification |
| J2 | 356 | 0° | 119.536° | Release, seek, back off, slowly latch minimum zero |
| J3 | 161 | 0° | 90.329° | Release, seek, back off, slowly latch minimum zero |
| J4 | 36 | 0° | 232.694° | Two-pass home, positive sensor-clear position as zero |
| J5 | 36 | −254.25° | 0° | Latch zero, then −50° standby |
| J6 | 89 | −180° | 180° | Sensor homing disabled; temporary reference; never continuous |

Full selected envelope: **45°/s, 120°/s²**. Hold-to-jog uses 80% of joint speed
(up to about 36°/s). These are software limits, not measured motor maxima.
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
| Source/image | `1.0.0-commander-rc24` |
| Application origin | `0x08020000`; calibration in separate flash sectors |
| Profile CRC32C | `9B106D49` |
| Profile SHA256 | `6ad5b9741264758bfcf9ed849a8d12ab8f0461631a94343098c5138930df95c6` |
| Image bytes | 64,588 |
| Image SHA256 | `9c01361ef8785df1d9214d7a7e56d38f8b352be2bf6bbe42af0bd9e060ecd023` |
| Current image deployment | RC24 built locally; not SD-staged or installed |
| Previous staging | RC23 at `D:\firmware.bin`, read-back verified 2026-11-04 |
| Preserved card image | RC21-matching `FIRMWARE.CUR`, SHA256 `8f0e7c34928113588d82fac2cc0e0eb0a131f26fab35d8d252d0c459fed1ed0f` |
| Installed board firmware | **Not verified as RC24**; staging is not flashing evidence |

Host/firmware must support `EFFECTIVE_CALIBRATION` and `BOUNDARY_STOP_RETENTION` plus the existing timed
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

Pending: deploy the matching RC24 host/firmware pair and confirm installation, supervised Home/Ready and boundary-retreat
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
