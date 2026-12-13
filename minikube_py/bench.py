import asyncio
import select
import selectors
import sys
import time
from contextlib import ExitStack
from minikube_py.proxy.routing import Routes

from minikube_py.agent.process import spawn, stop
from minikube_py.proxy.server import listen


async def exercise(workers):
    routes = Routes()
    routes.update(list(workers.values()))
    async with await listen(routes, timeout=10) as server:
        address = server.sockets[0].getsockname()
        _, slow = await asyncio.open_connection(*address)
        try:
            slow.write(b"GET / HTTP/1.1\r\n")
            for count in [20] + [100] * 9:
                start = time.perf_counter_ns()
                for expected in list(workers) * (count // 2):
                    reader, writer = await asyncio.open_connection(*address)
                    writer.write(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
                    reply = await asyncio.wait_for(reader.read(), 2)
                    writer.close()
                    status, _, body = reply.partition(b"\r\n\r\n")
                    if not status.startswith(b"HTTP/1.0 200 ") or int(body) != expected:
                        raise RuntimeError(reply)
                print(count, time.perf_counter_ns() - start)
        finally:
            slow.close()


def main():
    workers = {}
    with ExitStack() as stack:
        for _ in range(2):
            pid, output = spawn([sys.executable, "-m", "minikube_py.demo_svc.worker"])
            stack.callback(stop, pid)
            with output:
                if not select.select([output], [], [], 5)[0]:
                    raise TimeoutError(pid)
                workers[pid] = int(output.readline())
        print(selectors.DefaultSelector.__name__, workers)
        asyncio.run(exercise(workers))


if __name__ == "__main__":
    main()
