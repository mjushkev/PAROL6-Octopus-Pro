# Changelog


### RC24 approved audit repairs, 2026-11-06

- Program Stop confirms controller cancellation after reaping the Windows process
  tree, retains IPC/ownership on failure, and serializes start/stop transitions.
- Blocking command timeouts now fail the routine; late planner output is discarded
  after failures. Joint jog honors its requested acceleration.
- Previews inherit tool/TCP state without selecting the live tool, compare full
  geometry/timing/metadata, and enforce command/point/collection budgets in-worker.
- Saves retain their original path and dirty tab on failure, using atomic replacement.
- Mode/port transitions stop old work and require valid connection feedback;
  mode switches no longer implicitly clear faults. Home output requires fresh,
  connected, referenced live position. Direct bind defaults are loopback.
- HELLO verifies effective six-axis calibration (35C6EEA7), alongside the unchanged
  owner-profile checksum. No calibration values, currents or motion limits changed.
- Pinned portable installation, active-stack CI, native calibration regression,
  compatible RC23 rollback metadata and movement skill lessons added.
- RC24 build/ELF verification passed; no SD staging, physical flash or live host
  restart. See docs/AUDIT_IMPLEMENTATION.md at the repository root for evidence.

## Unreleased

### RC23 homing travel and Ready speed, 2026-11-04

- Homing release, fast search, latch backoff and J5 standby travel now command
  12 deg/s (previously 7.2). Precision phases retain their previous speed:
  backoff margin 3.6 deg/s, slow latch and J4 final clear 2.52 deg/s. Homing
  accelerations, travel bounds, grouped order and sensor guards are unchanged.
- The Ready button's joint-speed cap increases from 25% to 50% (up to
  22.5 deg/s); its acceleration cap remains 25% (30 deg/s2). The selected UI
  speed/acceleration can request lower values. Existing recorded programs are
  not rewritten.
- All 11 native firmware checks passed, plus the Ready speed/acceleration and
  endpoint/reentry regression. Python syntax and targeted diff checks passed.
- PlatformIO and ELF verification passed. RC23 (64,460 bytes, SHA256
  `70070465764447ffdd93324d7bd4f0c0e6e460be10943ff684e2446cb9928252`)
  was staged at `D:\firmware.bin` and hash-verified. Existing `FIRMWARE.CUR`
  (RC21, 64,140 bytes) was preserved. Commander started in attach-only Hardware
  mode, returned HTTP 200, and logged no startup Reset. COM4 was absent; no
  controller flash, Home or motion was issued.

### RC22 recoverable movement boundaries, 2026-10-24

- Expected home-switch contact within the existing calibrated boundary window
  now stops pulses, cancels buffered motion and preserves counted positions and
  motor hold. Motion toward an asserted switch remains blocked. The host clears
  stale planner/executor work before acknowledging the stop; a fresh retreat
  command can move away without Reset/Home.
- Programs interrupted by a boundary receive `MOTN_LIMIT_REACHED`, so their
  remaining moves do not silently execute. Jogging returns to idle. Unexpected
  switch contact, invalid position/rate samples, watchdog, E-stop and USB loss
  retain their existing fault/reference rules.
- Cartesian jogging now follows IK through the joint position/braking planner
  and decelerates in joint space at reachability boundaries. New jogs initialize
  from current feedback; held-button refreshes preserve the running generators.
- Requires matching RC22 host/firmware via `boundary_stop_retention`. The image
  built and passed ELF verification: 64,460 bytes, SHA256
  `ed3426854c45d4351ff95d4e8260bfbd99c648acea5f6270a70a290c30aa0fc0`.
  SD staging and physical acceptance are pending; the card is not mounted.
- 115 focused offline checks passed, including actual IK jogging, delayed
  feedback, all-axis both-direction limit/retreat checks and native production
  firmware/AccelStepper harnesses.

### RC21 J1/J2 trajectory-limit synchronization, 2026-09-20 (built and staged)

