import asyncio
import time


async def probe(replica):
    if replica.port is None:
        return False, False
    reader, writer = await asyncio.open_connection("127.0.0.1", replica.port, limit=16384)
    try:
        path = replica.spec["readiness"]
        writer.write(f"GET {path} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n".encode())
        await writer.drain()
        header = await reader.readuntil(b"\r\n\r\n")
        protocol, code, *_ = header.partition(b"\r\n")[0].split()
        if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit():
            return False, False
        return 200 <= int(code) < 600, 200 <= int(code) < 400
    finally:
        writer.close()


async def unhealthy(workers, records):
    results = await asyncio.gather(*(records[k].check(w) for k, w in workers.items()))
    return [k for k, failed in zip(workers, results) if failed]


class Health:
    def __init__(self):
        self.failures = 0
        self.attempts = 0
        self.retry_at = 0

    async def check(self, replica):
        try:
            live, replica.ready = await asyncio.wait_for(probe(replica), 0.25)
        except (OSError, EOFError, ValueError, asyncio.TimeoutError, asyncio.LimitOverrunError):
            live = replica.ready = False
        self.failures = 0 if live else self.failures + 1
        if live and time.monotonic() - replica.started >= 60:
            self.attempts = 0
        return self.failures >= 3 and time.monotonic() - replica.started >= 2

    def crashed(self):
        self.failures = 0
        self.retry_at = time.monotonic() + min(30, 2 ** self.attempts)
        self.attempts = min(self.attempts + 1, 5)
