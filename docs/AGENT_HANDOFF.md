# Agent handoff

## Latest operating status - 2026-12-09

The owner reports that tests of the latest software and firmware are completely
successful. Current source remains **RC25 upstream80**; RC26 diagnostics were
reverted. This is owner-reported operational acceptance, not a new automated
suite run or on-device binary readback. See [acceptance evidence](../SOFTWARE-FIRMWARE/PROJECT_ACCEPTANCE.md#owner-acceptance--2026-12-09).

Recorded technical evidence includes the COM4 P6B1 profile handshake (715F0746),
230 focused offline checks, and the documented planning/UI performance tests.
J1 remains manual and J6 sensor homing remains disabled. Earlier J6 preflight
failures are historical reports; no specific root cause was established. Do not
reintroduce diagnostics or bypass driver checks based on those reports alone.

For laptop setup follow [Setup](SETUP.md). COM ports are machine-specific.
Transfer local programs and UI settings separately; do not copy virtual environments.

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
Continue from RC25 upstream80 and the owner's 2026-12-09 successful-test report.
Do not restart the old RC23/RC24 deployment plan. Profile CRC is 715F0746;
effective calibration CRC is 35C6EEA7. Preserve J6 freewheel and the matched
host/firmware capability requirements. Read [speed configuration](SPEED_ENVELOPE_RC25.md)
before changing the envelope.

Runtime caches and build outputs are local, not prerequisites supplied by Git.
Use [Setup](SETUP.md) for a new machine, and transfer local owner programs and
UI settings separately. Run checks appropriate to each change; keep measured,
owner-reported and independently verified evidence distinct.

The README is the recruiter-facing showcase. Keep detailed configuration and
operational caveats here and in Current build. The supplied photos and video are
under `docs/media/`. Preserve upstream attribution when describing contributions.