- The host planner already requested the owner-selected 45 deg/s envelope for
  all six joints, but the firmware's J1/J2 Servo42C pulse ceilings were still
  the older 36 deg/s values. A full-speed showcase move could therefore latch
  `FAULT_LATCHED (detail=128)` on J1 even though the target was inside its
  configured position limits.
- J1/J2 coordinated pulse ceilings now match 45 deg/s (5,130 and 16,020
  pulses/s). The firmware remains responsible for rejecting out-of-range
  samples, and the normal owner position/sensor guards are unchanged.
- RC21 built and passed the ELF verifier. The 64,140-byte image was copied to
  `D:\firmware.bin` and read back successfully with SHA256
  `8f0e7c34928113588d82fac2cc0e0eb0a131f26fab35d8d252d0c459fed1ed0f`.
-  The existing `FIRMWARE.CUR` remained unchanged at 64,140 bytes with SHA256
  `0284414485ed923ad3bc7d5ffe4bf3e44a870371c6210aeb84868168cb84d801`.
  This is SD-card staging only; the controller has not been flashed.

### RC20 homing speed adjustment, 2026-09-20 (built and staged)

- Homing phases now command 120% of their previous speed. The phase
  acceleration remains at 100%, so the shoulder does not receive a sharper
  torque demand. Travel bounds, switch guards, staged order, J6 sensor-home
  disable, and normal program/jog limits are unchanged.
- PlatformIO and the ELF verifier passed. The packaged RC20 image is 64,140
  bytes with SHA256
  `0284414485ed923ad3bc7d5ffe4bf3e44a870371c6210aeb84868168cb84d801`.
  It was copied to `D:\firmware.bin` and read back successfully. The existing
  `FIRMWARE.CUR` was preserved at 63,656 bytes with SHA256
  `4636923f2866e48af27657476a4b4336a0bcf26558e689e8ac172e2b01e869e8`.
- This is SD-card staging only; the MCU has not been flashed and no Reset,
  Home, or robot motion was performed.

### RC17 compatibility restored with I/O panel retained, 2026-09-18

- Restored the RC17 P6B1 capability contract so the host accepts the verified
  RC17 image again. The RC18 home-failure diagnostic capability remains an
  optional extension; the I/O panel keeps its read-only stable switch-byte
  indicators and uses raw telemetry only when a newer controller advertises it.
- Pinned the source release metadata and firmware manifest back to
  `1.0.0-commander-rc17`. The verified 63,656-byte RC17 image was copied to
  `D:\firmware.bin` and read back with SHA256
  `4636923f2866e48af27657476a4b4336a0bcf26558e689e8ac172e2b01e869e8`.
  Existing `FIRMWARE.CUR` (64,268 bytes) was preserved.
- This is SD-card staging only. No MCU flash, Reset, Home, or robot motion was
  performed.

### RC19 restored pre-RC18 J2 homing behavior, 2026-09-18 (source candidate; binary build blocked)

- Removed the RC18-only J2 persisted direction/polarity preflight. Homing now
  uses the calibrated direction and input polarity exactly as the prior logic
  did, while retaining the existing active-switch direction guard and bounded
  release/seek/backoff/latch state machine.
- Removed the RC18-only 350 pulse/s and 900 pulse/s² J2 homing override. J2
  uses the selected owner motion profile again. Grouped homing, J6's disabled
  sensor homing, J5 standby, hold behavior and status diagnostics remain.
- Kept the P6B1 capability/profile contract unchanged so the current host can
  communicate with the installed RC18-compatible image. The candidate is
  `1.0.0-commander-rc19` with the same owner-profile CRC `9B106D49`; no complete
  RC19 binary was produced. The source compiled through `main.cpp`, then the
  PlatformIO link/archive step was blocked by Windows Device Guard when it
  launched `arm-none-eabi-gcc-ar.exe`. No SD copy, flash, Reset, Home or robot
  motion was performed.

### RC18 guarded J2 homing and fault diagnostics, 2026-09-14 (built; live handshake compatible, image identity unverified)

