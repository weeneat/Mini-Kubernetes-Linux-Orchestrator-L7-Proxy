from time import monotonic
from collections import deque, defaultdict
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
        self.recent = defaultdict(lambda: deque(maxlen=5))
        self.retry = {}
        self.idle = {}

    def discard(self, port):
        if port in self.idle:
            _, writer, timer = self.idle.pop(port)
            timer.cancel()
            writer.close()

    def update(self, ports):
        if self.ports == ports:
            return
        self.ports = list(ports)
        for port in self.idle.keys() - set(ports):
            self.discard(port)
        for port in self.recent.keys() - set(ports):
            del self.recent[port]
            self.retry.pop(port, None)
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
        now = monotonic()
        for candidate in [port, *self.ports]:
            if candidate not in self.retry:
                port = candidate
                break
            if now >= self.retry[candidate] and not self.active[candidate]:
                port = candidate
                break
        else:
            return None
        self.active[port] += 1
        return port

    def finish(self, port, failed=False):
        self.active[port] -= 1
        if not self.active[port]:
            del self.active[port]
        if port not in self.ports:
            return
        history = self.recent[port]
        if port in self.retry:
            if self.active[port] or monotonic() < self.retry[port]:
                return
            if failed:
                self.retry[port] = monotonic() + 2
            else:
                del self.retry[port]
                history.clear()
            return
        history.append(failed)
        if len(history) == 5 and sum(history) >= 3:
            self.retry[port] = monotonic() + 2
