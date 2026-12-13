from bisect import bisect_left
from collections import Counter
from hashlib import blake2b
from minikube_py.proxy.limits import Buckets


def digest(data):
    return blake2b(data, digest_size=8).digest()


class Routes:
    def __init__(self, policy="round", rate=0):
        self.buckets = Buckets(rate)
        self.policy = policy
        self.ports = []
        self.active = Counter()
        self.turn = 0

    def update(self, ports):
        if self.ports == ports:
            return
        self.ports = list(ports)
        if self.policy == "sticky":
            self.ring = sorted((digest(f"{port}/{i}".encode()), port)
                               for port in ports for i in range(100))

    def choose(self, headers):
        if not self.ports:
            return None
        start = self.turn % len(self.ports)
        self.turn += 1
        port = self.ports[start]
        if self.policy == "least":
            order = self.ports[start:] + self.ports[:start]
            port = min(order, key=self.active.__getitem__)
        if self.policy == "sticky" and b"x-session" in headers:
            index = bisect_left(self.ring, (digest(headers[b"x-session"]),))
            port = self.ring[index % len(self.ring)][1]
        self.active[port] += 1
        return port

    def finish(self, port):
        self.active[port] -= 1
        if not self.active[port]:
            del self.active[port]