- J2's Home phases now use the documented gravity-lift ceiling of 350 pulses/s
  and 900 pulses/s², scaled down for slower latch passes. Normal movement limits
  are unchanged.
- Home preflight rejects a persisted J2 home direction or switch polarity that
  disagrees with the selected owner profile, before scheduling any stage motion.
- P6B1 status now reports instantaneous and debounced sensor input levels and
  records the joint, phase, stage and reason when Home faults. Commander errors
  identify the switch state and advise inspection before Reset/Home. A required
  capability bit prevents the updated host from attaching to firmware that
  cannot provide these diagnostics.
- The I/O panel shows live active/clear indicators for all six J1-J6
  home/limit input signals, using each joint's configured input polarity. It
  now starts at 380 px wide, expands only if its content needs more width, and
  measures height from the rendered controls. It ignores stale oversized
  saved dimensions, remains resizable, and clamps to the viewport.
- Added native homing regression cases for active-at-start J2 retreat and
  mismatched stored calibration. Firmware source checks passed, but the native
  executable scenarios were skipped because no native compiler is installed.
  PlatformIO build and ELF verifier passed; 8 firmware source checks and 41
  focused offline host/protocol tests passed. The 64,268-byte image
  is `dist/commander-1.0.0-rc18/firmware.bin`, SHA256
  `3f51bb3e74f49753d0cfa37426ac9d694dde81fe9809d0f830ae9723ffef0547`.
  It was copied to the removable FIRMWARE card as `D:\firmware.bin` and
  verified by read-back; `FIRMWARE.CUR` was preserved at staging time. MCU
  installation was not checked from the card. Follow-up: COM4 was initially
  absent because the controller USB cable was unplugged. Once connected,
  Windows enumerated COM4. The existing controller process was stale and sent
  a P6B1 capability mask missing bit 2048 (`home_failure_diagnostics`), which
  the board correctly rejected. Restarting Commander and its controller
  backend with automatic homing disabled and attach-only UI startup loaded the
  current host code; the handshake then passed with queue 512, watchdog 250 ms
  and owner-profile CRC `9b106d49`. This proves protocol compatibility, not the
  exact installed image identity. No firmware flash, Reset, Home or robot
  motion was commanded. Python and JavaScript syntax checks passed; the browser
  regression could not reach its assertions because its simulator-controller
  fixture failed to become ready.

### RC14 grouped homing and appearance preview, 2026-09-06 (not deployed)

- Firmware Home stages are J1+J2, then J3, then J4+J5+J6. Each member runs
  its existing guarded homing state machine independently; the entire stage
  must finish before the next begins. J1 stays manual until repaired and
  explicitly switched to Auto; J6 sensor homing remains skipped. A failure
  stops the group, retains existing driver hold and invalidates references.
- Hovering a component option highlights its mesh in cyan and restores its
  saved material on leave/close. Color choices are Gray, Black and Yellow.
- Matching RC14 firmware and host restart required (profile CRC `b9db3558`).
  Firmware build/verifier and 74 offline checks passed. Isolated browser
  verification confirmed hover switching, dismissal restoration and colors.
  No SD write, live-service restart or robot motion performed.

### Shared J4/TCP alignment, 2026-09-06 (restart pending)

- Move J4's render-only half-turn into shared URDF/FK/IK geometry and remove
  the separate display offset. TCP gizmo and model use the same tool transform.
  J4 model offset is -126.5625 degrees; physical homing, signs and limits unchanged.
- 70 offline regressions passed, including equivalence with the previously
  rotated display at multiple poses. No live motion or restart performed.

### RC13 Ready-pose amendment, 2026-09-06 (not deployed)

- Owner-selected J4 Cartesian Ready angle changes from 20 to 53 degrees:
  `[0,30,30,53,-170,30]`. Home, standby, limits, directions and model mapping
  remain unchanged. RC12 endpoint settling fix retained.
- Updated both calibration profiles and matched firmware profile CRC to
  `4be75aa8`. Matching firmware installation and host restart required.

