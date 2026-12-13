import os
import select
import signal
import sys
import time
import unittest

from minikube_py.agent.process import spawn, stop


class ProcessTest(unittest.TestCase):
    def test_worker(self):
        pid, output = spawn([sys.executable, "-m", "minikube_py.demo_svc.worker"])
        with output:
            try:
                self.assertTrue(select.select([output], [], [], 5)[0])
                self.assertIn(int(output.readline()), range(1, 65536))
            finally:
                code = stop(pid)
        self.assertEqual(code, -signal.SIGTERM)
        with self.assertRaises(ChildProcessError):
            os.waitpid(pid, os.WNOHANG)

    def test_escalation(self):
        program = """
import signal
signal.signal(signal.SIGTERM, signal.SIG_IGN)
print("ready", flush=True)
signal.pause()
"""
        pid, output = spawn([sys.executable, "-c", program])
        with output:
            try:
                self.assertTrue(select.select([output], [], [], 5)[0])
                self.assertEqual(output.readline(), b"ready\n")
            finally:
                start = time.monotonic_ns()
                code = stop(pid, grace=0.03)
                elapsed = time.monotonic_ns() - start
        self.assertEqual(code, -signal.SIGKILL)
        self.assertGreaterEqual(elapsed, 30_000_000)
        with self.assertRaises(ChildProcessError):
            os.waitpid(pid, os.WNOHANG)
