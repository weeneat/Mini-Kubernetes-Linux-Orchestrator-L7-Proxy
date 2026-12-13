import select
import subprocess
import sys
import time
import unittest
from http.client import HTTPConnection
from pathlib import Path

class WorkerTest(unittest.TestCase):
    def test_pid(self):
        command = [sys.executable, "-m", "minikube_py.demo_svc.worker"]
        with subprocess.Popen(command, stdout=subprocess.PIPE) as child:
            try:
                self.assertTrue(select.select([child.stdout], [], [], 5)[0])
                port = int(child.stdout.readline())
                stats = Path(f"/proc/{child.pid}/schedstat")
                for count in [100] + [500] * 9:
                    cpu = int(stats.read_text().split()[0])
                    start = time.perf_counter_ns()
                    for _ in range(count):
                        client = HTTPConnection("127.0.0.1", port, timeout=2)
                        client.request("GET", "/")
                        with client.getresponse() as reply:
                            self.assertEqual(reply.status, 200)
                            self.assertEqual(reply.read(), f"{child.pid}\n".encode())
                        client.close()
                    wall = time.perf_counter_ns() - start
                    print(count, wall, int(stats.read_text().split()[0]) - cpu)
            finally:
                child.terminate()
