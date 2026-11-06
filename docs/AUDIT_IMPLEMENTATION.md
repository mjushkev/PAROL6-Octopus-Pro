# Approved audit implementation

Owner approved all findings on 2026-11-06. Work is on
`codex/approved-audit-fixes`; baseline tag `pre-audit-20261106` points to
`3a692b493b45ccb6fc31bd67765d24041d21ed2c` (RC23 source).

## Recovery

Before changes, a complete tracked-source ZIP, binary working-tree patch,
untracked custom gripper files, saved/runtime programs, NiceGUI settings and
the existing RC23 firmware artifact were copied to
`C:\Users\mattj\.cache\parol6-recovery\pre-audit-20261106`.
`SHA256.json` records hashes. Existing mechanical changes are not part of the
implementation commit. No current runtime dependency is replaced by test installs.

The implementation is one commit, tagged `audit-fixes-20261106`. To undo it,
first stop using Commander and stop its services with the arm supported and
motor power removed. In a terminal at the repository root, run:

```powershell
git revert --no-edit audit-fixes-20261106
```

This restores tracked source to the pre-audit state without discarding unrelated
mechanical work. If later edits conflict, stop and resolve them; do not use
`git reset --hard` or `git clean`. To return to the fixes, revert that rollback
commit. The source tag and external ZIP are independent recovery points.
A copy of this document is also kept as `RESTORE.md` in the recovery directory.

The installed movement skill has a separate backup, because it is outside Git:

```powershell
Copy-Item -LiteralPath "$env:USERPROFILE\.cache\parol6-recovery\pre-audit-20261106\installed-movement-skill-before.md" -Destination "$env:USERPROFILE\.codex\skills\parol6-movement-programs\SKILL.md"
```

Do not overwrite newer program/settings changes with backups unless those files
also need recovery. Existing runtime dependencies were not changed: clean install
validation used `.cache\parol6-audit-validation`, leaving `.cache\parol6-waldo`
in place. Source rollback therefore requires no dependency rollback.

Firmware on the board was not changed by this implementation. If RC24 is later
installed, restore the RC23 image from `firmware-rc23` in the backup together with
the reverted host. RC23 SHA256 is
`70070465764447ffdd93324d7bd4f0c0e6e460be10943ff684e2446cb9928252`.
That is a preserved compatible source/image pair, not a claim of verified
physical RC23 installation. Never pair the RC24 host with RC23 firmware.

## Scope and status

| ID | Approved repair | Status |
| --- | --- | --- |
| BUG-001 | Controller-aware program stop and Windows process-tree cleanup | Implemented |
| BUG-002 | Invalidate late planner output after failures | Implemented |
| BUG-003 | Serialize program start/stop lifecycle | Implemented |
| BUG-004 | Propagate blocking command completion timeouts | Implemented |
| BUG-005 | Honor joint-jog acceleration | Implemented |
| BUG-006 | Consistent repeated tool selection/TCP state | Implemented |
| BUG-007 | Preview must not select the live tool | Implemented |
| BUG-008 | Seed preview with current tool and TCP | Implemented |
| BUG-009 | Compare complete preview/render data | Implemented |
| BUG-010 | Preserve failed saves and original destinations | Implemented |
| BUG-011 | Bound preview collection during execution | Implemented |
| BUG-012 | Confirm connection and controlled mode transitions | Implemented |
| BUG-013 | Reject unbounded linear trajectory fallback | Implemented |
| BUG-014 | Require trusted fresh position for home output | Implemented |
| RISK-001 | Verify effective firmware calibration | Implemented |
| RISK-002 | Local-only direct-launch defaults | Implemented |
| RISK-003 | Reproducible portable installation | Implemented |
| RISK-004 | Bind MCP approval to exact action/source | Implemented |
| IMP-001 | Active-stack CI and meaningful regressions | Implemented |
| CLEAN-001 | Compatible rollback metadata | Implemented |

## Validation boundary

Tests/builds are offline with fake transports and separate ports/cache paths.
No Home, Ready, Reset, jog, live TCP change, program run or physical validation
is authorized incidentally by implementation. The existing host remains running
until a controlled restart is appropriate; new firmware is not automatically
flashed. Hardware limits, currents, grouped homing and J6 sensor-home disable
remain owner configuration.


## Validation results

- Clean Python 3.12 install in a separate runtime completed; portable Pinokin and
  TOPPRA remained selected; `pip check` reported no broken requirements.
- The focused active API/Commander/native regression command passed **210 tests**,
  with no skips, plus the Ready callback speed/acceleration/reentry check.
- Regressions cover late planner results, command timeouts, acceleration ramps,
  TCP/tool agreement, interior path/timing changes, atomic failed saves, duplicate
  Play, Stop ordering/failure ownership, real Windows descendant termination,
  preview isolation/budgets, mode-switch failure, home-output validity and exact
  MCP action binding. Native C++ checks mutate every axis's calibration fields.
- A disposable preview interpreter preserved an 80 mm initial TCP offset and
  stopped an otherwise infinite tool-selection loop at its collection limit.
- Separate fake-controller/UI processes returned HTTP 200 on temporary loopback
  ports with a separate status channel, then were reaped. This is startup evidence,
  not a complete browser interaction or physical motion test.
- RC24 PlatformIO build and ELF/flash-boundary verification passed:
  **64,588 bytes**, SHA256
  `9c01361ef8785df1d9214d7a7e56d38f8b352be2bf6bbe42af0bd9e060ecd023`.
  Owner profile files retain their original raw bytes/hash.
- Original backup hashes and the owner mechanical patch were verified unchanged.
  The portable and installed movement skills both passed structural validation.
- CI now installs the current portable stack, runs these API/UI/native checks and
  the fake-controller HTTP smoke. The workflow was added locally; a GitHub run
  has not been claimed.

## Deployment status

All 20 approved source repairs are implemented. RC24 is built locally, **not
SD-staged or flashed**. The original hardware host session was not restarted.
RC24 introduces a new matching-host/firmware requirement, so restarting the new
hardware host against an older image would intentionally refuse connection.
Deploy the matched pair before using the new behavior on the physical robot;
then perform supervised acceptance. No Home, Ready, Reset, jog, live TCP change
or program was sent to the physical robot during this work. No collision backend,
encoder feedback, current increase or motion-envelope change was introduced.
