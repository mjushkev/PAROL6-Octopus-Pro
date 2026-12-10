# PAROL6 streamlined finalization plan

## Owner acceptance — 2026-12-09

The owner reports: "tests of the latest software and firmware are completely
successful." The current source is RC25 upstream80. This supersedes earlier
pending operational-test status for the owner's build. The owner also supplied
the [demo routine](../docs/media/demo-routine.mp4) and front/back build photos
for the repository showcase.

This records owner acceptance, not a newly executed automated test run or a
binary readback from the board. No per-test results, new measurements or exact
on-device image hash were supplied. Earlier J6 preflight reports remain history;
their specific root cause was not established. RC26 diagnostics remain reverted.
The scope exclusions below still apply. Current per-joint motion limits are in
[Current build](../docs/CURRENT_BUILD.md); older 45/120 values below are historical.

Updated 2026-09-14 at the owner's request. The goal is a dependable personal
robot and programming workflow, not a certified machine or a general-purpose
collision-safe installation.

## Accepted scope

- Collision checking is intentionally out of scope. The Windows hardware
  launcher continues to run without it.
- Programs are hand-created and reviewed by the owner for clearance before use.
- The work area stays clear and the physical E-stop stays accessible.
- Software limits cannot detect people, unmodeled objects, missed motor steps,
  belt slip, or errors in a hand-authored path.
- The selected joint ceiling is 45 deg/s and 120 deg/s2. High-load shoulder
  moves use a lower per-move acceleration.

Calling the project complete means the functions below pass on this robot. It
does not mean collision checking was validated or that the machine is certified.

## Showcase full-speed fault follow-up — 2026-09-20

The reported second-move `FAULT_LATCHED (detail=128)` was a host/firmware
motion-envelope mismatch. The owner profile and host planner requested 45 deg/s
for all joints, while the firmware still capped J1/J2 Servo42C pulse rates at
the older 36 deg/s values. RC21 synchronizes those caps to 5,130 and 16,020
pulses/s. The four-move Showcase Final path replays cleanly in the isolated
planner at `speed=1`, `accel=1`; focused firmware tests passed 10 cases with one
native-compiler skip. RC21 was copied to `D:\firmware.bin` and read back with
SHA256 `8f0e7c34928113588d82fac2cc0e0eb0a131f26fab35d8d252d0c459fed1ed0f`;
the existing `FIRMWARE.CUR` was preserved unchanged. This is SD-card staging
only: the controller has not been flashed and no hardware motion was performed.

## Short acceptance plan

RC23 follow-up (2026-11-04): owner requested 12 deg/s homing travel and twice
the Ready speed cap (0.25 -> 0.50). Precision latch/clear speeds and acceleration
caps are unchanged. All 11 native firmware checks plus the Ready endpoint/
reentry regression passed. Build and ELF verification passed; the 64,460-byte
RC23 image was copied to D:/firmware.bin and read back with SHA256
`70070465764447ffdd93324d7bd4f0c0e6e460be10943ff684e2446cb9928252`.
Existing FIRMWARE.CUR was preserved. Host startup returned HTTP 200 without
Reset/Home. COM4 was absent; controller installation and supervised physical
Home/Ready verification remain pending.

RC22 follow-up (2026-10-24): expected switch contact near a calibrated boundary
now retains position and torque while cancelling queued motion; both joint and
Cartesian jogs can retreat with the same home reference. Program interruption
reports a distinct movement-limit error. Faults outside this expected boundary
case remain reference-invalidating. Matching RC22 host and firmware are required.
The image is built at `dist/commander-1.0.0-rc22/firmware.bin` (64,460 bytes,
SHA256 `ed3426854c45d4351ff95d4e8260bfbd99c648acea5f6270a70a290c30aa0fc0`).
SD staging and supervised physical limit/retreat verification remain pending.
115 focused offline checks pass, including native firmware and actual IK jogs.

