import unittest
from minikube_py.controlplane.scheduler import place


class PlacementTest(unittest.TestCase):
    def test_best_fit_and_spread(self):
        specs = {
            "api": dict(replicas=3, cpu_pct=25, mem_mb=64),
            "db": dict(replicas=1, cpu_pct=75, mem_mb=128),
        }
        capacity = [(100, 256), (100, 192)]
        self.assertEqual(place(specs, capacity), {
            ("db", 0): 1, ("api", 0): 1, ("api", 1): 0, ("api", 2): None,
        })
        self.assertEqual(capacity, [(100, 256), (100, 192)])

    def test_cpu_exhaustion(self):
        services = {"a": dict(replicas=1, cpu_pct=51, mem_mb=1)}
        self.assertIsNone(place(services, [(50, 100)])[("a", 0)])
