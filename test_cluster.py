import json
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import ExitStack
from http.client import HTTPConnection

class ClusterTest(unittest.TestCase):
    def test_scale(self):
        with ExitStack() as stack:
            py = [sys.executable, "-m"]
            db = ["--db", stack.enter_context(tempfile.TemporaryDirectory()) + "/state.db"]
            cli = py + ["minikube_py.cli"] + db
            subprocess.check_output(cli + ["apply", "demo.json"])
            agent = stack.enter_context(subprocess.Popen(py + ["minikube_py.agent.run"] + db))
            stack.callback(agent.terminate)
            args = py + ["minikube_py.proxy.run", "demo", "--port", "0"] + db
            proxy = stack.enter_context(subprocess.Popen(args, stdout=subprocess.PIPE))
            stack.callback(proxy.terminate)
            port = int(proxy.stdout.readline())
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