### 1. Basic robot operation — about 20 minutes

- [x] Restart the controller and Commander; verify RC17/profile `9B106D49`.
- [ ] Press Home once and confirm it starts, completes, and reports homed.
- [x] Press Ready once and confirm it reaches `[0, 30, 30, 53, -170, 30]`.
- [x] Briefly jog every joint in both directions, away from its limits first.
- [x] Verify Hold to jog stops cleanly on release and Step moves once per press.
- [x] Owner reports all configured joint limits were tested and are valid.

Pass: no second button press, position-unknown fault, unexpected direction,
jitter, limit lockout, or unexplained log error.

### 2. Programming workflow — about 25 minutes

- [x] Capture three reachable poses with the camera button and save the program.
- [x] Use joint moves between the poses; verify preview and visible toolpath.
- [x] Run once at `speed=0.20`, `accel=0.20` with the area clear.
- [x] Add the Ready pose as the final move and run again.
- [x] Test one Cartesian line only where the complete straight path is visibly clear.
- [x] Run the owner's representative showcase at its intended settings. Reduce
      acceleration for extended/high-load shoulder moves.

Pass: preview completes, execution matches the recorded order, waits are normal,
the final Ready move completes, and failures leave an understandable state.

### 3. Essential recovery checks — about 15 minutes

- [x] Owner reports software Stop ends motion and cancelled commands do not replay.
- [x] Owner reports the physical E-stop works and recovery behaves as expected.
- [x] Disconnect USB while idle; the owner confirmed position becomes unknown.
- [ ] Reconnect USB and confirm one Home press restores the reference.

Pass: no queued motion resumes, stopped motion stays stopped, and reference state
is never shown as valid after a disconnect or E-stop recovery until Home completes.

### 4. Freeze and hand off — about 15 minutes

- [ ] Save the final host source, calibrated profile, RC17 firmware image and hashes.
- [ ] Record Servo42C settings and TMC2209 current settings actually installed.
- [ ] Record the highest tested payload, shoulder acceleration used, and a practical
      duty-cycle/temperature observation.
- [ ] Run the focused automated regression suite and retain its results.
- [ ] Write a one-page startup, Home, program, Stop and shutdown guide.

Pass: the saved package reproduces the tested setup and has a known rollback.

## Completion rule

Complete the project when all four sections pass without an unexplained fault.
Any failed item is fixed and that section is repeated; the entire earlier audit
does not need to be repeated. Collision checking remains explicitly unimplemented.

Current evidence: one Home started at 16:01:11 and completed at 16:01:56 after
the first-command fix. During the 2026-09-14 live session, the controller
reconnected on COM4 with RC17/profile CRC `9B106D49`; one Commander Home click
completed, one Reset-to-default click reached the exact Ready pose, and all six
joints moved in both directions under short low-rate pulses. Step mode moved
J1 once by 1 degree and reversed; a brief Hold-to-jog press moved J1 about
0.53 degree and stayed stopped for two seconds after release. The controller
finished homed at Ready with zero speed, an empty queue, and no active error.
The host/controller restart is verified. The owner subsequently confirmed that
all configured joint limits were tested and are valid, the programming workflow
works perfectly, and all stop checks work.

Latest Home incident (2026-09-14): the owner reported J2 was resting on its
home switch when Home was pressed; the shoulder appeared to drive toward the
switch, buzz, and then fail. The switch input indicator was not visible, so the
input level and failing phase are unknown. This supersedes the earlier RC17
single-press Home pass for acceptance purposes. RC18 adds a J2 stored-profile
interlock and detailed switch/failure telemetry, but is not installed or
physically validated. Keep J2 supported and motor power off until the switch
input and matching candidate are checked; repeat the Home acceptance item with
supervision before treating the reference or project as ready. The offline
64,268-byte RC18 candidate is at `dist/commander-1.0.0-rc18/firmware.bin`,
SHA256 `3f51bb3e74f49753d0cfa37426ac9d694dde81fe9809d0f830ae9723ffef0547`;
PlatformIO/ELF verification, 8 firmware source checks and 41 focused offline
host/protocol tests passed. The native C++ behavior harness was skipped because
no native compiler is installed. No SD write, flash or host restart occurred.

