import sys
import os
import time

from minikube_py.agent.process import spawn, stop


class Replica:
    def __init__(self, spec, bucket, group=None, namespaces=False):
        self.spec = spec
        self.bucket = bucket
        self.group = group
        self.started = time.monotonic()
        self.ready = False
        self.port = None
        self.log = bytearray()
        command = spec["command"]
        if namespaces:
            command = [sys.executable, "-m", "minikube_py.isolation.launch", *command]
        self.pid, self.output = spawn(command, group, merge_stderr=True)
        os.set_blocking(self.output.fileno(), False)

    def drain(self):
        data = self.output.read1(65536)
        if data:
            self.log.extend(data)
            if self.port is None and b"\n" in self.log:
                line = self.log.partition(b"\n")[0]
                if len(line) <= 5 and line.isdigit() and 0 < int(line) <= 65535:
                    self.port = int(line)
            del self.log[:-65536]

    def poll(self):
        self.drain()
        pid, status = os.waitpid(self.pid, os.WNOHANG)
        if pid:
            self.drain()
            self.release()
            return os.waitstatus_to_exitcode(status)

    def terminate(self):
        code = stop(self.pid)
        self.release()
        return code

    def release(self):
        self.output.close()
        if self.group:
            self.group.rmdir()
