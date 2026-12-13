import unittest

from minikube_py.controlplane.spec import validate

DEMO = dict(name="demo", version="v1", replicas=3, cpu_pct=25, mem_mb=64,
            command=["python3", "-m", "minikube_py.demo_svc.worker"], readiness="/")


class SpecTest(unittest.TestCase):
    def test_scale_to_zero(self):
        self.assertEqual(validate(dict(DEMO, replicas=0))["replicas"], 0)

    def test_rejected_fields(self):
        for key, value in [("replicas", True), ("cpu_pct", -1), ("mem_mb", 0),
                           ("command", "ls"), ("command", ["bad\0arg"]),
                           ("readiness", "/\r\n"), ("typo", 1)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate({**DEMO, key: value})