## Live session — 2026-09-14, COM4 reconnected

- Host and Commander are running in hardware mode with the RC17 profile CRC
  verified. A single UI Home request completed and the Ready control reached
  `[0, 30, 30, 53, -170, 30]`.
- Bidirectional jog checks passed on J1-J6. Pulses were kept short and slow;
  every joint stopped, retained its home reference, and returned near its
  starting position. Hold-to-jog release remained stationary for two seconds.
- Joint-limit travel was not attempted during this initial session. The owner
  later reported testing all configured limits and confirming they are valid.
- The owner later reported successful program capture/run and stop checks, and
  confirmed that unplugging USB makes position unknown. Reconnecting USB and
  restoring the reference with one Home press remain open, along with
  release-package measurements.
- Corrected the Ready tooltip to read the pose from the owner profile, replaced
  the stale hardware banner, and made Home error notifications dismissible and
  time-limited. The tooltip and banner changes are active after the hardware-off
  restart recorded below.
- `py_compile` and `git diff --check` passed. The focused Commander pytest run
  could not start its simulator controller (`Controller failed to become ready`),
  so its 18 test cases did not reach their assertions. The earlier offline API
  regression run passed 38 tests.

## Hardware-off restart verification — 2026-09-14

After the owner confirmed the arm was supported and motor power was removed,
the old Commander/controller services were stopped and restarted in Hardware
mode on COM4 with attach-only startup. The controller verified RC17/P6B1,
queue size 512, watchdog 250 ms, and profile CRC `9B106D49`. Commander logged
that it attached without startup Reset; no Home or motion command was issued.
The browser showed the updated owner-profile banner, and the saved
`programs/.runtime/untitled.py` remained present (1203 bytes). Motor power stayed
off during that restart, so it confirms a clean software restart only. The
owner's later programming, limit, and stop confirmations are tracked above.
The owner confirmed that USB loss makes position unknown; reconnect and
one-press Home recovery, plus release checks, remain open.

## Live reconnect follow-up — 2026-09-14

The owner confirmed the USB cable had been unplugged during the earlier COM4
absence. After reconnecting it, Windows enumerated COM4 (VID 0483, PID 5740).
The old controller process rejected P6B1 with missing capability bit 2048
(`home_failure_diagnostics`); restarting the UI and controller together loaded
the current host protocol, and the board then passed the capability/profile
handshake (queue 512, watchdog 250 ms, profile CRC `9B106D49`). This verifies
protocol compatibility, not the installed firmware binary identity or the J2
physical Home behavior. The controller still reports Position Unknown. No
Reset, Home, motion or firmware flash was issued, so the J2 Home acceptance
item remains open.

## J2 homing rollback — 2026-09-18

The owner identified the J2 fault as a physical switch issue and requested the
pre-RC18 homing behavior. Source now removes RC18's owner-profile direction/
polarity preflight and J2 gravity-lift speed/acceleration override. The prior
calibrated homing profile and active direction guard are restored; diagnostics,
grouped stages and host capability requirements remain compatible. RC19 is a
source candidate only: `main.cpp` compiled, but the PlatformIO archive step was
blocked by Windows Device Guard (`arm-none-eabi-gcc-ar.exe`, Error 4551), so no
complete binary rebuild, SD write, flash, Reset, Home or motion has been
performed. Physical J2 switch inspection and supervised Home validation remain
open.

## RC17 rollback and SD staging — 2026-09-18

