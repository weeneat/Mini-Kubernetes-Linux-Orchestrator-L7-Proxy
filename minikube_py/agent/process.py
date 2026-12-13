import os
import signal
import time


def spawn(command, group=None, merge_stderr=False):
    """Return the child PID and a pipe carrying its standard output."""
    reader, writer = os.pipe()
    try:
        pid = os.fork()
    except OSError:
        os.close(reader)
        os.close(writer)
        raise
    if pid == 0:
        try:
            os.close(reader)
            os.dup2(writer, 1)
            if merge_stderr:
                os.dup2(writer, 2)
            if group is not None:
                (group / "cgroup.procs").write_text(str(os.getpid()))
            os.execvp(command[0], command)
        finally:
            os._exit(127)
    os.close(writer)
    return pid, os.fdopen(reader, "rb")


def reap(pid):
    _, status = os.waitpid(pid, 0)
    return os.waitstatus_to_exitcode(status)


def stop(pid, grace=1.0):
    """Stop one owned, unreaped child and return its exit code."""
    deadline = time.monotonic() + grace
    os.kill(pid, signal.SIGTERM)
    while True:
        exited, status = os.waitpid(pid, os.WNOHANG)
        if exited:
            return os.waitstatus_to_exitcode(status)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            os.kill(pid, signal.SIGKILL)
            return reap(pid)
        time.sleep(min(0.01, remaining))
