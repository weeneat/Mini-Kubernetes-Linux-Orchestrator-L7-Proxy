import ctypes
import os
from pathlib import Path

NEWUSER = 0x10000000
NEWPID = 0x20000000
NEWIPC = 0x08000000
NEWUTS = 0x04000000
LIBC = ctypes.CDLL(None, use_errno=True)


def unshare(flags):
    if LIBC.unshare(flags) == -1:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), "unshare")


def enter():
    """Run once in a disposable child, before forking namespace PID 1."""
    uid, gid = os.getuid(), os.getgid()
    unshare(NEWUSER)
    Path("/proc/self/setgroups").write_text("deny")
    Path("/proc/self/uid_map").write_text(f"0 {uid} 1\n")
    Path("/proc/self/gid_map").write_text(f"0 {gid} 1\n")
    unshare(NEWIPC | NEWUTS | NEWPID)


def identities():
    return {name: os.readlink(f"/proc/self/ns/{name}")
            for name in ("user", "ipc", "uts", "pid")}


def probe():
    before = identities()
    enter()
    pid = os.fork()
    if pid == 0:
        after = identities()
        print(before, after, os.getpid(), flush=True)
        changed = all(before[key] != after[key] for key in before)
        os._exit(0 if changed and os.getpid() == 1 else 1)
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])


if __name__ == "__main__":
    try:
        raise SystemExit(probe())
    except PermissionError as error:
        raise SystemExit(f"Rootless namespaces denied by host policy: {error}")
