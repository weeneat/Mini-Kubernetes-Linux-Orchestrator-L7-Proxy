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

    def test_concurrent_deadlines(self):
        import asyncio
        import time
        from types import SimpleNamespace
        from minikube_py.agent.health import unhealthy

        async def stalled(replica):
            if replica.port == 1:
                return True, True
            await asyncio.sleep(10)

        workers = {i: SimpleNamespace(port=i, started=0) for i in range(10)}
        records = {i: Health() for i in workers}
        with patch("minikube_py.agent.health.probe", stalled):
            start = time.monotonic()
            asyncio.run(unhealthy(workers, records))
            self.assertLess(time.monotonic() - start, 1.5)
        self.assertEqual([i for i, w in workers.items() if w.ready], [1])