### RC12 endpoint settling, 2026-09-06 (not deployed)

- Repeated zero-rate samples for the same unfinished firmware target retain
  its existing bounded tracking rate instead of forcing 1 pulse/s. New targets,
  explicit speed changes, acceleration, limits and switch protections unchanged.
- Keep the five-second endpoint timeout and exact completion check; report
  target, feedback and remaining steps when timeout occurs.
- 79 focused offline regressions passed; RC12 firmware built and verified.
  SD installation required. No robot motion or live-service restart performed.

### Recoverable gizmo reach rejection, 2026-09-06 (restart pending)

- Live ServoL uses a bounded local IK search without random restarts. Rejected
  targets end the valid buffered stream with FINISH via IDLE, retaining motor
  hold and home reference without disabling a healthy controller. A new valid
  target can resume. Genuine firmware faults still require explicit recovery.
- Surface asynchronous controller errors in Commander; clear stale drag targets,
  serialize sends, and flush short-drag updates before release. Stop/Home/new-drag
  generation checks prevent delayed callbacks from restoring old targets.
- 158 distinct offline tests passed. No live restart or motion performed;
  firmware, calibration, speed/current settings and protections unchanged.

### J3 owner Cartesian ceiling, 2026-09-06 (host restart pending)

- Set the shared IK positive J3 ceiling to 90 degrees instead of applying the
  legacy 0.8-radian upper margin. Calibrated hard maximum stays 90.329 degrees;
  other margins and inward recovery remain unchanged. No firmware update.
- Thirty offline boundary/profile/motion-audit tests passed. This does not fix
  the separately observed firmware fault after unreachable gizmo targets.

### RC11 explicit Home / visual J4 correction, 2026-09-06 (not deployed)

- Home explicitly resets/re-enables the controller, then runs native homing,
  reports rejection visibly, and does not move to Cartesian Ready afterward.
  Stale gizmo drag targets are cleared; Stop cancels the Home continuation.
- Owner-selected J5 post-home standby is now -50 degrees (formerly -130).
  Both calibrated profiles and firmware profile checksum are updated together.
- Fast home seek ceiling is 270 degrees, further bounded by each calibrated
  joint span plus the existing 5-degree backoff allowance. Asserted-switch
  direction guards, initial release, slow latch and holding behavior remain.
- J4 receives a render-only 180-degree offset. Physical homing, signs, limits
  and FK/IK mapping are unchanged; physical Cartesian alignment is unvalidated.
- RC11 firmware builds and verifies successfully. Installation and matched
  service restart are still required; no physical motion testing performed.

### RC10 acknowledged stop / retained idle reference, 2026-09-06 (not deployed)

- Software stop uses a separate UDP endpoint, cannot be discarded by jog's
  receive-buffer drain, and reports success only after firmware acknowledgement.
  Disabled controllers cannot execute late plans; cancelled command indices
  remain discarded after Reset. UI jog inputs and pending ready callbacks stop.
- Healthy stationary Reset/Stop can preserve home, checked in firmware before
  cancelling targets. Faults, moving stops, reconnect and torque release still
  invalidate it. Ready queries the post-Reset reference and homes only if needed.
- The software-stop dialog offers explicit torque release only after the owner
  confirms mechanical support. Release drops all driver enables and invalidates
  home. No automatic release merely because speed reaches zero.
- New required capability bit 9 gates matched RC10 firmware/software. Motor
  current, speed, calibration, directions, switch routing and J4 mapping unchanged.

### RC9 gravity-hold / recovery incident repair, 2026-09-06 (not installed)

- Recoverable stream/limit/watchdog faults stop pulses and preserve existing
  driver enables rather than deliberately releasing gravity-loaded joints.
  All stored home references are invalidated. Native homing no longer removes
  hold between phases or after each completed joint.
- New capability-gated HOLD_STOP command separates software stop-and-hold from
  raw motor release. Hardware power-cut E-stop remains independent; driver
  faults and loss of power can still remove holding torque.
