---
name: parol6-movement-programs
description: Create or edit Python movement programs for this owner's PAROL6 robot in Waldo Commander, including Cartesian lines, circles, TCP pivots and joint sweeps, with top-of-file speed and acceleration controls and working offline toolpath previews.
---

# PAROL6 movement programs

Generate a complete, finite Python program that the user can open in Waldo
Commander. Resolve the repository root first. Default local output is
`SOFTWARE-FIRMWARE/windows/waldo_commander/programs` within that checkout.
Use a descriptive filename. Preserve existing user edits when modifying a program;
the editor buffer may differ from the saved file. Do not modify `.runtime` copies.

## Local authority

Read `PAROL6_PROJECT_KNOWLEDGE.md` and applicable `AGENTS.md` in the robot workspace
before generating motion. Follow the owner-selected configuration and preserve
`SAFETY_WARNING_AND_DISCLAIMER.md`. The usual workspace is
`C:/Users/mattj/Documents/PAROL 6`; locate it if moved.

Inspect current API source when changing API usage. Local entry points are
`SOFTWARE-FIRMWARE/windows/parol6_api_octopus/parol6/client/sync_client.py`,
`parol6/hardware_profile.py`, and Commander
`waldo_commander/services/path_preview_client.py`. Read current tool, TCP and
Ready configuration rather than importing robot coordinates from upstream videos.

## Required user controls

Immediately after the short module docstring, before imports and geometry, put:

```python
# Fractions of configured maximum; controller limits still apply.
# 0 = no motion commands; 1 = 100%.
SPEED = 0.50
ACCEL = 0.25
```

Honor requested defaults. Both controls accept finite numbers in **[0, 1]**.
Reject booleans, NaN, infinity and out-of-range values before issuing commands.
If either is zero, return without creating a robot client or sending motion.
Do not pass zero into the API as a special/default-speed value, clamp it to a
positive value, or claim editing a running script is an emergency stop.

Pass `speed=SPEED, accel=ACCEL` to every movement, including approach and return
moves. Do not retain the old demonstration's 0.50/0.25 validation ceilings.
`1.0` requests the full configured speed/acceleration; firmware limits, joint
constraints and controller overrides can reduce actual motion. Never change
those limits just to satisfy a program parameter. Avoid fixed durations that
override these controls. Scale completion timeouts for slow settings and geometry.

## Program structure and geometry

Use [assets/movement_program.py](assets/movement_program.py) as an adaptable
starter. Read it before copying. It includes known local client/preview handling
and a 35-move example; replace or simplify its geometry for the actual request.
Do not impose all 35 moves or the example's dimensions on unrelated routines.
Preserve entrypoint, parameter validation, completion and failure handling.

- Separate pure geometry construction from execution. Use six-value Cartesian
  poses `[x,y,z,rx,ry,rz]` in mm/degrees from `client.pose()`. Aggregate
  `status.pose` can be a flattened 4x4 matrix and is not interchangeable.
- Use `move_l` for straight Cartesian lines, `move_c(via=..., end=...)` for arcs,
  and `move_j(angles=...)` for joint sweeps. A circle can use four quarter arcs;
  avoid hundreds of tiny commands that make previews unnecessarily expensive.
- Distinguish an orbit (XYZ follows a circle) from a TCP pivot (XYZ fixed while
  orientation changes). A pivot about an external point also changes XYZ.
  State the frame and units. Design geometry with the actual tool/TCP and current
  joint limits; do not assume a full 360-degree wrist rotation is available.
- Default to one pass and a deliberate final pose. Keep explicit user requests
  for other repeat counts, start poses or tools; validate those choices rather
  than silently forcing the example's Ready/NONE assumptions.

## Commander and execution behavior

Provide `main()` and the normal `if __name__ == '__main__': main()` entrypoint.
Use the existing host through `RobotClient`; do not start a controller process.

Commander substitutes `PathPreviewClient` for offline previews. The starter
detects that actual class, positions **only that offline client** at its defined
start pose, and checks for an explicit `False` movement result. Never teleport
live hardware or treat a missing status as evidence that a client is offline.

For physical execution, verify home, stationary joints, expected starting pose,
empty queue and applicable tool/TCP state before moving. Keep a quick unchanged
start-state check. Do not auto-home, reset faults or disable motors as incidental
setup. When an explicitly requested no-gripper adaptation requires NONE, select
it only after checking the stationary Ready state and empty queue, wait for its
queued command, and confirm tool/TCP before reading the starting pose. Otherwise
preserve the requested tool configuration. Creating a program does not authorize
physically running it.

