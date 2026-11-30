# Agent handoff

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


## Read first

1. Root [`AGENTS.md`](../AGENTS.md).
2. [`CURRENT_BUILD.md`](CURRENT_BUILD.md) for current values and unresolved work.
3. [`PAROL6_PROJECT_KNOWLEDGE.md`](../PAROL6_PROJECT_KNOWLEDGE.md) for provenance
   and history. Later dated amendments supersede older settings.
4. [`SETUP.md`](SETUP.md), [`REPOSITORY_MAP.md`](REPOSITORY_MAP.md) and the
   [changelog](../SOFTWARE-FIRMWARE/CHANGELOG.md).

Do not substitute stock PAROL6 hardware, currents, motion limits or material
assumptions for the selected owner configuration.

## Source authority

- Configuration: `SOFTWARE-FIRMWARE/config/robot.mattj.calibrated.json` and the
  identical API copy under `parol6/profiles/`. Changing them requires updating
  the complete checksum-matched host/firmware contract.
- Controller: `firmware/octopus_h723_commander/src/main.cpp` and headers.
- Planning/execution: API `commands/`, `motion/`, `server/segment_player.py`,
  `server/motion_planner.py`, `server/transports/octopus_buffered_transport.py`.
- UI: Commander `components/control.py`, `editor.py`, `simulation_engine.py`;
  preview in `services/path_visualizer.py`, `path_preview_client.py`; geometry
  and materials in `services/urdf_scene/`.
- Program guidance: [`skills/parol6-movement-programs/SKILL.md`](../skills/parol6-movement-programs/SKILL.md).
  Use this portable copy when a local installed skill is unavailable.

## Operational invariants

- Editing, previewing, building and testing do not authorize physical motion.
  Do not issue Home, Ready, Reset, jog, TCP changes or programs incidentally.
- The owner requests host restart when needed. Inspect live status first; do
  not kill a session during motion. Set `PAROL6_UI_ATTACH_ONLY=1` and
  `PAROL6_NOAUTOHOME=1`; verify HTTP 200 and no startup Reset. A successful
  profile/capability handshake alone does not identify an installed binary.
- Preserve torque on communication/limit faults. Expected boundary stops,
  faults, explicit torque release and untrusted position are distinct states.
- Standard colored paths and the plain blue loading bar are intentional. Do
  not add a duplicate whole-program trajectory preflight to live programs.
- Home groups and disabled J6 sensor homing must match the profile. J1 defaults
  to manual; its sensor repair is unconfirmed.
- Camera capture appends joint-space taught points by default. Cartesian lines
  require whole-path reachability. Keep the final Ready marker so captures
  insert before the return move.
- Generated programs expose top-of-file `SPEED` and `ACCEL`. Preserve owner
  programs and unsaved editor/`.runtime` content. Program-generation fixes must
  update the skill with cause, prevention and a meaningful regression.
- Collision checking is intentionally outside scope. Never describe previews,
  step counts or Servo42C hardware encoders as collision or stall protection.

## Resuming work

Run `git status`, read the release manifest, and inspect actual USB/host state.
The current source/image is RC24, SD-staged and read-back verified 2026-11-29; physical installation remains unverified.
RC23 remains the previous SD-staged image; its physical installation was unconfirmed.
RC24 requires a matched host/firmware pair with EFFECTIVE_CALIBRATION.
See AUDIT_IMPLEMENTATION.md for rollback and implementation evidence.
Runtime caches and build outputs are local, not prerequisites supplied by Git.
Run the offline checks before touching hardware. Keep measured, owner-reported,
offline and pending evidence distinct.

Next work is owner-supervised matched RC24 deployment and installation/Home/Ready/boundary-retreat
verification. Record results in the acceptance ledger. Continue from the current
stack rather than restarting the historical commissioning plan. Old diagnostic
tools use different protocols; check their intended firmware before use.


2026-11-29 latest source: RC25 upstream80, built offline, not yet installed.
The owner requested 80% upstream speed/acceleration. Profile CRC is 715F0746;
effective geometric calibration remains 35C6EEA7. Preserve J6 freewheel.
Read SPEED_ENVELOPE_RC25.md before deployment; old host/profile must not be mixed
with the new image. Earlier RC24 staging notes are historical.


2026-11-29 latest runtime: RC25 profile previously handshook successfully on COM4 (715F0746). Host performance changes now deployed; see PERFORMANCE_FIX_20261129.md. Current restart finds COM4 absent. Offline validation passed; physical smoothness remains pending.