- No automatic fault clear on reconnect. Explicit acknowledged Reset clears
  the fault without restoring home or releasing hold. Reject stale homed status
  and cancel all queued commands on faults/recovery.
- Physical HOME always runs the reference sequence and discards queued Cartesian
  targets first. Reset-to-Default cannot skip homing using a pre-reset UI flag.
- Refill primed motion streams per sample instead of holding another four-point
  batch. Retain the watchdog and fault on real producer starvation.
- Launcher rejects stale/partial running services instead of silently presenting
  old code as the updated release. No automatic process termination.
- J4 alignment deferred for owner images; calibrated profile, speeds and currents
  unchanged. See `docs/COMMANDER_RC9_INCIDENT_REPAIR.md` for validation limits.

### RC8 active home-switch direction guard, 2026-09-06 (not installed)

- A pressed J2 or J3 native input overrides the cached-homed standby shortcut:
  HOME executes the firmware release/seek/backoff/slow-latch sequence. Missing
  or stale native input telemetry also requires a real reference sequence.
- Every firmware pulse service blocks movement toward an asserted configured
  home input, even without a switch transition. Checks include actual velocity
  as well as target direction; raw assertion is immediate, release debounced.
  Opposite-direction release remains permitted. J1 manual and J6 no-tool sensor
  exceptions are unchanged. Pins, directions, limits, currents and rates are unchanged.
- HOME has a 180-second host budget for the owner's sequential travel and
  explicitly requests a motor stop on timeout instead of leaving firmware homing.
- New P6B1 capability bit 7 prevents the updated host accepting firmware without
  this guard. RC8 built via normal PlatformIO binary generation and ELF-checked
  packaging. Native no-hardware homing/jog tests and host regressions added.

### Control-path audit, 2026-09-06 (not deployed)

- Isolate compiled robot constants by source/profile/runtime fingerprint;
  invalidate generated URDFs when model offsets/signs change.
- Fail and stop on trajectory endpoint timeout instead of reporting success;
  reject invalid limit vectors and recovery across the opposite boundary.
- Clear stale USB status/home-command state on disconnect; retain successful
  seeded portable IK solutions; apply stationary firmware waypoints even when
  they cancel an older active target.
- 129 focused regression/unit tests passed; normal firmware build and existing
  static safety-invariant checks passed. No SD flash or physical motion.
- Owner-confirmed J4 model offset corrected by -90 degrees relative to the
  prior display (143.4375 -> 53.4375), shared by visualization and FK/IK.
  Physical homing, calibrated zero, directions and limits remain unchanged.
  The full parity audit remains in progress; see
  `docs/COMMANDER_AUDIT_2026-09-06.md` for scope and remaining validation.

### Added

- Commander firmware `1.0.0-commander-rc7` and matching host profile apply the
  owner-requested 80% reviewed speed/acceleration envelope to all six joints
  (36 deg/s and 96 deg/s^2). J1/J2 Servo42C pulse limits now match that
  envelope, with 8 us STEP pulses and owner-profile recommendations of
  1600 mA for J1 and 1800 mA for gravity-loaded J2; 2000 mA remains the motor
  rating ceiling rather than the default. Buffered USB motion
  now starts with 120 ms of lookahead and refills every 40 ms, eliminating the
  zero-margin queue underruns seen during jogging. Calibrated home switches may
  clear while moving away or activate within two degrees of their home boundary;
  every other sensor transition remains fail-closed. Firmware fault replies now
  include the latched fault bitmask for diagnosis.
- Commander adds a dedicated Reset-to-Default control, safely normalizes an
  in-progress/blank jog step field, and keeps each jog direction enabled until
  that joint is actually at its calibrated limit. Click/hold classification now
  uses a cancellable monotonic task, so each quick press produces exactly one
  step and a held press streams continuously until release. Rapid joint and
  Cartesian step presses are serialized against completed pose feedback so no
  click reuses and overwrites a stale target. The default action
  clears a software stop and moves to the owner-profile Cartesian-ready pose
  `[0, 30, 30, 20, -170, 30]`, running the calibrated homing sequence first
  when the robot is not referenced. The Home action still ends at the owner's
  requested `[0, 0, 0, 0, -130, 0]` standby.

