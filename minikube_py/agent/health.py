import time
from http.client import HTTPConnection, HTTPException


def probe(replica):
    if replica.port is None:
        return False, False
    client = HTTPConnection("127.0.0.1", replica.port, timeout=0.25)
    try:
        client.request("GET", replica.spec["readiness"])
        with client.getresponse() as reply:
            return True, 200 <= reply.status < 400
    except (OSError, HTTPException):
        return False, False
    finally:
        client.close()


class Health:
    def __init__(self):
        self.failures = 0
        self.attempts = 0
        self.retry_at = 0

    def check(self, replica):
        live, replica.ready = probe(replica)
        self.failures = 0 if live else self.failures + 1
        if live and time.monotonic() - replica.started >= 60:
            self.attempts = 0
        return self.failures >= 3 and time.monotonic() - replica.started >= 2

    def crashed(self):
        self.failures = 0
        self.retry_at = time.monotonic() + min(30, 2 ** self.attempts)
        self.attempts = min(self.attempts + 1, 5)
