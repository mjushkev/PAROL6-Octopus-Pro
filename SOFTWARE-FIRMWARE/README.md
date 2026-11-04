# PAROL6 owner controller stack

The active application is the Windows **Waldo Commander fork + PAROL6 API fork +
Octopus H723 Commander firmware**. Current source: **RC23**. Earlier Web Serial,
calibration, safe-core and bridge prototypes are retained for engineering history;
they are not interchangeable with the active P6B1 controller.

- [Current configuration](../docs/CURRENT_BUILD.md)
- [Install, build and test](../docs/SETUP.md)
- [Agent handoff](../docs/AGENT_HANDOFF.md)
- [Repository map](../docs/REPOSITORY_MAP.md)
- [Changelog](CHANGELOG.md)
- [Validation ledger](PROJECT_ACCEPTANCE.md)

| Active path | Role |
| --- | --- |
| `windows/Start-PAROL6-Commander.ps1` | Simulator/Hardware launcher |
| `windows/Install-PAROL6-Commander.ps1` | Internet-connected Windows installer |
| `windows/waldo_commander/` | UI, teaching, editor, previews and model appearance |
| `windows/parol6_api_octopus/` | FK/IK, planning, execution and P6B1 transport |
| `firmware/octopus_h723_commander/` | Active H723 firmware and native harnesses |
| `config/robot.mattj.calibrated.json` | Authoritative owner calibration |
| `scripts/build-octopus-commander.ps1` | Build/verify/package Commander firmware |
| `scripts/test-commander.ps1` | Focused offline Commander regression checks |

`RELEASE_MANIFEST.json` records current and historical images separately. A
staged image is not evidence of installation or a successful physical test.
The root safety notice applies. Physical collision checking remains unavailable.
