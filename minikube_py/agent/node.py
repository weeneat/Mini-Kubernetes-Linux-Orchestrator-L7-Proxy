import time

from minikube_py.agent.health import Health
from minikube_py.agent.replica import Replica
from minikube_py.isolation.cgroup import create


class Agent:
    def __init__(self, root=None):
        self.root = root
        self.workers = {}
        self.health = {}
        self.retiring = {}

    def launch(self, spec, bucket):
        group = None
        if self.root:
            group = create(self.root, spec["cpu_pct"], spec["mem_mb"], 32)
        try:
            return Replica(spec, bucket, group)
        except OSError:
            if group:
                group.rmdir()
            raise

    def reconcile(self, services, plan):
        desired = {key for key, bucket in plan.items() if bucket is not None}
        for key, worker in list(self.workers.items()):
            record = self.health[key]
            if worker.poll() is not None:
                record.crashed()
            elif key not in desired:
                self.retire(key[0], worker)
            elif record.check(worker):
                worker.terminate()
                record.crashed()
            else:
                continue
            del self.workers[key]
        for key in self.health.keys() - desired:
            del self.health[key]
        for key in sorted(desired - self.workers.keys()):
            record = self.health.setdefault(key, Health())
            if time.monotonic() >= record.retry_at:
                self.workers[key] = self.launch(services[key[0]], plan[key])

    def retire(self, name, worker):
        self.retiring[worker.pid] = (name, worker, time.monotonic())

    def drain(self, traffic):
        for pid, (name, worker, since) in list(self.retiring.items()):
            seen, held = traffic.get(name, (0, []))
            acknowledged = since <= seen <= time.monotonic() and worker.port not in held
            if worker.poll() is None:
                if not acknowledged and time.monotonic() - since < 9:
                    continue
                worker.terminate()
            del self.retiring[pid]

    def close(self):
        self.reconcile({}, {})
        for _, worker, _ in self.retiring.values():
            worker.terminate()
        self.retiring.clear()