- Commander jog/step reliability repair: P6B1 timing-derived rates are now
  clamped to the exact calibrated firmware limits, so integer step sampling
  cannot turn a valid step into `INVALID_PAYLOAD`, release motor hold, and
  force a USB reconnect. Commander also clears stale browser press/timer state
  whenever motion becomes unavailable, making the next click a fresh step.
- The TCP coordinate pointer now follows the selected reference frame (world
  axes for WRF translation; tool axes for TRF translation and rotation) and
  refreshes orientation on wrist-only motion even when TCP XYZ is unchanged.
- The end-effector TCP transform gizmo is interactive again. The pinned
  NiceGUI fork attached TransformControls to `record.mesh` but emitted events
  through an undefined variable; install now applies a fail-closed, idempotent
  runtime repair and launch verifies it before Commander starts.

- Commander firmware `1.0.0-commander-rc5` opens the owner-verified J1/J2
  active-low Servo42C interfaces only after the checksum-gated P6B1 session
  clear. The clear path now aborts all motion, releases holds, disables every
  driver, empties the queue, and returns an idle acknowledgement before the
  host reports a connection. This restores J2 preflight and grouped homing
  after every controller reboot without weakening the boot-local output gate.
  While J6 has no end effector, grouped Home skips its sensor move, assigns its
  current startup position as a temporary 0 degrees, and retains the calibrated
  direction plus fixed -180 to +180 degree containment for manual operation.
  The owner-selected motion stage is raised to 50% for J3-J6; J1 and J2 retain
  their separately validated lower Servo42C pulse and acceleration ceilings.

- Per-component 3D model appearance controls in Commander. Combined URDF link
  meshes are split into their disconnected physical shells at runtime, so the
  operator can click covers, housings, shafts, and other separate components
  and assign persistent colors and opacity without changing kinematics or the
  collision model.
- A responsive 520 px control-panel layout that keeps the software E-stop and
  every joint-jog row visible at 1280×720, gives Settings the full card width,
  and prevents horizontal Settings scrolling.

- Commander `1.0.0-commander-rc1`: a fork of Waldo Commander main at
  `3de942af856f1727eaa01dc8f8d81d7cf564cb6d`, adapted to
  `PAROL6-MATTJ-001` with the measured limits, directions, pulses-per-degree,
  mapped URDF, J5 −130° standby and persistent J1 Manual/Auto homing selector.
- Checksum-gated P6B1 direct-USB transport and separate Octopus H723 firmware:
  CRC32C, monotonic sequence rejection, exact owner-profile handshake,
  512-point firmware queue, 120 ms host lookahead, graceful finish-and-hold,
  30 ms underrun grace, 250 ms watchdog, 100 ms homing heartbeat, sensor and
  soft-limit guards, and out-of-band STOP.
- Reproducible pure-Python ELF-to-SD-image packager for Windows environments
  where application control blocks `arm-none-eabi-objcopy`, with flash-vector,
  sector-boundary, profile and SHA-256 manifest checks.
- One-click Windows install/start scripts with Simulator and checksum-gated
  Hardware acceptance modes. Hardware mode remains capped at 10% and visibly
  warns that the portable Windows runtime has not restored collision checking.

- Stage 3 Robot Commander foundation: a direct-USB, local multi-waypoint
  program editor with live-pose capture, all-six-joint target editing,
  per-waypoint 1–10% speed and 0–60 second wait, repeat/reorder, JSON
  import/export, complete-program dry-run validation, continuous supervised
  holding torque between moves, and fail-closed STOP/disconnect/error handling.
- Windows backend program planning and deterministic `0.9.1-motion-rc` USB
  parsing/transport, covered by the expanded 83-test offline suite.