The host capability requirement and firmware release metadata now target the
verified RC17/P6B1 contract again. The I/O panel changes are retained: the
panel still receives the read-only stable home/limit sensor byte, and raw
telemetry is treated as optional for newer firmware. The verified RC17 image
from `dist/commander-1.0.0-rc17/firmware.bin` is staged as `D:\firmware.bin`.
It is 63,656 bytes with SHA256
`4636923f2866e48af27657476a4b4336a0bcf26558e689e8ac172e2b01e869e8`.
The existing `D:\FIRMWARE.CUR` remains untouched at 64,268 bytes. This records
card preparation only; the MCU has not been flashed and no Reset, Home, or
motion command was sent.

The host was then restarted in Hardware mode on COM4 with attach-only and
automatic homing disabled. Commander served HTTP 200 and attached without a
startup Reset. At restart time Windows did not enumerate COM4, so the
controller is retrying the serial connection and no live firmware handshake
could be verified in this session.

## Homing speed adjustment — 2026-09-20

The source now applies a 20% homing-speed increase (`kHomeSpeedScale = 1.20`)
without increasing homing acceleration. Normal moves and the existing homing
guards/bounds are unchanged. PlatformIO and the ELF verifier passed for RC20.
The 64,140-byte image was copied to `D:\firmware.bin` and read back with
SHA256 `0284414485ed923ad3bc7d5ffe4bf3e44a870371c6210aeb84868168cb84d801`.
The existing `FIRMWARE.CUR` was preserved at 63,656 bytes with SHA256
`4636923f2866e48af27657476a4b4336a0bcf26558e689e8ac172e2b01e869e8`. This is
card staging only; no MCU flash, Reset, Home, or motion was performed.


## 2026-11-06 approved audit implementation (RC24)

Owner approved all 20 audit findings. Work is isolated on `codex/approved-audit-fixes`;
source baseline tag `pre-audit-20261106` and external recovery backup preserve
RC23, saved/runtime programs, settings and pre-existing mechanical edits. See
`docs/AUDIT_IMPLEMENTATION.md` (repository root) for details and rollback.
RC24 adds effective calibration identity 35C6EEA7 while retaining profile CRC
9B106D49, all selected hardware settings, limits, homing groups/rates and Ready caps.
The new host requires matching RC24 firmware. Image built/verified offline:
64,588 bytes, SHA256 9c01361ef8785df1d9214d7a7e56d38f8b352be2bf6bbe42af0bd9e060ecd023.
No new SD staging or physical installation is claimed. The existing hardware
host session was left running; only separate fake-controller/UI instances were
started for HTTP smoke checks. Deployment and physical acceptance remain pending.


2026-11-29: Started the current host in Hardware COM4 mode with attach-only/no automatic Home; HTTP 200 verified, COM4 absent. Staged RC24 to removable FAT32 FIRMWARE card D:/firmware.bin (64,588 bytes), flushed and verified SHA256 9c01361ef8785df1d9214d7a7e56d38f8b352be2bf6bbe42af0bd9e060ecd023. Existing FIRMWARE.CUR preserved on card and backed up to C:/Users/mattj/.cache/parol6-recovery/sd-before-rc24-20261129-195421. This is SD staging only; physical installation remains unverified. No Reset, Home or motion issued.


2026-11-29 RC25 upstream80: owner reports all previous tests verified and requested 80% upstream speed/acceleration. Implemented matching angular/pulse envelopes and Cartesian limits; see docs/SPEED_ENVELOPE_RC25.md (repository root). Profile CRC 715F0746, geometric calibration 35C6EEA7. Preserves current J6 freewheel and homing. Built offline, not flashed, no motion or host restart. New-envelope physical tests remain pending.


2026-11-29 RC25 SD staging: copied 64,620-byte firmware.bin to removable FAT32 FIRMWARE card D:/, flushed and read-back verified SHA256 d3ca2a234f2f9e9719c9f8a11f2c87d07ba16c4696f63a743a3013c602c0d36c. Prior card firmware backed up at C:/Users/mattj/.cache/parol6-recovery/sd-before-rc25-20261129-211300; FIRMWARE.CUR preserved. Physical installation remains unverified; no host restart or motion issued.


