import unittest
from unittest.mock import Mock
from minikube_py.agent.node import Agent

class DrainTest(unittest.TestCase):
    def test_active(self):
        agent = Agent()
        worker = Mock(pid=7, port=8081)
        worker.poll.return_value = None
        agent.retire("api", worker)
        seen = agent.retiring[7][2]
        for stamp, ports in ((seen - 1, []), (seen, [8081])):
            agent.drain({"api": (stamp, ports)})
            worker.terminate.assert_not_called()
        agent.drain({"api": (seen, [])})
        worker.terminate.assert_called_once()

    def test_surge(self):
        agent = Agent()
        key = ("api", 0)
        old = Mock()
        old.spec = dict(replicas=1, version="v1")
        agent.workers[key] = old
        agent.launch = Mock()
        agent.roll({"api": dict(old.spec, replicas=2)}, {key: 0})
        agent.launch.assert_not_called()
        agent.roll({"api": dict(old.spec, version="v2")}, {key: 0})
        agent.launch.assert_called_once()
        self.assertIs(agent.workers[key], old)