- Owner-reported functional validation of installed `0.9.1-motion-rc`, including
  calibrated joint motion, synchronized moves, homing and J5's −130° standby.
- `0.8.2-calibration-rc` adds a J1-only, non-motion temporary manual-zero
  command for operation while the J1 home sensor is unavailable. It disables
  every driver, assigns the current J1 step position to 0°, clears stale J1
  limits, identifies the runtime source as `MANUAL_TEMP`, and never persists a
  false homed state across reboot. The Site gives J1 a short manual-position
  workflow, records the temporary method in JSON, and homes only J2-J6 in its
  grouped sensor-homing action.
- `0.8.1-calibration-rc` adds a pre-configuration `RAW_JOG` direction test:
  each press moves one unhomed joint exactly 2° in a physical motor direction,
  independent of the saved logical mapping. The redesigned Site uses one
  setup-motion enable, one selected-joint workbench, automatic J1/J2 interface
  setup, a four-step direction/home/limits/done flow, and continuous hold jog
  after homing. Firmware still owns the one-axis, token, timeout, sensor,
  travel-cap, driver-disable, and STOP interlocks.
- `0.8.0-calibration-rc` adds J1-J6 sensor homing at a relative 0° reference,
  retained per-joint home-seek direction, logical positive/negative direction,
  sensor polarity, and captured minimum/maximum angles. Calibration is stored
  in CRC32C-checked inactive-slot-first flash records, and captured limits are
  enforced by firmware for tap and hold motion. The Site adds a one-joint
  calibration workflow, per-joint reset, Home All after calibration, and a
  checksummed JSON export for final-software implementation.
- `0.7.5-motion-rc` lets a held joint accept the next same-joint `JOG` or
  `HOLD` command without a separate motor-hold release. The firmware checks
  the held-axis and guarded sensor baselines before the handoff; different
  joints, sensor transitions, STOP, heartbeat loss, and focus loss remain
  driver-disable paths. Current and speed remain at the approved
  commissioning starts until load and thermal evidence supports staged tuning.
- `0.7.4-motion-rc` makes a normal hold-to-jog release stop at the exact
  commanded position and atomically engage stationary holding torque. Focus
  loss, sensor transitions, heartbeat loss, and STOP remain fail-safe driver
  disable paths; the new `HOLD_RELEASE` command is token- and confirmation-bound.
- `0.7.3-motion-rc` adds token-bound, one-axis stationary motor hold with
  host-heartbeat, sensor-transition, STOP, and explicit-release safeguards.
  J1/J2 remain open-loop Servo42C with dormant encoder integration.
- `0.7.2-motion-rc` restores the physically proven 1,000 microsecond
  active-low Servo42C clock pulse and temporarily caps J1/J2 at 500 clock
  pulses/second after 0.7.1 produced buzzing, jerking, and unreliable Tap moves.
- `0.7.1-motion-rc` corrects the temporary low-torque TMC2209 setting by
  applying the approved commissioning starts: 700 mA RMS on J3-J5 and 450 mA
  RMS on J6. Per-move UART readback and fault preflight remain mandatory.
- `0.7.0-motion-rc` with 3-45 degree/second adjustable press-and-hold jogging,
  400 ms dedicated hold supervision, a 45-degree per-press travel cap, faster
  acceleration profiles, and the upstream-derived serialized homing order
  J2 → J3 → J4 → J6 → J5. J1 homing remains hard-locked.
- Motion-control Site controls for speed selection, pointer/keyboard hold and
  release, automatic STOP on focus loss, and one-button guarded J2-J6 homing.

- `0.6.0-motion-rc` H723 firmware with nonblocking acceleration-limited jogs,
  `GENTLE`/`NORMAL`/`BRISK` profiles, repeated 0.25-10 degree relative moves,
  two-second host supervision, tokenless STOP, live relative positions, and
  bounded clear/seek/backoff/slow-latch homing for J2-J6. J1 homing is rejected
  in firmware until its sensor passes.