2026-11-29 RC25 connection recovery: old host processes started before the speed update sent no UPSTREAM_80_ENVELOPE capability; firmware rejected HELLO with CAPABILITY_MISMATCH (16384). Restarted the disconnected services with attach-only/no-auto-home. COM4 now passes the P6B1 capability/profile handshake (715F0746); UI HTTP 200. Controller reports a retained firmware fault/position unknown; no Reset, Home or motion was issued. This verifies protocol compatibility, not binary readback or new-envelope physical performance.


2026-11-29 interview.py INVALID_PAYLOAD reproduced offline at move 3: skipped final TOPPRA regular sample yielded J3 second difference 6 steps against limit 5.843663 steps. Replaced floor(duration/dt)+1 with ceil(duration/dt)+1, retaining every full tick before exact endpoint. Firmware limits and taught program unchanged. 215 offline regressions pass including all five moves at .5/.8/1 with production C++ stream validation. Portable and installed movement skills updated. Pre-restart read-only status twice showed homed, zero speeds, Ready angles and empty queue.

Endpoint-sampling fix deployed to host: restart verified COM4 profile 715F0746, UI HTTP 200, attach without startup Reset. No physical program, Home or motion command issued during diagnosis/fix. Physical rerun of interview.py remains owner-supervised.


2026-11-29 Commander performance: shared accelerated portable FK/Jacobian and analytic IK residual derivative; warm Cartesian planner at startup; held-jog previews cancelled/suppressed; disabled envelope regeneration skipped. Warm Cartesian planning measured 3.434–4.054 s before versus 0.575–0.771 s after offline. 224 regressions passed. Jog deadman and motion limits unchanged; no firmware changes. Physical stutter retest pending. See docs/PERFORMANCE_FIX_20261129.md.


Host deployment: owner confirmed arm supported/motor power off. Read-only status showed zero speeds and empty queue. Restarted current controller and UI; HTTP 200. COM4 absent, so connection/physical retest pending. Initial UI startup attempted Reset (failed because COM4 absent); relaunched UI with the correct PAROL6_UI_ATTACH_ONLY=1. No Home or motion commands issued.


2026-11-29 UI device-discovery fix (owner approved): Settings previously probed ten camera slots synchronously every ten seconds, including while hidden. Isolated measurement on this PC: 1447–1626 ms UI heartbeat gaps; background scan 23–24 ms. Settings now scans in an asyncio worker only while selected, caches results for ten seconds, shares pending work, discards hidden/closed-panel results, preserves selected serial/custom camera values, and skips unchanged dropdown updates. Initial dropdown construction no longer probes devices. Six new regressions cover responsiveness, overlap, caching, selection, cancellation, hiding, cleanup and discovery failure; total 230 focused checks passed. No firmware or motion changes. Backup: C:/Users/mattj/.cache/parol6-recovery/before-ui-discovery-fix-20261129. Read-only status showed zero speeds and empty queue before restarting only the UI in attach-only mode; controller process untouched. Physical smoothness confirmation remains pending.


2026-11-29 publication handoff: RC25 protocol/profile handshake succeeded on COM4 at 22:40. Home failed at 22:41 on J6 preflight stage 2/2 twice; sensor homing remains disabled, driver checks remain required, detailed cause/motor power state unconfirmed. Recorded for laptop handoff; do not confuse this with a proven switch collision. No motion issued during publication.


2026-12-04: Owner reports the J6 issue was theirs and requested reverting RC26 diagnostics. RC25 source restored; J6 sensor homing remains disabled. RC26 was never installed or host-deployed. Diagnostic source/artifact archived outside the repository; no root-cause detail supplied by owner.
