# Setup and offline checks

Run commands from the repository root. Use Python 3.12 and PowerShell on Windows.
Installation downloads dependencies; an offline wheelhouse/clean-VM installer
has not been qualified. No setup/check command below authorizes robot motion.

## Commander

```powershell
.\SOFTWARE-FIRMWARE\windows\Install-PAROL6-Commander.ps1 -Python C:\path\to\python.exe
.\SOFTWARE-FIRMWARE\windows\Start-PAROL6-Commander.ps1 -Mode Simulator
```

The installer creates `%USERPROFILE%\.cache\parol6-waldo\.venv`, installs the
portable Pinokin/TOPP-RA sources, the local API/UI forks and the pinned NiceGUI
patch. The simulator uses the owner's profile. The UI opens on port 8080; the
backend uses UDP 5001. Avoid running a second controller against the same ports.

For the configured physical robot, after checking firmware/profile compatibility:

```powershell
$env:PAROL6_UI_ATTACH_ONLY = '1'
$env:PAROL6_NOAUTOHOME = '1'
.\SOFTWARE-FIRMWARE\windows\Start-PAROL6-Commander.ps1 -Mode Hardware -ComPort COM4
```

Verify the actual COM port. Keep starts/restarts attach-only; Home/Ready are
deliberate operator actions. The launcher refuses stale/partial services rather
than killing them. Support the arm/remove motor power before intentionally
restarting a session that may be holding it. See the current build's limitations.

## Commander regression checks

After installation, install test-only dependencies into that environment:

```powershell
$python = "$env:USERPROFILE\.cache\parol6-waldo\.venv\Scripts\python.exe"
& $python -m pip install pytest pytest-asyncio pytest-timeout
.\SOFTWARE-FIRMWARE\scripts\test-commander.ps1 -Python $python
```

To execute native C++ firmware/AccelStepper harnesses as well, supply a C++17
compiler. Without it, native tests report skips; that is not native validation.

```powershell
.\SOFTWARE-FIRMWARE\scripts\test-commander.ps1 -Python $python -NativeCxx C:\path\to\g++.exe
```

The runner uses fake serial and selected no-hardware tests, not browser fixture
tests or program execution. It checks profiles, timed playback, boundaries,
retreat, camera teaching, transport, first-Home behavior and Ready callbacks.
It does not prove physical collision clearance or loaded motor performance.
`docs/RUNTIME_SNAPSHOT.json` records observed package versions for diagnosis;
the pinned source references and installer remain the setup authority.

The older, separate protocol core still has dependency-free checks:

```powershell
.\SOFTWARE-FIRMWARE\scripts\test-all.ps1 -Python $python
```

Do not confuse that legacy suite with validation of the current Commander stack.

## Build Commander firmware

The build takes an explicit Python environment; Codex runtime folders and `tmp`
downloads are not required. Install PlatformIO and pyelftools in a build venv:

```powershell
py -3.12 -m venv .venv-build
.\.venv-build\Scripts\python.exe -m pip install platformio==6.1.19 pyelftools==0.32
.\SOFTWARE-FIRMWARE\scripts\build-octopus-commander.ps1 -Python .\.venv-build\Scripts\python.exe
```

PlatformIO pins the STM32 platform/framework/toolchain and motion libraries in
`firmware/octopus_h723_commander/platformio.ini`. It downloads them on first use.
The verifier checks owner-profile copies, firmware invariants, application origin
and flash boundaries. Packaging validates the binary against the ELF and writes
`SOFTWARE-FIRMWARE/dist/commander-1.0.0-rc24/firmware.bin` plus its manifest.

Copy to an identified firmware SD card only when requested; read back SHA256
against the generated manifest and preserve `FIRMWARE.CUR`. Card staging does
not establish installation. Keep `RELEASE_MANIFEST.json` and the acceptance
record explicit about build, staging, flash and physical verification.

## Programs and previews

Open a New program, Home then Ready manually, jog to a stopped point, and use
the camera button to append it. Joint move is the default; Straight line is an
explicit choice requiring a reachable connecting path. New captures insert
before the final Ready marker. Preview can run offline; do not add a second
whole-program trajectory check to live scripts.

Your editable programs and runtime copies are intentionally ignored by Git.
[`examples/showcase_final.py`](../examples/showcase_final.py) preserves the saved
owner showcase without modifying the live editor. Copy it into the editor only
after reviewing its points, speeds, tool and starting-pose assumptions.

## Historical tools

The Web Serial wiring app uses Node 22 (`npm ci`, `npm run dev` in
`SOFTWARE-FIRMWARE/wiring-app`). It and older commissioning firmware are
documented for history, not as alternative launch instructions for Commander.


## Portable runtime and local networking

The Windows installer resolves the vendored portable Pinokin/TOPPRA packages
and both applications together using `windows/runtime-constraints.txt`; the
normal package resolver must not replace portable Pinokin with a native wheel.
Use `-RuntimeRoot C:\path\to\isolated-runtime` to validate a clean environment
without changing the working runtime. Direct UI and controller launches now bind
127.0.0.1 by default. An explicit `--host` is required for intentional LAN access;
these robot command endpoints are not authenticated remote services.

RC24 requires EFFECTIVE_CALIBRATION, including effective fingerprint 35C6EEA7.
Do not restart a hardware host against an older image and expect it to connect.
See [audit implementation and rollback](AUDIT_IMPLEMENTATION.md) before deployment.
