import os
from pathlib import Path

MOUNT = Path("/sys/fs/cgroup")


def delegated_root():
    """Prepare a fresh systemd user service with Delegate=yes."""
    path = Path("/proc/self/cgroup").read_text().split("0::", 1)[1].strip()
    root = MOUNT / path.lstrip("/")
    controllers = {"cpu", "memory", "pids"}
    if not controllers.issubset((root / "cgroup.controllers").read_text().split()):
        raise RuntimeError("need delegated cpu, memory and pids controllers")
    if (root / "cgroup.procs").read_text().split() != [str(os.getpid())]:
        raise RuntimeError("run in a dedicated user service")
    manager = root / "manager"
    manager.mkdir()
    (manager / "cgroup.procs").write_text(str(os.getpid()))
    (root / "cgroup.subtree_control").write_text("+cpu +memory +pids")
    return root


def create(root, cpu_pct, mem_mb, pids):
    if any(type(x) is not int or x <= 0 for x in (cpu_pct, mem_mb, pids)):
        raise ValueError("limits must be positive integers")
    group = root / f"worker-{os.urandom(8).hex()}"
    group.mkdir()
    try:
        limits = {"cpu.max": f"{cpu_pct * 1000} 100000",
                  "memory.max": str(mem_mb * 1024**2),
                  "memory.swap.max": "0", "pids.max": str(pids)}
        for name, value in limits.items():
            (group / name).write_text(value)
            if (group / name).read_text().strip() != value:
                raise RuntimeError(f"unexpected {name}")
        return group
    except BaseException:
        group.rmdir()
        raise


if __name__ == "__main__":
    worker = create(delegated_root(), 25, 64, 16)
    try:
        for key in ("cpu.max", "memory.max", "memory.swap.max", "pids.max"):
            print(key, (worker / key).read_text().strip())
    finally:
        worker.rmdir()
