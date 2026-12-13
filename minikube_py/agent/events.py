import os
import select
import signal
from contextlib import contextmanager


@contextmanager
def child_events():
    """Wake the main loop on SIGCHLD without reaping in a handler."""
    reader, writer = os.pipe2(os.O_NONBLOCK | os.O_CLOEXEC)
    previous = signal.signal(signal.SIGCHLD, lambda *_: None)
    old_fd = signal.set_wakeup_fd(writer, warn_on_full_buffer=False)

    def wait(seconds):
        if select.select([reader], [], [], seconds)[0]:
            os.read(reader, 65536)
            return True
        return False

    try:
        yield wait
    finally:
        signal.set_wakeup_fd(old_fd)
        signal.signal(signal.SIGCHLD, previous)
        os.close(writer)
        os.close(reader)
