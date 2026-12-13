import subprocess
import sys
import unittest


class NamespaceTest(unittest.TestCase):
    def test_only_parent_returns(self):
        program = """
from minikube_py.isolation import launch
from pathlib import Path
from unittest.mock import patch

before = len(list(Path("/proc/self/fd").iterdir()))
with patch.object(launch, "enter"):
    code = launch.main(["/usr/bin/true"])
after = len(list(Path("/proc/self/fd").iterdir()))
print(code, after - before)
"""
        result = subprocess.run([sys.executable, "-c", program], check=True,
                                capture_output=True, timeout=5)
        self.assertEqual(result.stdout, b"0 0\n")

    def test_denied_setup(self):
        program = """
from unittest.mock import patch
from minikube_py.isolation import launch

with patch.object(launch, "enter", side_effect=PermissionError), patch("os.fork") as fork:
    try:
        launch.main(["/usr/bin/true"])
    except PermissionError:
        fork.assert_not_called()
    else:
        raise AssertionError("missing permissions were ignored")
"""
        subprocess.run([sys.executable, "-c", program], check=True, timeout=5)
