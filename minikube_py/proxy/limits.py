from collections import OrderedDict
from time import monotonic


class Buckets:
    def __init__(self, rate):
        self.rate = rate
        self.clients = OrderedDict()

    def allow(self, client):
        if not self.rate:
            return True
        now = monotonic()
        tokens, last = self.clients.pop(client, (self.rate, now))
        tokens = min(self.rate, tokens + (now - last) * self.rate)
        accepted = tokens >= 1
        if accepted:
            tokens -= 1
        self.clients[client] = tokens, now
        if len(self.clients) > 1024:
            self.clients.popitem(last=False)
        return accepted
