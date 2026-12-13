import unittest
from unittest.mock import patch
from minikube_py.agent.health import Health


class HealthTest(unittest.TestCase):
    @patch("minikube_py.agent.health.time.monotonic", return_value=100)
    def test_delays(self, clock):
        health = Health()
        for delay in (1, 2, 4, 8, 16, 30, 30):
            health.crashed()
            self.assertEqual(health.retry_at, 100 + delay)
