import os
import select
import signal
import sys
import unittest

from minikube_py.agent.process import reap, spawn


class ProcessTest(unittest.TestCase):
    def test_worker(self):
        pid, output = spawn([sys.executable, "-m", "minikube_py.demo_svc.worker"])
        with output:
            try:
                self.assertTrue(select.select([output], [], [], 5)[0])
                self.assertIn(int(output.readline()), range(1, 65536))
            finally:
                os.kill(pid, signal.SIGTERM)
                code = reap(pid)
        self.assertEqual(code, -signal.SIGTERM)
        with self.assertRaises(ChildProcessError):
            os.waitpid(pid, os.WNOHANG)