Use explicit command completion waits and check their result. A negative command
index or a timeout must stop the routine. RC24 `wait=True` convenience
handling raises on an unconfirmed completion; the stepping wrapper also checks
completion, while preview clients do not provide live acknowledgements. Preserve the
starter's distinction. On live movement failure, request the existing protective
stop, report a failed stop acknowledgement and re-raise; do not release the
gravity-loaded robot, automatically retry, reset or return home after a failure.

## Verification and delivery

Compile the generated source and exercise it with mocks: zero means no client
or motion, values 0.5 and 1 reach every motion method unchanged, invalid controls
are rejected, unhomed/wrong-start states send no moves, and movement failure
stops execution. Use `runpy.run_path` with a non-main run name or an import that
does not invoke `main()` when inspecting a generated file.

For new or materially changed geometry, run the existing **isolated offline
preview** and confirm all segments are valid; endpoints alone do not establish
that an entire Cartesian path is reachable. Report model verification separately
from physical execution. Do not add an automatic full-program preflight to the
generated script: the user removed that duplicate calculation. Retain normal
per-command controller planning and Commander previews. Keep standard colored
paths and the plain blue loading bar; a program request does not call for
changing the application's renderer or loading UI.

Deliver the saved program link, the two settings, its start pose/tool assumptions,
and the verification result. Do not claim a routine was physically tested unless
it was actually run with authorization.

## Retain lessons from fixes

The owner requests updating this skill whenever a movement-program issue is
fixed. Add the specific cause, prevention and meaningful regression check here
or in a linked reference; update affected starter code when applicable. Do not
merely record an error message or turn a workaround into an unrelated constraint.

- **Queued TCP offsets:** `set_tcp_offset` runs through the planner. Its client
  ACK classification must return the actual queued index, not success flag 1.
  Wait for that index before querying offset/pose. Check both application and
  restoration. Test the actual async client's ACK handling; a mock that applies
  offsets synchronously cannot reproduce this race.
- **Large waypoint messages:** offline preview bypasses UDP. A 65-waypoint RCM
  passed preview but failed live because the running host's receive buffer was
  only 1024 bytes (Windows error 10040). The corrected UDPTransport defaults to
  65535 bytes. Encode the actual command, check it fits the running transport
  and IPv4 UDP's 65507-byte payload limit, and test a real localhost socket
  round trip plus decoding. Source changes require restarting the controller
  before claiming the live receive limit is fixed. Do not hide this as a motion
  timeout, raise wait timeouts, remove completion checks, or divide a requested
  continuous sweep into stop-at-each-waypoint commands.
- Preserve the distinction between full offline geometry validation, client/
  transport integration testing and physical execution when reporting results.
- **Adapting the upstream showcase:** remove the SSG-48/pencil actions and
  replace upstream home/Cartesian targets with owner-derived geometry. The
  local three-point `move_c` cannot define a circle when start=end: generate
  two distinct half arcs or a closed waypoint path, and test the entire loop.
  Do not assume an upstream example is executable unchanged on this build.
- **Stale selected gripper:** removing gripper actions does not clear the host's
  SSG-48 selection. A no-tool showcase must establish NONE explicitly as above;
  merely rejecting the inherited selection prevents an otherwise valid program
  from running. Test starting with SSG-48 and a nonzero offset, applying the tool
  change only on command completion, and confirming NONE/zero before pose().
- **Missing showcase sections:** inventory upstream routines before adapting.
  Removing gripper/pencil handling must not also remove virtual-TCP straight
  lines and TRF roll/pitch/yaw rotations. Preserve each motion demonstration,
  resize it for owner limits, validate the entire path and restore the temporary
  TCP offset on success. Keep blended scan commands queued until the final
  unblended move; waiting after every blend can destroy the intended continuity.

- **After host reconnects:** compare direct `ping().hardware_connected` and
  controller/USB logs with the UI indicator. A persistent Commander client can
  remain disconnected while a new client succeeds. Recover the UI separately
  with attach-only/no startup Reset, preserve saved/unsaved programs, and verify
  the green indicator. Do not repeatedly restart the physical controller or
  attribute confirmed USB disappearance to program geometry.
