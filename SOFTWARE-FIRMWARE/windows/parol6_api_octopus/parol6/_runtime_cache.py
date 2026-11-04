"""Keep compiled robot constants isolated across profile/code revisions.

Numba treats globals as constants and does not invalidate a caller's disk cache
when an imported module changes. A stale conversion kernel is a motion error,
not merely a performance issue. Configure this before importing robot modules.
"""

import hashlib
import os
from pathlib import Path


def configure_numba_cache() -> str:
    import numba

    package = Path(__file__).resolve().parent
    digest = hashlib.sha256(b"parol6-runtime-cache-v1")
    for source in sorted(package.rglob("*.py")):
        digest.update(source.relative_to(package).as_posix().encode())
        digest.update(source.read_bytes())
    configured_profile = os.environ.get("PAROL6_HARDWARE_PROFILE", "").strip()
    profile = (Path(configured_profile).expanduser() if configured_profile else
               package / "profiles" / "robot.mattj.calibrated.json")
    digest.update(profile.read_bytes())
    # These change constants captured by compiled motion kernels.
    for key in sorted(os.environ):
        if key.startswith("PAROL6_"):
            digest.update(key.encode())
            digest.update(os.environ[key].encode())
    root = Path(os.environ.get(
        "NUMBA_CACHE_DIR", str(Path.home() / ".cache" / "parol6-waldo" / "numba")
    ))
    target = root / digest.hexdigest()[:24]
    target.mkdir(parents=True, exist_ok=True)
    numba.config.CACHE_DIR = str(target)
    return str(target)
