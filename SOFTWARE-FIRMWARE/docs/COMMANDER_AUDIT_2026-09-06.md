> Subsystem/history reference. For current configuration and startup, use
> [Current build](../../docs/CURRENT_BUILD.md) and [Setup](../../docs/SETUP.md).
> Dated firmware versions and settings in this document describe that subsystem/revision.

# Commander control-path audit — 2026-09-06

## Status and scope

This is an in-progress audit, not a claim of full standard-PAROL6 equivalence
or a line-by-line review of every vendored file. Owner-specific calibration
remains authoritative. Review has concentrated on the active Commander API,
model mapping, conversions, Cartesian IK, command dispatch, segment playback,
USB transport and Octopus setpoint execution, with comparison to the pinned
official firmware. Historical diagnostics and all vendored dependencies have
not been exhaustively reviewed in this pass.

Sources: official robot snapshot `77597de127a844990965189f0e6062e2551a2842`,
Waldo snapshot `3de942af856f1727eaa01dc8f8d81d7cf564cb6d`, API snapshot
`829c2c73051c18d9cbf2e4cb07508a1557f63294`, and the owner profile in
`config/robot.mattj.calibrated.json` (CRC32C `9B9E50DA`).

## Corrections implemented in source

- Numba disk caches previously retained imported calibration/speed constants.
  Four velocity-ratio tests failed with an old cache (a half-limit J1 movement
  returned a ratio of 4.5 rather than 0.5). Profile/source/environment-specific
  cache directories now prevent reusing those kernels across revisions.
- Generated URDF cache keys now include the actual direction/zero mapping.
  Different mappings use different files, published atomically, so a mapping
  edit cannot silently reuse old XML or overwrite another running model.
- Joint limit checks reject non-finite or incorrectly sized vectors before
  entering the compiled six-axis loop. Recovery cannot cross the opposite
  hard limit; IK-margin recovery cannot move outward or cross the opposite margin.
- Segment playback no longer declares success after only 200 ms of endpoint
  lag. It allows five seconds by default, then fails, cancels queued work and
  requests a disabled priority stop rather than advancing the program. The
  main dispatch loop preserves that stop instead of overwriting it with IDLE.
  This checks reported step position, NOT encoder-confirmed physical position.
- Disconnect clears cached status and command-edge state. Reconnection cannot
  report an old homed frame or suppress the first new HOME based on an old edge.
- Portable IK now accepts a successful seeded solution using the same residual
  threshold as its final success test. It no longer searches random branches
  after already finding an acceptable nearby solution.
- Firmware now applies a waypoint even when its target equals current step
  position, cancelling any older in-flight target without enabling an otherwise
  inactive axis. Previously that waypoint was silently skipped.
- Motion-pipeline and one command-setup fixture now use owner-coordinate
  targets, instead of unreachable stock-coordinate targets. Assertions and
  physical limits were not weakened.

## Unchanged owner configuration

No edits to profile JSON, measured limits, raw positive/home directions,
sensor pin mapping, currents, pulses per degree, J1 Manual/Auto selection,
J2/J3 active-start release/re-latch, J4 positive final clear, J5 -130-degree
standby, temporary unreferenced J6 zeroing, or the 36 deg/s and 96 deg/s²
firmware envelope. No physical motion or SD-card operation was performed.

## Owner-confirmed J4 model correction

The owner clarified that the elbow is J4 and requested a -90-degree correction
relative to its prior displayed home, with no change to physical homing.
`MODEL_ZERO_OFFSET_DEG[3]` is now 53.4375 degrees, previously 143.4375 degrees.
The shared mapped URDF applies it to visualization and FK/IK. Owner-coordinate
joint values, step conversion, direction signs, homing and limits are unchanged.
No firmware update is needed for this offset alone. Both Commander and the
controller must restart together to load the same corrected geometry.
Post-correction validation: 49 profile, mapping/FK/IK, unchanged-step-zero,
motion-pipeline, velocity and audit-regression tests passed. Both calibration
JSON copies retain SHA256
`60040102597e6a67dcc8f48aa38856046629724aec4b8edb207cb78b3b451553`.

## Active-at-rest switch repair (RC8)

Owner requirement: J2/J3 resting on an active switch must run the reference
sequence when HOME is pressed; no further toward-switch pulses while active.

- Native J2 bit 6 / J3 bit 5 electrical levels are decoded using the unchanged
  active-low owner profile. Either active, absent telemetry or telemetry older
  than 250 ms forces HOME through the inline firmware sequence, even when
  cached host flags say all joints are homed. Clear, fresh inputs retain the
  existing referenced-standby shortcut. This does not reset controller position
  simply because the browser opened.
