# Repository map

## Active stack

`SOFTWARE-FIRMWARE/windows/waldo_commander` is the UI/editor.
`windows/parol6_api_octopus` is the Python backend, including the portable
Pinokin/TOPP-RA source required on Windows. `firmware/octopus_h723_commander`
is the H723 firmware. `windows/runtime_patches` patches the pinned NiceGUI build.

The root calibration JSON, its bundled API copy and firmware constants define
this robot. The API's packaged `parol6/urdf_model` is required at runtime;
root `PAROL6_URDF` is upstream reference. Keep both until a deliberate packaging
change replaces that dependency.

## Context and reusable material

- `docs/`: current build, handoff, setup and cleanup record.
- `docs/media/`: owner-supplied build photos and demo video used on the repository homepage.
- `PAROL6_PROJECT_KNOWLEDGE.md`: detailed upstream review and dated decisions.
- `skills/parol6-movement-programs/`: portable program guidance/template.
- `examples/showcase_final.py`: copy of the owner's saved demonstration.
- `STL`, `BOM`, `Building instructions`, `Print table`, `PAROL6_URDF`, `Images`:
  fabrication/model/reference assets. Owner mechanical groups are organized
  under `STL/ELBOW`, `STL/UPPER_ARM`, `STL/UTILITY` and `STL/WRIST`; the adapted
  Octopus enclosure STEP file is under `STL/BASE`.

## Historical or alternative tools

| Path | Purpose |
| --- | --- |
| `SOFTWARE-FIRMWARE/firmware/octopus_h723` | Recovery/commissioning source; board definitions required by the active build |
| `SOFTWARE-FIRMWARE/wiring-app` | Earlier Web Serial commissioning UI |
| `SOFTWARE-FIRMWARE/windows/parol6_backend`, `shared/protocol` | Earlier custom backend/protocol with its own dependency-free tests |
| `SOFTWARE-FIRMWARE/firmware/esp8266_bridge` | Deferred ESP work, not active USB transport |
| `quick_motor_step_gui` | Old isolated motor tester, incompatible with Commander firmware |
| `PAROL6 control board main software`, `PAROL6 control board test code` | Original F446/TMC5160 reference source, not Octopus firmware |
| `Extras` | Upstream experimental examples |
| `SOFTWARE-FIRMWARE/docs/history` | Superseded status/planning snapshots |

Do not delete board definitions, portable dependency sources, meshes, profiles
or licenses as apparent duplicates. See [cleanup rationale](REPOSITORY_CLEANUP.md).

## Local generated state

`.pio`, `dist`, binaries, virtual environments, downloaded toolchains (`tmp`),
caches, logs, reports, NiceGUI storage and program `.runtime` files stay out of
Git. Owner programs stay local; reviewed examples belong under `examples/`.
Runtime normally lives in `%USERPROFILE%\.cache\parol6-waldo`.
