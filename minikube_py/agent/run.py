import subprocess
import sys
import argparse
import fcntl
import json
import signal
import time
from contextlib import closing
from pathlib import Path

from minikube_py.agent.events import child_events
from minikube_py.agent.node import Agent
from minikube_py.cli import connect, specs
from minikube_py.controlplane.decision import initialize, read
from minikube_py.controlplane.scheduler import place
from minikube_py.isolation.cgroup import delegated_root

def publish(db, agent, plan):
    rows = []
    for key, bucket in plan.items():
        worker = agent.workers.get(key)
        info = dict(name=key[0], slot=key[1], bucket=bucket, ready=False)
        if worker:
            info.update(pid=worker.pid, port=worker.port, version=worker.spec["version"],
                        ready=worker.ready)
        rows.append(info)
    with db:
        db.execute("REPLACE INTO inventory VALUES (1,?,?)", (time.time(), json.dumps(rows)))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="cluster.db")
    parser.add_argument("--cgroups", action="store_true")
    parser.add_argument("--controlled", action="store_true")
    parser.add_argument("--namespaces", action="store_true")
    args = parser.parse_args()
    if args.namespaces:
        probe = subprocess.run([sys.executable, "-m", "minikube_py.isolation.namespaces"])
        if probe.returncode:
            parser.error("namespace setup failed before worker startup")
    with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        initialize(db)
        accepted = ({}, {})
        delegation = delegated_root() if args.cgroups else None
        logs = Path(args.db + ".logs")
        logs.mkdir(mode=0o700, exist_ok=True)
        stopped = []
        for sig in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, lambda *_: stopped.append(True))
        with child_events() as wait, closing(Agent(delegation, args.namespaces, logs)) as agent:
            try:
                while not stopped:
                    if args.controlled:
                        accepted = read(db) or accepted
                        services, plan = accepted
                    else:
                        services = specs(db)
                        plan = place(services, [(100, 256)] * 10)
                    rows = db.execute("SELECT name,seen,ports FROM traffic")
                    agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
                    agent.reconcile(services, plan)
                    publish(db, agent, plan)
                    wait(0.2)
            finally:
                publish(db, agent, {})

if __name__ == "__main__":
    main()
