import os
import sys
import tempfile
import time
from pathlib import Path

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
        self.log_path = None
        self.announcing = True
        command = spec["command"]
        if namespaces:
            command = [sys.executable, "-m", "minikube_py.isolation.launch", *command]
        self.pid, self.output = spawn(command, group, merge_stderr=True)
        os.set_blocking(self.output.fileno(), False)

    def drain(self):
        data = self.output.read1(65536)
        if data:
            self.log.extend(data)
            if self.announcing and (b"\n" in self.log or len(self.log) > 5):
                self.announcing = False
                line = self.log.partition(b"\n")[0]
                if len(line) <= 5 and line.isdigit() and 0 < int(line) <= 65535:
                    self.port = int(line)
            del self.log[:-65536]
            if self.log_path:
                self.save_log()

    def save_log(self):
        try:
            with tempfile.TemporaryDirectory(dir=self.log_path.parent) as directory:
                snapshot = Path(directory) / "snapshot"
                snapshot.write_bytes(self.log)
                snapshot.replace(self.log_path)
        except OSError as error:
            print(f"log persistence disabled for {self.pid}: {error}", file=sys.stderr)
            self.log_path = None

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
