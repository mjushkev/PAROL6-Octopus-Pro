# Contributing

Thanks for taking an interest in this build.

Before opening a change, read [`docs/CURRENT_BUILD.md`](docs/CURRENT_BUILD.md),
[`docs/AGENT_HANDOFF.md`](docs/AGENT_HANDOFF.md), the project knowledge file and
the full safety notice. Identify whether values come from this build, upstream,
or historical material.

For software changes:

1. Code changes and checks do not authorize physical motion, flashing or power changes.
2. Add or update tests for protocol, safety, and motion behavior.
3. Run `SOFTWARE-FIRMWARE\scripts\test-commander.ps1` for Commander changes;
   run `test-all.ps1` separately for the historical protocol core. Native C++
   tests need an explicit compiler; report skips and physical limitations.
4. Keep generated files, build output, dependencies, and local evidence out of commits.

Bug reports are most useful when they include the exact board revision, firmware version, command used, expected result, and sanitized logs. Never post credentials, serial numbers you consider private, or instructions that bypass a safety interlock.
