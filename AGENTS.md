# PAROL6 project context

Read the current snapshot in `docs/CURRENT_BUILD.md` and the continuation rules
in `docs/AGENT_HANDOFF.md` as well as the knowledge file below. Current source
is Commander RC25 upstream80 (owner reports all latest software/firmware tests successful on 2026-12-09; RC26 diagnostics remain reverted). Older dated milestones in the knowledge file are history,
not current configuration. Build/SD staging does not prove physical installation.
The portable movement-program skill is `skills/parol6-movement-programs/SKILL.md`.

Before answering or changing anything related to PAROL6, read
`PAROL6_PROJECT_KNOWLEDGE.md`. It records the exact upstream snapshot, source
hierarchy, mechanical/electrical/firmware specifics, and known conflicts found
during the repository-wide review.

Treat the **Owner-selected build configuration** in that file as authoritative
for this particular robot. Upstream hardware values remain reference data only
where they conflict with the owner's selected controller, motors, drivers,
computer, printer, or material.

The official upstream baseline is commit
`77597de127a844990965189f0e6062e2551a2842`. Reference source/mechanics are retained;
generated library documentation and local build/editor output were removed (see
`docs/REPOSITORY_CLEANUP.md`). Use the checked-in source file
itself when an exact value, line, drawing, or mesh is needed. Do not silently
resolve disagreements among the current BOM, the 2023 assembly manual, legacy
files, firmware, and URDF; identify the source and version being used.

This is experimental robotic hardware with electrical, motion, pinch, heat,
and stored-energy hazards. Preserve the safety constraints in
`SAFETY_WARNING_AND_DISCLAIMER.md` and never infer that an open-source file is a
certified or production-safe design.
