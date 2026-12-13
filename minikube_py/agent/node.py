import asyncio
import time

from minikube_py.agent.health import Health, unhealthy
from minikube_py.agent.replica import Replica
from minikube_py.isolation.cgroup import create


class Agent:
    def __init__(self, root=None, namespaces=False, logs=None):
        self.logs = logs
        self.namespaces = namespaces
        self.root = root
        self.workers = {}
        self.health = {}
        self.retiring = {}
        self.candidate = None
        self.roll_health = Health()

    def launch(self, key, spec, bucket):
        group = None
        if self.root:
            group = create(self.root, spec["cpu_pct"], spec["mem_mb"], 32)
        try:
            worker = Replica(spec, bucket, group, self.namespaces)
            if self.logs:
                worker.log_path = self.logs / f"{key[0]}-{key[1]}.log"
            return worker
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
            else:
                continue
            del self.workers[key]
        if self.workers:
            for key in asyncio.run(unhealthy(self.workers, self.health)):
                self.workers.pop(key).terminate()
                self.health[key].crashed()
        for key in self.health.keys() - desired:
            del self.health[key]
        for key in sorted(desired - self.workers.keys()):
            record = self.health.setdefault(key, Health())
            if time.monotonic() >= record.retry_at:
                self.workers[key] = self.launch(key, services[key[0]], plan[key])

        self.roll(services, plan)

    def roll(self, services, plan):
        if self.candidate:
            key, new = self.candidate
            if new.poll() is not None:
                self.roll_health.crashed()
            elif key not in self.workers or new.spec != services[key[0]]:
                new.terminate()
            elif asyncio.run(self.roll_health.check(new)) or time.monotonic() - new.started > 15:
                new.terminate()
                self.roll_health.crashed()
            elif new.ready:
                self.retire(key[0], self.workers[key])
                self.workers[key] = new
                self.health[key] = Health()
                self.roll_health = Health()
            else:
                return
            self.candidate = None
        if self.retiring or time.monotonic() < self.roll_health.retry_at:
            return
        for key, current in self.workers.items():
            spec = services[key[0]]
            current.bucket = plan[key]
            if current.spec != dict(spec, replicas=current.spec["replicas"]):
                self.candidate = key, self.launch(key, spec, plan[key])
                return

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
