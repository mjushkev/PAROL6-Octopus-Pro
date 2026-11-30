# Commander stutter fix — 2026-11-29

Logs showed held jog refresh intervals of 120–131 ms against a 100 ms
deadman lifetime. This explains temporary stopping without losing position;
it does not prove every UI freeze has the same cause. Preview work was also
restarted around teach/jog stops.

Offline reproduction using the current 15-move runtime interview program
measured warm Cartesian planning at 3.434–4.054 s with the original portable
backend, versus 0.575–0.771 s after the change. These are planning timings,
not physical travel or browser frame-rate measurements.

Changes:
- Share compiled URDF forward kinematics and geometric Jacobian between host
  and preview. Supply the exact derivative of the existing weighted pose
  residual to the same bounded SciPy IK solver. Bounds, acceptance, restarts
  and motion limits are unchanged. Native Pinokin is left alone.
- Warm Cartesian planning kernels on a synthetic offline path at startup.
- Cancel/suppress background previews during held joint or Cartesian jogging,
  including zero-speed samples between refreshes.
- Skip disabled workspace-envelope regeneration bookkeeping.

Validation: 224 focused offline checks passed, including native C++ stream
validation and original-versus-accelerated FK/IK comparisons. The strengthened
zero-residual derivative test was then rerun: all five stutter regressions
passed. No firmware change or flash is required. No robot motion was issued.
Physical held-jog smoothness remains for the owner to confirm.

Recovery: pre-change main implementation files, original planner/envelope,
UI storage, runtime programs and old logs are stored outside the repository at
C:/Users/mattj/.cache/parol6-recovery/before-stutter-fix-20261129.
Do not use a whole-tree reset: unrelated owner and RC25 changes remain present.


Host deployment: owner confirmed arm supported/motor power off. Read-only status showed zero speeds and empty queue. Restarted current controller and UI; HTTP 200. COM4 absent, so connection/physical retest pending. Initial UI startup attempted Reset (failed because COM4 absent); relaunched UI with the correct PAROL6_UI_ATTACH_ONLY=1. No Home or motion commands issued.


2026-11-29 UI device-discovery fix (owner approved): Settings previously probed ten camera slots synchronously every ten seconds, including while hidden. Isolated measurement on this PC: 1447–1626 ms UI heartbeat gaps; background scan 23–24 ms. Settings now scans in an asyncio worker only while selected, caches results for ten seconds, shares pending work, discards hidden/closed-panel results, preserves selected serial/custom camera values, and skips unchanged dropdown updates. Initial dropdown construction no longer probes devices. Six new regressions cover responsiveness, overlap, caching, selection, cancellation, hiding, cleanup and discovery failure; total 230 focused checks passed. No firmware or motion changes. Backup: C:/Users/mattj/.cache/parol6-recovery/before-ui-discovery-fix-20261129. Read-only status showed zero speeds and empty queue before restarting only the UI in attach-only mode; controller process untouched. Physical smoothness confirmation remains pending.
