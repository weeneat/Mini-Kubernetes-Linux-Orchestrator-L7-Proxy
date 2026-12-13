import io
import tempfile
import unittest
from pathlib import Path
from minikube_py.agent.replica import Replica
class LogTest(unittest.TestCase):
    def test_rotation(self):
        worker = Replica.__new__(Replica)
        worker.announcing, worker.port, worker.log = True, None, bytearray()
        worker.output = io.BytesIO(b"x" * 65536 + b"1234\n" + b"z" * 65531 + b"\n")
        with tempfile.TemporaryDirectory() as directory:
            worker.log_path = Path(directory) / "one.log"
            for _ in range(3):
                worker.drain()
            self.assertIsNone(worker.port)
            self.assertEqual(worker.log_path.read_bytes(), b"234\n" + b"z" * 65531 + b"\n")
