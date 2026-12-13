"""Run the local benchmarks with independent temporary service databases."""
import argparse
import os
import platform
import subprocess
import sys
import time
from pathlib import Path


def run(label, command):
    print(f"\n{label}")
    start = time.monotonic_ns()
    subprocess.run(command, check=True)
    print("Scenario elapsed ns", time.monotonic_ns() - start)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--oom", action="store_true", help="enable deliberate cgroup OOM tests")
    args = parser.parse_args()
    print(platform.platform(), platform.python_version())
    print(next((line for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name")), platform.machine()), len(os.sched_getaffinity(0)), "available CPUs")
    py = [sys.executable, "-m"]
    run("Two workers | requests, elapsed ns per batch", py + ["minikube_py.bench"])
    test = py + ["unittest", "-v"]
    run("Three workers | successes, errors, summed ns and batch times",
        test + ["test_cluster.ClusterTest.test_rollout"])
    run("Worker SIGKILL | requests, errors, detection ns, recovery ns",
        test + ["test_cluster.ClusterTest.test_worker_loss"])
    run("Leader SIGKILL | election ns and successful requests",
        test + ["test_cluster.ClusterTest.test_failover"])
    if args.oom:
        run("64 MiB cgroups | victim PID, elapsed ns, sibling PID",
            ["systemd-run", "--user", "--wait", "--pipe", "--collect", "--same-dir",
             "--property=Delegate=yes", "--property=OOMPolicy=continue",
             *py, "minikube_py.isolation.check"])


if __name__ == "__main__":
    main()
