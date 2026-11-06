"""Start an isolated fake controller/UI and verify HTTP startup, then reap both."""
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen


def free_port(kind):
    with socket.socket(socket.AF_INET, kind) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def main():
    controller_port = free_port(socket.SOCK_DGRAM)
    web_port = free_port(socket.SOCK_STREAM)
    multicast_port = free_port(socket.SOCK_DGRAM)
    with tempfile.TemporaryDirectory(prefix="parol6-smoke-") as directory:
        env = dict(os.environ, PAROL6_FAKE_SERIAL="1", PAROL6_TRANSPORT="mock",
                   PAROL6_COM_PORT="", PAROL6_COLLISION_CHECK="0",
                   PAROL6_NOAUTOHOME="1", PAROL6_UI_ATTACH_ONLY="1",
                   PAROL6_RUNTIME_CACHE=directory, PAROL6_COMMANDER_MODE="SIMULATOR",
                   WALDO_SKIP_PROCESS_POOL_WARMUP="1", WALDO_SKIP_ENVELOPE="1",
                   WALDO_EXCLUSIVE_START="0", WALDO_CONTROLLER_PORT=str(controller_port),
                   PAROL6_MCAST_PORT=str(multicast_port), PAROL6_STATUS_TRANSPORT="UNICAST")
        processes = []
        logs = []
        try:
            for name, arguments in [
                ("controller", ["parol6.server.cli", "--host=127.0.0.1", f"--port={controller_port}"]),
                ("commander", ["waldo_commander.main", "--host=127.0.0.1", f"--port={web_port}",
                               "--controller-host=127.0.0.1", f"--controller-port={controller_port}", "--robot=parol6"]),
            ]:
                log = open(Path(directory)/f"{name}.log", "w", encoding="utf-8")
                logs.append(log)
                kwargs = {"creationflags": 0x08000000} if sys.platform == "win32" else {"start_new_session": True}
                processes.append(subprocess.Popen([sys.executable, "-u", "-m", *arguments],
                                                   cwd=directory, env=env, stdout=log, stderr=log, **kwargs))
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                if any(p.poll() is not None for p in processes):
                    raise RuntimeError("Isolated service exited during startup")
                try:
                    with urlopen(f"http://127.0.0.1:{web_port}", timeout=2) as response:
                        if response.status == 200:
                            print("Isolated Commander HTTP 200; fake controller only; no motion commands issued.")
                            return
                except OSError:
                    time.sleep(.25)
            raise TimeoutError("Isolated Commander did not return HTTP 200")
        except Exception:
            for log in logs:
                log.flush()
                print(Path(log.name).read_text(encoding="utf-8", errors="replace")[-12000:])
            raise
        finally:
            for process in reversed(processes):
                if process.poll() is None:
                    if sys.platform == "win32":
                        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                       creationflags=0x08000000, timeout=10, check=False)
                    else:
                        os.killpg(process.pid, signal.SIGTERM)
                    process.wait(timeout=10)
            for log in logs:
                log.close()


if __name__ == "__main__":
    main()