- Motion-control Site with six joint cards, global jog increment/profile,
  boot-local Servo42C arming, live home inputs, guarded homing setup, prominent
  STOP, controller logs, and three sequential one-axis test programs.

- Reproducible `0.5.0-commissioning` H723 firmware for all six joints, with
  J3-J6 TMC2209 UART preflight, guarded J1/J2 Servo42C setup, token-bound
  1/5/10-degree single-joint moves, one move per joint per boot, limit aborts,
  watchdog coverage, automatic driver disable, debounced STOP0-STOP7 readings,
  and raw T0-T3/POWER-DET observations.
- Browser-based direct-USB commissioning console with firmware identity checks,
  live sensor and limit display, TMC preflight controls, per-joint bounded jogs,
  explicit safety acknowledgements, a boot-only J1/J2 interface gate, and a
  timestamped test log.
- Retained evidence for the successful J6 bounded motion observation.

- Phase 0 repository scaffold, immutable source lock, decisions, hardware gate
  ledger, traceability matrix, and safety documentation.
- Phase 1 simulation-only protocol core with COBS, CRC32C, strict framing,
  replay-window enforcement, authentication helpers, golden vectors, and a
  deterministic fake ESP/MCU stack.
- Explicit output interlock model that defaults every physical output off and
  refuses arming while hardware commissioning is incomplete.
- Bounded simulated trajectory validation, HMAC message tags, PCAP capture and
  replay support, and a completed one-million-input fuzz campaign.
- Pre-wiring tutorial for the owner-reported fully assembled/unwired robot,
  including routing order, connector allocation, power-domain topology,
  driver/sensor instructions, continuity records, and explicit hardware gates.
- Owner-selected direct USB primary transport, deferred ESP/USART2 path,
  USB-only logic bring-up checklist, and updated wiring/progress records.
- Windows USB enumeration evidence for the attached Octopus Pro V1.1 H723:
  CDC on COM4 with VID 0483 and PID 5740; firmware identity remains unverified.
- Passive COM4 observation evidence: the port opened successfully, no bytes
  were transmitted, and no unsolicited firmware banner appeared in 10 seconds.
- Outputs-disabled Octopus Pro V1.1 H723ZE USB CDC identity firmware with a
  pinned reproducible build, `0x08020000` vector verification, compile-time
  command-parser checks, bootloader-preserving microSD guide, and Windows
  identity verifier.
- Successful identity-image microSD installation and USB verification on COM4,
  including the expected descriptor, exact identity/status responses, and
  fail-closed rejection of `MOVE`.
- Separate output-disabled H723 safe-core image with independent watchdog,
  heartbeat timeout logic, CRC-checked dual-slot selection, bounded event log,
  USB diagnostics, reproducible packaging, and a prepared post-flash verifier.
- Successful safe-core microSD installation and COM4 verification, including
  watchdog-ready/config diagnostics, heartbeat response, `NOT_COMMISSIONED`
  state, and fail-closed rejection of `MOVE`.
- Separate, unflashed `0.3.0-service-core` image with fixed-buffer canonical
  binary USB framing, CRC32C/COBS runtime self-test, 64-frame replay rejection,
  fixed diagnostic/NACK payloads, and compiled-out motion/power outputs.
- H723 dual-sector flash persistence for safe configuration and append-only
  events, with 32-byte aligned records, CRC validation, inactive-slot-first
  commits, interrupted-write recovery tests, and a hard application/storage
  linker boundary at `0x08040000`.
- Reproducible service-core packaging plus a read-only post-flash verifier for
  watchdog/storage readiness, flash boundaries, replay rejection, and blocked
  `MOTOR_ENABLE`.
- Separate, unflashed J6-only diagnostic image for the first low-energy motor
  observation: exact MOTOR5 pins, TMC2209 UART/version/fault validation, 250 mA
  RMS, 160 microsteps, arm token, one jog per boot, automatic disable, IWDG,
  reproducible packaging, and an execution-gated COM4 verifier.
