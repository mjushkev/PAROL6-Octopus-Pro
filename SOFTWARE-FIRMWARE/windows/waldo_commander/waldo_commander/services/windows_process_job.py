"""Own script descendants even if their Windows launcher exits first."""
import sys
import asyncio


class ProcessJob:
    def __init__(self):
        import win32job
        self._api = win32job
        self._handle = win32job.CreateJobObject(None, "")
        limits = win32job.QueryInformationJobObject(self._handle, win32job.JobObjectExtendedLimitInformation)
        limits["BasicLimitInformation"]["LimitFlags"] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(self._handle, win32job.JobObjectExtendedLimitInformation, limits)

    def assign(self, pid):
        import win32api
        handle = win32api.OpenProcess(0x0100 | 0x0001, False, pid)
        try:
            self._api.AssignProcessToJobObject(self._handle, handle)
        finally:
            handle.Close()

    def terminate(self):
        if self._handle is not None:
            self._api.TerminateJobObject(self._handle, 1)

    async def stop(self, timeout=2.0):
        self.terminate()
        deadline = asyncio.get_running_loop().time() + timeout
        while self._handle is not None:
            info = self._api.QueryInformationJobObject(self._handle, self._api.JobObjectBasicAccountingInformation)
            if info["ActiveProcesses"] == 0:
                return
            if asyncio.get_running_loop().time() >= deadline:
                raise TimeoutError("Script descendants did not exit")
            await asyncio.sleep(.01)

    def close(self):
        if self._handle is not None:
            self._handle.Close()
            self._handle = None


def create_process_job():
    return ProcessJob() if sys.platform == "win32" else None