- **Endpoint jitter / timed playback (RC16):** the host already plans acceleration
  and deceleration. RC15 used AccelStepper.run() toward each 10 ms sample, adding
  another stop profile and leaving significant pulse-position lag. Host endpoint
  boosts then caused a second acceleration; a fixed 2 deg/s boost caused creep.
  RC16 uses runSpeedToPosition() with timing-derived bounded rates, validates
  sampled velocity/acceleration before enqueue, and removes host endpoint boosts.
  Preserve exact endpoint checks, timeout, sensor guards, watchdog and hold-stop.
  Require TIMED_SAMPLE_PLAYBACK capability; this is a firmware + host update,
  not a script speed adjustment. Test the actual AccelStepper library (including
  reversals and all axes), rather than a rate-only mock that hides replanning.
  Observe physical tracking separately; J1/J2 pulse counts do not detect stalls
  in CR_OPEN mode, and this does not solve torque or motor heating problems.
  Report the queried TCP offset on errors instead of assuming +Z80 was applied.
- **Firmware/host rate-envelope mismatch (RC21):** `speed=1` uses the owner
  profile's configured per-joint ceiling (45 deg/s at the historical RC21 stage). If the firmware keeps an older
  lower Servo42C pulse cap for J1/J2, a valid second move can latch
  `FAULT_LATCHED (detail=128)` when its sampled J1 rate exceeds that stale cap.
  Keep the host planner and firmware pulse ceilings synchronized (J1=5,130 and
  J2=16,020 pulses/s for 45 deg/s at the owner's calibrated ratios), and replay
  the entire multi-move program offline before hardware execution. Do not hide
  this protocol mismatch by adding retries, resetting the fault, or lowering a
  program's speed fraction without identifying the cap mismatch.
- **Taught-point startup:** Commander's old blank template inserted non-waiting
  home(), queried status during homing and approached recorded points with
  Cartesian lines from standby. Require completed manual Home/Ready instead;
  never infer that a recorded reachable endpoint guarantees a reachable line.
  Validate each connecting path. For point-to-point intent, joint-space moves
  can preserve the destinations when a line fails; explicitly tell the owner
  about that path change. Preserve original taught points and user speed values.
  Bare recorded clients must close in the stepping bootstrap's finally block,
  without flushing failed blends, before Windows event-loop shutdown. Test
  both successful and failing scripts and preserve the original exception.
- **Camera teaching:** the camera defaults to Joint move and captures the actual
  joint angles, preserving the taught joint configuration without Cartesian IK.
  Straight line is an explicit selection and still needs whole-path validation.
  Camera capture appends rather than overwriting the cursor's existing point.
  Use a New program with the guarded top-level rbt client; reject capture during
  recording/playback, before homing, while moving or without valid joint data.
  Verify repeated captures preserve earlier points, both move types encode the
  proper coordinates and captured speed/acceleration, and preview uses Ready.
  New PAROL6 programs include a final Ready move at speed=0.5, accel=0.5,
  r=0. Keep the `# Return to Ready Cartesian` marker with its final command:
  camera/recording insertions use it to keep newly taught points before the
  return. Test multiple captures and end-of-file recording insertion ordering.

### Recorded positions at joint limits
With RC22 and its matching host, expected switch contact near a calibrated
boundary retains counted position and motor hold, cancels queued motion, and
permits retreat without Home. An interrupted program reports
`MOTN_LIMIT_REACHED`; stop that program rather than automatically resuming its
remaining moves. Require `BOUNDARY_STOP_RETENTION` capability. Unexpected
switch changes away from the boundary, invalid streamed samples, watchdog and
disconnect faults still require recovery; never relabel those as normal limits.

Whole-step status can round-trip slightly outside decimal degree limits (J4
8377/36 = 232.694444 vs 232.694). The MoveJ API canonicalizes exact quantized
boundary feedback and floating-point noise to that bound, preserving its motor
step target. Use full-precision captured positions; do not round to display
precision, widen limits, or broadly clamp arbitrary invalid targets. Regression
checks must cover holding a limit joint while another joint moves and rejecting
one additional outward step. Firmware faults remain distinct from client-side
range validation errors; do not reset or auto-home to hide either failure.

Joint Jog now has explicit Hold to jog / Step modes. Hold streams only during
the press; Step sends one selected increment on normal release. Teach by jogging
to a stationary point, releasing, then using the camera. Do not describe a hold
as enqueuing incremental moves. Owner's unresolved J6 idle heating and improved
but not qualified J2 loaded stalling do not establish higher usable limits;
current owner-selected envelope is RC25 at 80% upstream angular limits;
match its host/firmware capability contract before motion. Do not substitute stock API motor
step rates for this build's calibrated pulse-per-degree ratios.

## Ready submission and endpoint faults

Keep Reset/Home/Ready workflows sequential and guard UI callbacks against reentry
until final movement completion, not merely command acceptance. Await completion
before announcing Ready. Do not automatically retry a failed move or bypass its
reference requirement. A duplicate Ready submission while the first trajectory
is still planning can produce a stale starting-position snapshot; the host must
consider pending planner work as well as active playback before syncing feedback.
For endpoint faults, inspect duplicate command timestamps and trajectory continuity
before changing speed, endpoint tolerances, or firmware motion guards.

For joint-jog faults after Home/Ready, distinguish successful reference completion
from a later INVALID_PAYLOAD fault. A new JogJ must initialize from current
feedback even if a cancelled jog left the shared generator active; held-button
parameter refreshes must preserve the running generator state. Jog braking must
account for buffered feedback delay and stop before the joint boundary, rather
than waiting for feedback to reach it. Preserve position/speed/acceleration
validation; do not mask this failure with automatic rehoming or retry loops.

2026-09-14: Owner selected 45 deg/s and 120 deg/s2 for all joints (RC17, profile CRC9B106D49). These are software settings, not measured hardware maxima. J6 heating is owner-reported resolved; shoulder still requires lower per-move acceleration under high load. Retain per-program speed/accel fractions and matched host/firmware profile checks.
First-command regression: controller indices begin at0. Cancellation/completion sentinels must begin below0; test actual first Home playback after startup and after Reset. Never mask a discarded first command by emitting Home twice.


## Approved audit corrections (RC24, 2026-11-06)

- Blocking move helpers and Commander stepping now raise on an unconfirmed
  completion timeout. Explicit `wait_command()` still returns a boolean;
  check it. Never catch a timeout and continue, emit completion, or retry the
  next waypoint. Regression: a false wait produces no completion event.
- Re-selecting even the same tool resets the TCP offset. Apply the tool first,
  then the intended offset; await and verify both before reading the start pose.
  Regression: live state, dry-run state and planner agree after reselection.
- Preview starts with the current tool/variant/TCP snapshot and cannot change
  the live tool. Scripts should state their required starting configuration,
  rather than relying on opening a tab or generating a path to select it.
  Preview work is bounded during generation, including blended commands.
- RC24 requires EFFECTIVE_CALIBRATION in addition to earlier capabilities.
  The host checks effective firmware direction/polarity flags, pulse scales
  and limits against the owner profile. A mismatch requires investigation;
  do not weaken the handshake, rewrite stored calibration, or auto-home.
  A built image does not establish that RC24 is installed on the board.


## RC25 speed configuration (2026-11-29)

Current maximum joint speeds in J1–J6 order: [105.46875, 56.25, 79.578947, 112.5, 112.5, 121.5] deg/s; acceleration is three times each value. Cartesian maxima are 160 mm/s, 80 deg/s, 440 mm/s², 220 deg/s². SPEED=1 and ACCEL=1 request these configured limits, already 80% upstream; do not apply another .8 automatically. Jogging retains its separate .8 speed scaling. Existing scripts run faster at unchanged fractions. Match RC25 firmware/profile CRC 715F0746 and UPSTREAM_80_ENVELOPE before motion. Read docs/SPEED_ENVELOPE_RC25.md and the active profile; older 45/120 notes are historical. Homing is unchanged; Ready fractions remain .50/.25. Preserve J6 freewheel, and never assume its counted angle stays physically valid if displaced at rest.


## Fixed-rate endpoint sampling (2026-11-29)

A taught joint path at high acceleration can fail with INVALID_PAYLOAD at its final samples if TOPPRA duration is not an integer multiple of the 10 ms controller interval. The host must retain every full control tick before appending the exact endpoint: ceil(duration/dt)+1 samples, not floor(duration/dt)+1. The former code skipped one regular sample and compressed final deceleration, exceeding the firmware second-difference bound. Do not alter taught positions, loosen firmware limits, add retries, or lower program speed to conceal this defect. Regression test_interview_endpoint_sampling.py replays all five interview moves at .5/.8/1.0 through the real planner and production C++ StreamLimits validator, including stationary endpoint ticks. This is a host repair; RC25 firmware stays unchanged.


### Cartesian planning pauses (2026-11-29)
If straight-line moves pause between commands, measure planner time separately
from deliberate r=0 endpoint stops. The portable backend now shares compiled
FK/geometric Jacobians and an analytic weighted pose derivative between live
planning and preview; startup warms Cartesian kernels. Do not reintroduce
per-program full trajectory preflights or numerical differentiation wrappers.
Held-jog input suppresses/cancels preview work even when a status sample shows
zero speed. Preserve the 100 ms jog deadman timeout; do not lengthen it to hide
UI stalls. Offline math equivalence and firmware stream validation live in
test_preview_kinematics.py, test_stutter_regressions.py and
test_interview_endpoint_sampling.py. Physical smoothness still requires an
owner-supervised check; offline benchmarks cannot prove it.
