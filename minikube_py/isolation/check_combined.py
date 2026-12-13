import re
import sys
import time
import unittest
from pathlib import Path
from urllib.request import urlopen
from minikube_py.agent.replica import Replica
from minikube_py.isolation.cgroup import create, delegated_root
from minikube_py.isolation.namespaces import identities

class CombinedIsolation(unittest.TestCase):
    def test_worker(self):
        group = create(delegated_root(), 100, 64, 16)
        command = [sys.executable, "-m", "minikube_py.demo_svc.worker"]
        worker = Replica({"command": command}, 0, group, namespaces=True)
        try:
            deadline = time.monotonic() + 20
            while worker.port is None:
                self.assertLess(time.monotonic(), deadline, worker.log)
                worker.drain()
                time.sleep(0.02)
            tasks = [Path("/proc") / p for p in (group / "cgroup.procs").read_text().split()]
            self.assertEqual(len(tasks), 3)
            app, = [p for p in tasks if re.search(r"^NSpid:.*\s2$", (p / "status").read_text(), re.M)]
            for name, outside in identities().items():
                self.assertNotEqual(str((app / "ns" / name).readlink()), outside)
            with urlopen(f"http://127.0.0.1:{worker.port}/", timeout=5) as reply:
                self.assertEqual((reply.status, reply.read()), (200, b"2\n"))
        finally:
            code = worker.terminate()
        self.assertEqual(code, 143)
        self.assertFalse(group.exists())
