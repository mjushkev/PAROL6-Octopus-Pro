# Repository cleanup — 2026-11-04

The cleanup makes the default GitHub page describe the current owner build and
keeps a clone useful for a different agent. No git history was rewritten.

## Removed from the source tree

7,457 generated/stale files were removed from the workspace:

- Two copies of generated TMCStepper Doxygen HTML/JavaScript/image output
  (7,412 files). Library source, licenses and dependency metadata remain.
- Generated AccelStepper HTML documentation and old checked-in PlatformIO/editor
  metadata under the original F446 reference projects.
- The ST-Link driver installer ZIP (`en.stsw-link009.zip`), which is not needed
  by the active USB/SD Octopus workflow. Retrieve official drivers from the vendor
  if actually needed, rather than distributing an old installer in source.
- The copied upstream funding widget. Upstream credit remains explicit in the
  main README and license/source manifests.
- Three orphaned owner-demo test modules importing deleted, superseded programs.
  They were not tests of the current saved showcase or controller.
- The unused RC15 `endpoint_settle_harness.cpp`, which asserted the superseded
  per-sample braking behavior. The active timed-playback harness remains.

The two tracked 0.9.0/0.9.1 firmware binaries and their distribution READMEs were
removed from the Git index (local copies preserved). Firmware output belongs in
local `dist` or a deliberate release asset. Historical hashes remain in the
release manifest. The cleanup commit's parent and upstream commit
`77597de127a844990965189f0e6062e2551a2842` preserve source provenance.

## Preserved and reorganized

- Current source changes and regression tests through RC23 are committed.
- Contradictory top-level status/planning files now route to current docs;
  their full original snapshots live in `SOFTWARE-FIRMWARE/docs/history`.
- Existing subsystem docs are marked as reference material, with current
  configuration/setup links.
- The saved owner program is copied to `examples/showcase_final.py`; live
  programs, unsaved editor state and `.runtime` were not rewritten.
- The movement-program skill/template are included under `skills/`.
- Mechanical/manufacturing files, BOM, URDF, reference firmware source, portable
  runtime dependency source, H723 board definitions and license notices remain.

## Deliberately local

Downloaded toolchains, virtual environments, `.pio` output, logs, caches,
NiceGUI storage and local program runtime files are ignored, not published.
Existing local toolchains/rollback artifacts are not deleted merely to make the
GitHub tree smaller. No physical controller command, flash or motion is part of
this repository cleanup.

The focused test runner is now documented separately from the old protocol
suite. A build takes an explicit Python interpreter instead of requiring a
Codex-specific runtime and `tmp` package directory. The installed package
snapshot is diagnostic context, not a claim of a qualified clean-machine installer.

## Verification for publication

- 148 focused Commander checks plus Ready callback regression passed, both in
  the working tree and a Git-index export without local `.pio`/runtime files.
- All 83 historical protocol/core checks passed after updating stale tests for
  the current J5 standby and selected speed-cap contract.
- Firmware build and ELF verification passed through the explicit-interpreter
  build script, reproducing the RC23 image SHA256 in the current environment.
- Wiring app lint, production build and rendered-page test passed.
- Entry-document links, profile equality/hash, release versions and tracked-file
  hygiene pass the new repository check. Credential-pattern scan found no candidates.
- Both calibration JSON files are marked `-text` in `.gitattributes`; Git must
  preserve their raw bytes because line-ending normalization changes the exact
  hardware handshake checksum.

The untracked local `STL/Done/WRIST/Untitled.3mf` slicer project is preserved
outside this publication. It was not treated as disposable or as an established
runtime/manufacturing dependency without evidence.

Subsequent owner update: the mechanical groups were moved out of `STL/Done`
into their corresponding `STL` directories. The owner requested publication
of those changes, including `STL/WRIST/Untitled.3mf` and the adapted Octopus
enclosure STEP file. The old electronics enclosure/lid and unused mounting
plates were removed in that update.
