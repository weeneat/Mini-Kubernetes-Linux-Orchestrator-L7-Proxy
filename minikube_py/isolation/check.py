import select
import signal
import sys
import time
from contextlib import ExitStack
from http.client import HTTPConnection

from minikube_py.agent.process import spawn, reap, stop
from minikube_py.isolation.cgroup import create, delegated_root


def check():
    root = delegated_root()
    with ExitStack() as stack:
        healthy = create(root, 50, 64, 16)
        stack.callback(healthy.rmdir)
        pid, output = spawn([sys.executable, "-m", "minikube_py.demo_svc.worker"], healthy)
        stack.callback(stop, pid)
        with output:
            if not select.select([output], [], [], 5)[0]:
                raise TimeoutError(pid)
            port = int(output.readline())
        for trial in range(10):
            group = create(root, 50, 64, 16)
            try:
                start = time.perf_counter_ns()
                allocation = "bytearray(500 * 1024**2)"
                victim, pipe = spawn([sys.executable, "-c", allocation], group)
                pipe.close()
                code = reap(victim)
                elapsed = time.perf_counter_ns() - start
                events = (group / "memory.events").read_text().splitlines()
                if code != -signal.SIGKILL or "oom_kill 1" not in events:
                    raise RuntimeError(code, events)
                client = HTTPConnection("127.0.0.1", port, timeout=2)
                client.request("GET", "/")
                with client.getresponse() as response:
                    if response.status != 200 or int(response.read()) != pid:
                        raise RuntimeError("sibling failed")
                client.close()
                print(victim, elapsed, pid)
            finally:
                group.rmdir()


if __name__ == "__main__":
    check()
