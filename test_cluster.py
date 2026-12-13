import socket
import json
import threading
from minikube_py.cli import connect, status, update
from contextlib import contextmanager, closing
from argparse import Namespace
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import ExitStack
from http.client import HTTPConnection

class ClusterTest(unittest.TestCase):
    @contextmanager
    def cluster(self, controlled=False):
        with ExitStack() as stack:
            py = [sys.executable, "-m"]
            db = ["--db", stack.enter_context(tempfile.TemporaryDirectory()) + "/state.db"]
            cli = py + ["minikube_py.cli"] + db
            subprocess.check_output(cli + ["apply", "demo.json"])
            flags = ["--controlled"] if controlled else []
            agent = stack.enter_context(subprocess.Popen(py + ["minikube_py.agent.run"] + db + flags))
            stack.callback(agent.terminate)
            args = py + ["minikube_py.proxy.run", "demo", "--port", "0"] + db
            proxy = stack.enter_context(subprocess.Popen(args, stdout=subprocess.PIPE))
            stack.callback(proxy.terminate)
            port = int(proxy.stdout.readline())
            yield cli, port

    def test_scale(self):
        with self.cluster() as (cli, port):
            for count in (3, 1, 0):
                subprocess.check_output(cli + ["scale", "demo", str(count)])
                for _ in range(30):
                    time.sleep(0.1)
                    rows = json.loads(subprocess.check_output(cli + ["status"]))["inventory"]
                    if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
                        break
                else:
                    self.fail("inventory failed to converge")
                time.sleep(0.25)
                seen = set()
                for _ in range(6):
                    client = HTTPConnection("127.0.0.1", port, timeout=2)
                    client.request("GET", "/")
                    with client.getresponse() as reply:
                        self.assertEqual(reply.status, 200 if count else 503)
                        if count:
                            seen.add(int(reply.read()))
                    client.close()
                self.assertEqual(seen, {row["pid"] for row in rows})

    def test_rollout(self):
        done = threading.Event()
        samples, errors = [], []
        def load():
            while not done.is_set():
                before = time.perf_counter_ns()
                try:
                    with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
                        client.request("GET", "/")
                        with client.getresponse() as reply:
                            self.assertEqual(reply.status, 200)
                            samples.append((int(reply.read()), time.perf_counter_ns() - before))
                except Exception as error:
                    errors.append(str(error))
        with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
            time.sleep(1)
            old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
            self.assertEqual(len(old), 3)
            thread = threading.Thread(target=load)
            thread.start()
            try:
                path = Path(cli[-1]).with_suffix(".json")
                path.write_text(json.dumps(dict(status(db)["desired"]["demo"], version="v2")))
                update(db, Namespace(action="apply", file=path))
                for _ in range(100):
                    time.sleep(0.1)
                    new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
                    if len(new) == 3 and new <= {pid for pid, _ in samples}:
                        break
                else:
                    self.fail("replacement workers did not all receive traffic")
            finally:
                done.set()
                thread.join()
            self.assertFalse(old & new)
            print(len(samples), len(errors), sum(t for _, t in samples))
            print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
            self.assertFalse(errors, errors[:3])

    def test_failover(self):
        with self.cluster(True) as (cli, port), ExitStack() as stack:
            db = stack.enter_context(closing(connect(cli[-1])))
            with ExitStack() as reserved:
                ports = []
                for _ in range(3):
                    sock = reserved.enter_context(socket.socket(type=socket.SOCK_DGRAM))
                    sock.bind(("127.0.0.1", 0))
                    ports.append(str(sock.getsockname()[1]))
            peers = {}
            for i in range(3):
                command = [sys.executable, "-m", "minikube_py.controlplane.controller"]
                child = stack.enter_context(subprocess.Popen(command + [cli[-1], str(i), *ports]))
                stack.callback(child.terminate)
                peers[child.pid] = child
            time.sleep(2)
            state = status(db)
            leader = state["last_decision"]
            original = {r["pid"] for r in state["inventory"] if r["ready"]}
            self.assertEqual(len(original), 3)
            seen = set()
            switched = None
            for i in range(5000):
                if i == 10:
                    start = time.monotonic_ns()
                    peers[leader["pid"]].kill()
                with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
                    client.request("GET", "/")
                    with client.getresponse() as reply:
                        self.assertEqual(reply.status, 200)
                        seen.add(int(reply.read()))
                current = status(db)["last_decision"]
                if i >= 10 and not switched and current["term"] > leader["term"]:
                    self.assertNotEqual(current["pid"], leader["pid"])
                    switched = time.monotonic_ns() - start
                    self.assertEqual(seen, original)
                    update(db, Namespace(action="scale", name="demo", count=4))
                if len(seen) == 4:
                    print("failover", switched, i + 1)
                    break
            self.assertTrue(switched)
            self.assertEqual(len(seen), 4)
            self.assertTrue(original <= {r["pid"] for r in status(db)["inventory"]})

    def test_worker_loss(self):
        import os
        import signal
        from http.client import HTTPException

        with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
            time.sleep(1)
            old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
            self.assertEqual(len(old), 3)
            victim = min(old)
            attempts = errors = 0
            replacement = detected = None
            seen = set()
            start = time.monotonic_ns()
            os.kill(victim, signal.SIGKILL)
            while time.monotonic_ns() - start < 8_000_000_000:
                attempts += 1
                try:
                    with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
                        client.request("GET", "/")
                        with client.getresponse() as reply:
                            if reply.status == 200:
                                seen.add(int(reply.read()))
                            else:
                                errors += 1
                except (OSError, HTTPException, ValueError):
                    errors += 1
                ready = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
                if victim not in ready and detected is None:
                    detected = time.monotonic_ns() - start
                if len(ready) == 3 and ready - old and ready <= seen:
                    replacement = time.monotonic_ns() - start
                    break
            self.assertIsNotNone(replacement)
            self.assertEqual(old - ready, {victim})
            print("worker-loss", attempts, errors, detected, replacement)

    def test_pending(self):
        with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
            path = Path(cli[-1]).with_suffix(".json")
            path.write_text(json.dumps(dict(status(db)["desired"]["demo"], mem_mb=512)))
            update(db, Namespace(action="apply", file=path))
            time.sleep(1)
            rows = status(db)["inventory"]
            self.assertEqual(len(rows), 3)
            self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