- The previous firmware guards compared transitions to their starting input.
  An already-pressed switch could therefore be ignored. All five pulse-producing
  services now also check the active level and raw direction before `run()`.
  Both pending target and current velocity are checked: reversal deceleration
  cannot emit residual toward-switch pulses. This is independent of the joint's
  homed flag. J1 manual/J6 disabled-sensor exceptions remain as configured.
- Assertion uses the instantaneous GPIO read; a release must also clear the
  existing eight-sample debouncer. Seek pulses pause immediately on contact;
  debounced contact then advances the homing state machine normally. Initial
  release still allows up to 30 degrees opposite the configured raw home
  direction, then seek up to 90 degrees, backoff/clear margin and slow re-latch.
  Neither current, speed nor calibration was changed.
- The sequential HOME host budget is 180 seconds (the inherited 45 seconds
  could expire during normal owner travel). Timeout requests DISABLE/priority
  STOP and disables further host motion. This retains existing stop semantics;
  a software stop is not a mechanical brake or certified safety function.
- Protocol capability bit 7 is now mandatory on both ends. Updated host and
  RC8 must be deployed together; old RC7 is intentionally rejected by the new
  host. The fake P6B1 simulator tests packet/routing contracts only; actual
  homing logic was separately compiled from production functions with native
  GPIO/stepper test doubles, not inferred from the packet simulator.
- 42 focused tests passed: 6 native firmware tests (including exhaustive guard
  truth table, J2/J3 active-start sequence, immediate contact, debounced release,
  stuck-active bound, jog/hold reversal inhibition and all pulse-site coverage),
  plus 36 host routing/protocol/transport tests. No physical motion was issued.
  Another 57 audit/profile/motion-pipeline/Ruckig/controller tests passed after
  isolating the J4 flange test from a TCP selected by a preceding pipeline test
  (99 total across the two final runs).

## Remaining parity questions / validation (unchanged)

- All owner-to-model zeros/signs still need measured physical-pose validation.
  FK/IK round trips establish mathematical consistency, not physical accuracy.
- Stock IK margins currently subtract 0.8 rad (45.84 degrees) from this owner's
  J3 maximum. Their physical meaning must be translated against the confirmed
  model mapping; do not simply remove a protection to make more buttons work.
- The inherited velocity-ratio code includes J4/J6 differential coupling while
  the Octopus dispatch drives axes independently. Establish the actual wrist
  transmission relationship before changing either mapping or speed accounting.
- Host waypoints are already acceleration-profiled, but the firmware separately
  runs AccelStepper acceleration to each target. Loaded tracking, coordinated
  path fidelity and reversal behavior need instrumented validation; endpoint
  convergence alone is not proof of accurate Cartesian paths.
- IK-enablement shared-memory inputs/results merit a coherence and freshness
  audit; button availability is not an independent hardware safety layer.
- Windows portable collision checking is not implemented. Open-loop operation
  cannot detect missed steps. Native tool/gripper and I/O hardware capabilities
  must not be inferred from Commander displaying their standard UI controls.
- E-stop status must not be inferred solely from USB being alive if USB can
  keep the Octopus powered after motor/main-power removal. Confirm the actual
  power topology and independent feedback before claiming physical E-stop telemetry.

## Deployment boundary

Validation: **129 tests passed** across the audit regressions, measured profile,
step conversions, wrist velocity ratios, motion pipeline, Ruckig, TOPP-RA,
system/reset commands, message/wire packing, P6B1 protocol and fake-serial
transport. Result XML: `.cache/commander-audit-2026-09-06.xml`.
`git diff --check` passed. These are software/simulation checks, not loaded
physical tracking, collision or thermal acceptance tests.

The normal PlatformIO build completed successfully, including the existing
pin-set, watchdog, profile, required-symbol and flash-boundary verifier. A new
RC8 candidate is packaged at `dist/commander-1.0.0-rc8/firmware.bin`, 61,596
bytes, SHA256 `fe681860b29ef7a2e1bbadabeb60719a8479fbae19e06e378e7ffc9a2cd00177`.
Packaging validates the normal toolchain binary against ELF load segments;
it does not replace the normal binary-generation tool. RC7 was not overwritten.
No SD card was written. The candidate includes the earlier stationary-waypoint
fix; matching host includes the earlier audit fixes and J4 model correction.

Physical acceptance remains required: support gravity-loaded links, keep the
power-cut E-stop accessible, and verify at low homing speed that each active
J2/J3 switch first releases in the correct direction and completes both passes.
The guard blocks commanded pulses after detecting an input; it cannot prevent
inertial overrun, falling after torque removal, wiring faults or missed steps.

The patched local portable Pinokin package was rebuilt/reinstalled from the
checked-in source for tests. The running robot services were not restarted:
these changes must not be assumed active in the current browser/session.
