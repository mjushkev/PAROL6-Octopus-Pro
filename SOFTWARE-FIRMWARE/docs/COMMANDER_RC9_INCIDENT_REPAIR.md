> Subsystem/history reference. For current configuration and startup, use
> [Current build](../../docs/CURRENT_BUILD.md) and [Setup](../../docs/SETUP.md).
> Dated firmware versions and settings in this document describe that subsystem/revision.

# RC9: gravity-hold and homing recovery repair

## Evidence and scope

Owner reports J2/J3 went limp while using the Cartesian gizmo under load, then
HOME moved toward already-pressed switches after manual repositioning. The
16:16:13 controller log recorded FAULT_LATCHED detail 32 (queue underrun), then
automatically reconnected. The previous firmware fault path called disable_all;
the previous connect path automatically cleared faults and also disabled motors.
That establishes a software path capable of removing support, not a measured
proof that it was the sole cause of the reported fall. Running process start
times also preceded the latest host homing/model modifications. A 45-second
home timeout in the log corroborates the older host code remaining active.

This candidate addresses commanded torque release, stale-reference recovery,
physical Home routing, and unnecessary four-sample refill delay. It does not
claim that Windows scheduling can never starve the stream or that open-loop
holding torque can always support the robot. No current or speed increase.

## New behavior

| Event | Motion/torque | Reference and recovery |
| --- | --- | --- |
| Underrun, communication watchdog, limit fault | Cancel targets/queue; preserve already-enabled axes | Fault stays latched; all home references invalid |
| Software Stop/protective Estop/host DISABLE | HOLD_STOP cancels pulses, retains enables | Position invalid; no stale trajectory resumes |
| Reconnect | HOLD_STOP; no automatic CLEAR | Fault remains; old frame cannot revalidate home |
| Explicit Reset | Acknowledged CLEAR; retain enables | Clears fault, not position uncertainty |
| Physical Home | Cancel pending Cartesian work, run firmware sequence | Active J2/J3 release away first, then seek/backoff/latch |
| Native homing phase/axis completion | Cancel that axis's target without EN-off | Completed axes retain support during following axes |
| Raw STOP / physical main-power E-stop | Raw STOP releases drivers; physical E-stop cuts power | References invalid / lost; support arm before removal |

HOLD_STOP is message 13, required capability GRAVITY_HOLD_RECOVERY is bit 8.
RC8 and older firmware are rejected by the updated host. Existing calibration
CRC32C remains 9B9E50DA. The host's software Estop is a protective stop, not a
certified emergency-stop circuit; it now matches its original documented intent
to retain holding torque. No physical E-stop circuit was changed or bypassed.

Enabled TMC drivers are checked without momentarily disabling/reinitializing
them during rehoming. A failed driver preflight still disables the affected
axis. Raw fault-stop cancels commanded steps immediately rather than executing
an unvalidated braking trajectory through a pressed switch. This can lose
physical steps under load, which is why the reference is invalidated even when
the electrical enables remain asserted.

## Tests and deployment

Combined offline regression run: 116 tests passed in 35.40 seconds, including
the native firmware harness and host protocol, recovery, motion and calibration
tests. No real serial connection was used by this test run.

Native C++ tests compile production homing, step-stop and fault functions with
GPIO/stepper doubles. They exercise both J2/J3 raw directions, active-start
release, raw contact blocking before debounce, slow latch, stuck-switch bounds,
residual toward velocity on reversals, preserved hold on homing completion,
all-axis target cancellation and reference invalidation on faults, repeat fault
idempotence, and the separate explicit release path.

Python fake-serial tests exercise the starvation/fault/hold/Reset/Home lifecycle,
reconnect preserving faults/hold, Home cancelling queued Cartesian targets,
old-frame rejection, ERROR-only fault latching without reconnect, old firmware
capability rejection, and host queue cancellation/reference invalidation.
Packet-simulator Home is only a protocol stand-in; physical homing behavior is
tested separately by the native production-function harness.

Normal PlatformIO build and flash/pin/profile verifier succeeded. Candidate:
`dist/commander-1.0.0-rc9/firmware.bin`, 61,868 bytes, SHA256
`93d13fc39de07ac4e826b18552129f8092a6971026ed249cdf9e72974d616165`.
Both calibration JSON copies remain SHA256
`60040102597e6a67dcc8f48aa38856046629724aec4b8edb207cb78b3b451553`.

No SD write, physical motion, runtime restart or live fault clear was performed.
The launcher now rejects old/partial running services; it does not kill them.
The existing Commander error log also contains an Application Control DLL-load
block from an earlier launch attempt. No security-policy workaround was attempted.

## Still required before use

- Inspect slipped belts, pulleys, couplers and printed stops for damage; a
  software fix cannot establish that the mechanism is intact.
- Support gravity-loaded links independently and verify input levels with motor
  power off. Then qualified, low-speed no-tool acceptance must verify active-start
  homing and interruption/hold without risking an unsupported fall.
- Power loss, MCU reset, driver thermal/electrical faults and torque overload can
  still let the arm fall. Electrical holding is not a brake; sustained hold also
  produces heat in the owner's PLA+ structure. Do not leave it unattended.
- J4 has always been assembled on the owner's other side of the physical stop.
  Await owner photos/model comparison before another offset/sign change or any
  further physical Cartesian/gizmo acceptance. Earlier J4 mapping remains in
  source, not newly validated by these changes.
- The broader parity/Cartesian tracking/collision audit remains incomplete; see
  `COMMANDER_AUDIT_2026-09-06.md`. This is a candidate repair, not production
  certification or a claim that all robot functions are physically validated.
