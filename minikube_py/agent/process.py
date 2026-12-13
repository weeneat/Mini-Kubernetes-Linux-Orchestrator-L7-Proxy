import os


def spawn(command):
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
            os.execvp(command[0], command)
        finally:
            os._exit(127)
    os.close(writer)
    return pid, os.fdopen(reader, "rb")


def reap(pid):
    _, status = os.waitpid(pid, 0)
    return os.waitstatus_to_exitcode(status)
