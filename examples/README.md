# Owner examples

`showcase_final.py` is an unchanged copy of the owner's saved **Showcase Final**
program. It expects a stopped, homed robot at the configured Ready joint pose.
It contains full-envelope moves, several at calibrated joint boundaries, and
returns to Ready at speed=0.5/accel=0.5. Its full-speed acceleration may be too
high for a loaded/extended shoulder. It has no gripper actions.

Do not import or execute the file during setup/tests: it creates a robot client
and submits movement at top level. For offline inspection use AST parsing or
Commander's isolated preview. Reachability is not physical collision checking.
The copy does not establish RC23 physical acceptance.

New generated programs should use the repository's movement-program skill,
with explicit top-of-file speed and acceleration controls. Existing taught
points and owner speed settings are preserved in this historical example.
