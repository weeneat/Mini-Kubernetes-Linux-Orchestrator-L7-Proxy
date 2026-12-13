"""Run the optional namespace test in a disposable x86-64 Linux guest."""
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
INIT = """#!/bin/sh
export PATH=/bin:/usr/bin PYTHONDONTWRITEBYTECODE=1 NO_COLOR=1
busybox mount -t proc proc /proc || exit 1
busybox mount -t devtmpfs devtmpfs /dev || exit 1
busybox ip link set lo up || exit 1
if [ -e /combined ]; then
    busybox mkdir -p /sys/fs/cgroup
    busybox mount -t cgroup2 none /sys/fs/cgroup || exit 1
    cd /sys/fs/cgroup || exit 1
    echo "+cpu +memory +pids" > cgroup.subtree_control || exit 1
    busybox mkdir scope || exit 1
    busybox chown 1000:1000 scope scope/cgroup.procs scope/cgroup.subtree_control || exit 1
fi
cd /work || exit 1
python3 -I -S -c '
import os, sys
from pathlib import Path
test = "check_combined" if Path("/combined").exists() else "check_namespaces"
if test == "check_combined":
    Path("/sys/fs/cgroup/scope/cgroup.procs").write_text(str(os.getpid()))
os.setgroups([])
os.setgid(1000)
os.setuid(1000)
print(os.uname().release, sys.version.split()[0], os.getuid(), os.getgid(), flush=True)
os.execl(sys.executable, "python3", "-m", "unittest", "-v", "minikube_py.isolation." + test)
'
echo "GUEST EXIT $?"
busybox poweroff -f
"""
if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[2:] not in ([], ["--combined"]):
        sys.exit("usage: namespace_vm.py KERNEL [--combined]")
    with TemporaryDirectory() as tmp:
        os.umask(0o022)
        kernel = Path(sys.argv[1]).resolve(strict=True)
        root, image = Path(tmp) / "root", Path(tmp) / "initrd"
        for name in ("bin", "dev", "proc", "etc", "work"):
            (root / name).mkdir(parents=True)
        (root / "init").write_text(INIT)
        (root / "init").chmod(0o755)
        (root / "bin/sh").symlink_to("busybox")
        (root / "etc/hosts").write_text("127.0.0.1 localhost\n")
        lib = Path("/usr/lib") / Path("/usr/bin/python3").resolve().name
        deps = subprocess.check_output(["ldd", "/usr/bin/python3", *lib.glob("lib-dynload/*.so")], text=True)
        libs = set(re.findall(r"\s(/\S+) \(0x", deps))
        subprocess.run(["cp", "-Hr", "--parents", "/bin/busybox", "/usr/bin/python3", lib, *libs, root], check=True)
        files = ["demo_svc/worker", "isolation/launch", "isolation/namespaces", "isolation/check_namespaces"]
        if sys.argv[2:]:
            (root / "combined").touch()
            files += ["agent/process", "agent/replica", "isolation/cgroup", "isolation/check_combined"]
        subprocess.run(["cp", "--parents", *(f"minikube_py/{f}.py" for f in files), root / "work"], check=True)
        names = subprocess.check_output(["find", ".", "-print0"], cwd=root)
        with image.open("wb") as out:
            subprocess.run(["cpio", "-o0", "-Hnewc", "--owner=0:0", "--quiet"], cwd=root, input=names, stdout=out, check=True)
        cmd = "qemu-system-x86_64 -nodefaults -nographic -serial stdio -monitor none -no-reboot -nic none".split()
        cmd.extend("-accel tcg -cpu max -smp 2 -m 512M".split())
        cmd.extend(["-kernel", kernel, "-initrd", image, "-append", "console=ttyS0 quiet panic=1"])
        output = subprocess.check_output(cmd, timeout=120)
        sys.stdout.buffer.write(output)
        sys.exit(0 if {b"OK", b"GUEST EXIT 0"}.issubset(output.splitlines()) and b"Ran 1 test in " in output else 1)
