import os
import signal
import sys

from minikube_py.isolation.namespaces import LIBC, enter

def supervise(child):
    signal.signal(signal.SIGTERM, lambda *_: os.kill(child, signal.SIGTERM))
    while True:
        pid, status = os.waitpid(-1, 0)
        if pid == child:
            code = os.waitstatus_to_exitcode(status)
            return code if code >= 0 else 128 - code

def main(command):
    enter()
    reader, writer = os.pipe()
    init = os.fork()
    if init:
        os.close(reader)
        code = supervise(init)
        os.close(writer)
        return code
    os.close(writer)
    if LIBC.prctl(1, signal.SIGKILL, 0, 0, 0) != 0:
        os._exit(125)
    os.set_blocking(reader, False)
    try:
        if not os.read(reader, 1):
            os._exit(125)
    except BlockingIOError:
        pass  # The outer supervisor still holds its write end.
    os.close(reader)
    child = os.fork()
    if child == 0:
        os.execvp(command[0], command)
    os._exit(supervise(child))

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
