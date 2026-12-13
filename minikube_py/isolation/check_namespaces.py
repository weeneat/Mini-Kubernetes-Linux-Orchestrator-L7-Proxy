import json
import os
import select
import signal
import subprocess
import sys
import time
import unittest
from contextlib import closing
from http.client import HTTPConnection
from minikube_py.isolation.namespaces import identities

WORKER = """
import json, os, runpy
from minikube_py.isolation.namespaces import identities
print(json.dumps([identities(), os.getpid(), os.getppid(), os.getuid(), os.getgid()]), flush=True)
runpy.run_module("minikube_py.demo_svc.worker", run_name="__main__")
"""

class WorkerIsolation(unittest.TestCase):
    def test_worker(self):
        cmd = [sys.executable, "-m", "minikube_py.isolation.launch", sys.executable, "-c", WORKER]
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, start_new_session=True) as child:
            try:
                data = b""
                deadline = time.monotonic() + 15
                while data.count(b"\n") < 2:
                    remaining = max(0, deadline - time.monotonic())
                    self.assertTrue(select.select([child.stdout], [], [], remaining)[0])
                    chunk = os.read(child.stdout.fileno(), 4096)
                    self.assertTrue(chunk, "worker exited before announcing its port")
                    data += chunk
                metadata, port = data.splitlines()
                links, *ids = json.loads(metadata)
                self.assertEqual(ids, [2, 1, 0, 0])
                self.assertEqual(set(links), {"user", "ipc", "uts", "pid"})
                for name, outside in identities().items():
                    self.assertNotEqual(links[name], outside)
                with closing(HTTPConnection("127.0.0.1", int(port), timeout=5)) as client:
                    client.request("GET", "/")
                    with client.getresponse() as reply:
                        self.assertEqual((reply.status, reply.read()), (200, b"2\n"))
                child.terminate()
                child.communicate(timeout=5)
                self.assertEqual(child.returncode, 128 + signal.SIGTERM)
            finally:
                if child.poll() is None:
                    os.killpg(child.pid, signal.SIGKILL)
