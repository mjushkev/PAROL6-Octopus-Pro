"""Disposable preview processes: cancellation must stop the Python work too."""

import asyncio
import os
from pathlib import Path
import pickle
import sys
import tempfile


async def run_preview(args, timeout=180.0):
    # A fresh interpreter prevents preview monkeypatches from touching the UI.
    # Unlike cancelling a thread/pool future, terminating this process actually
    # stops stale IK and user loops before another preview may start.
    with tempfile.TemporaryDirectory(prefix="waldo-preview-") as folder:
        request = Path(folder) / "request.pkl"
        response = Path(folder) / "response.pkl"
        request.write_bytes(pickle.dumps(args))
        env = dict(os.environ, PAROL6_FAKE_SERIAL="1", PAROL6_TRANSPORT="mock")
        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-m", __name__, str(request), str(response),
            env=env, stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            await asyncio.wait_for(proc.wait(), timeout)
            if proc.returncode != 0 or not response.exists():
                raise RuntimeError(f"Preview worker exited with code {proc.returncode}")
            return pickle.loads(response.read_bytes())
        finally:
            if proc.returncode is None:
                if sys.platform == "win32" and getattr(proc, "pid", None):
                    # The venv launcher has a child interpreter on Windows.
                    # Killing only the launcher leaves the calculation alive.
                    killer = await asyncio.create_subprocess_exec(
                        "taskkill", "/PID", str(proc.pid), "/T", "/F",
                        stdout=asyncio.subprocess.DEVNULL,
                        stderr=asyncio.subprocess.DEVNULL,
                    )
                    await killer.wait()
                if proc.returncode is None:
                    proc.kill()
                await proc.wait()


if __name__ == "__main__":
    from waldo_commander.services.path_visualizer import _run_simulation_packed
    packed = pickle.loads(Path(sys.argv[1]).read_bytes())
    if packed[3] == "parol6":
        from waldo_commander.services.preview_kinematics import enable
        enable()
    result = _run_simulation_packed(packed)
    Path(sys.argv[2]).write_bytes(pickle.dumps(result))
