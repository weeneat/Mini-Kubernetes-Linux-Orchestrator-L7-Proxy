# 048 — Verify namespace and cgroup isolation on the same replica

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `0da7669`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/048-perf-combined.md`.

- `minikube_py/isolation/check_combined.py` at blob `25858db1f65bb843a7a0c9f85f9fc1c82247cf3c`
- `tools/namespace_vm.py` at blob `fb1ac57cefcb9d92efe7ccf06b7f950f120efdab`

`python3 tools/namespace_vm.py "$KERNEL" --combined` passed four fresh boots. Three timed runs averaged 28.350 s including guest setup. The default VM check and all 32 host tests also passed.

These are end-to-end timings of a test harness running on the host, with
the same guest configuration and kernel package as [047](047-perf-guest.md).
Only the two listed files changed executable code. No production code
changed in this revision. The kernel outside the guest still denies the
mapping. Native combined startup time is therefore unavailable.

For each invocation the host constructs a new initramfs, starts QEMU,
waits for the combined test and shutdown, and removes the image. Inside
the guest, UID 1000 runs the actual replica launch path. Group creation
reads back the following settings before launch.

| File | Calculation | Meaning |
| --- | --- | --- |
| `cpu.max` | 100 × 1,000 = 100,000 µs per 100,000 µs | One CPU worth of time each period across the group |
| `memory.max` | 64 × 1,024² = 67,108,864 bytes | 64 MiB for the whole group |
| `memory.swap.max` | 0 bytes | No swap allowance |
| `pids.max` | 16 tasks | Kernel task budget including threads |

The test observed three process IDs, identified the application via
`NSpid`, compared four namespace links and verified its HTTP status and
PID. The 16-task limit does not imply that 13 slots must remain available,
because a process can have threads. Group removal followed TERM and wait.
No OOM or CPU saturation was requested here. [009](009-perf-oom.md)
tested memory enforcement independently on the native host.

**Inferred work.** For P processes the check builds P path objects, reads
P status files, searches their lines and retains matching paths. With
bounded status length this takes O(P) time and space. P was three here.
Four readlink calls inspect the worker and four inspect the test process.
A readiness poll sleeps 20 ms even on the iteration that discovers the
port. The check includes that wait, HTTP, shutdown and QEMU startup. No
separate CPU time, RSS or syscall timings were collected. The extra guest
setup and the different launch path prevent attributing a time difference
from step 047 to cgroups alone.

### Regression checks

The default `python3 tools/namespace_vm.py "$KERNEL"` also passed after the
new mode was added. An unrecognized flag returned 1 with usage before setup.
The host suite ran alongside that default-mode regression, separately from
the four timed combined checks. It passed 32 tests in 14.785 seconds.

```sh
python3 -m unittest -v test_cluster test_drain test_framing test_health test_logs test_namespace test_process test_proxy test_scheduler test_spec test_votes test_worker
```

This run observed zero failures in 1,183 rollout GETs and 676 successful
GETs through leader failover and scale-out. The failover measurement was
529,034,211 ns. Abrupt worker loss caused 5 failures in 1,009 attempts and
replacement took 1,243,734,902 ns. The résumé keeps the comparable packaged
benchmarks from [043](043-perf-benchmarks.md) and uses these guest results
for the combined isolation claim.

[Step-by-step explanation](048-explain-combined.md)

### Reproduce this measurement

Set `KERNEL` following [the guest instructions](../README.md#reproduce-the-namespace-check-in-a-guest). The command below times each complete invocation on the host. The four guest unittest durations were 6.174, 5.535, 6.097 and 6.576 seconds in order. These use the guest clock.

```sh
python3 - "$KERNEL" <<'PY'
import subprocess, sys, time
for i in range(4):
    start = time.perf_counter_ns()
    subprocess.run([sys.executable, "tools/namespace_vm.py", sys.argv[1], "--combined"], check=True)
    print("HOST_CYCLE", i, time.perf_counter_ns() - start, flush=True)
PY
```

Host times in nanoseconds, in order, were 27990266432, 28087813593, 28026071485, 28935001348.
The first invocation was a warm-up and is excluded.

- Mean = 85048886426 / (3 × 10⁹) = **28.3496 s**.
- Idealized time = 28026071485 / 10⁹ = **28.0261 s**. The mean was 0.3236 s (1.15%) slower.
- Practical time = 28087813593 / 10⁹ = **28.0878 s**. The mean was 0.2618 s (0.93%) slower.

The optimistic estimate assumes the fastest measured boot and test cycle
can be repeated every time. The practical estimate uses the sample median
for a typical local run. Each gap is mean minus target and each percentage
is (mean / target − 1) × 100. These short runs provide local reference
times. They cannot establish a hardware minimum or a reliable tail latency.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/isolation/check_combined.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import re
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(re)  8 STORE_NAME(re)
  2   import sys
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(sys)  16 STORE_NAME(sys)
  3   import time
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(time)  24 STORE_NAME(time)
  4   import unittest
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(unittest)  32 STORE_NAME(unittest)
  5   from pathlib import Path
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(('Path',))  38 IMPORT_NAME(pathlib)  40 IMPORT_FROM(Path)
      42 STORE_NAME(Path)  44 POP_TOP
  6   from urllib.request import urlopen
      46 LOAD_SMALL_INT(0)  48 LOAD_CONST(('urlopen',))  50 IMPORT_NAME(urllib.request)
      52 IMPORT_FROM(urlopen)  54 STORE_NAME(urlopen)  56 POP_TOP
  7   from minikube_py.agent.replica import Replica
      58 LOAD_SMALL_INT(0)  60 LOAD_CONST(('Replica',))  62 IMPORT_NAME(minikube_py.agent.replica)
      64 IMPORT_FROM(Replica)  66 STORE_NAME(Replica)  68 POP_TOP
  8   from minikube_py.isolation.cgroup import create, delegated_root
      70 LOAD_SMALL_INT(0)  72 LOAD_CONST(('create', 'delegated_root'))  74 IMPORT_NAME(minikube_py.isolation.cgroup)
      76 IMPORT_FROM(create)  78 STORE_NAME(create)  80 IMPORT_FROM(delegated_root)
      82 STORE_NAME(delegated_root)  84 POP_TOP
  9   from minikube_py.isolation.namespaces import identities
      86 LOAD_SMALL_INT(0)  88 LOAD_CONST(('identities',))  90 IMPORT_NAME(minikube_py.isolation.namespaces)
      92 IMPORT_FROM(identities)  94 STORE_NAME(identities)  96 POP_TOP
 11   class CombinedIsolation(unittest.TestCase):
      98 LOAD_BUILD_CLASS  100 PUSH_NULL  102 LOAD_CONST(CombinedIsolation)  104 MAKE_FUNCTION
      106 LOAD_CONST('CombinedIsolation')  108 LOAD_NAME(unittest)  110 LOAD_ATTR(TestCase)
      130 CALL(3)  138 STORE_NAME(CombinedIsolation)  140 LOAD_CONST(None)  142 RETURN_VALUE
```

#### `CombinedIsolation`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 11   class CombinedIsolation(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('CombinedIsolation')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(11)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 12   def test_worker(self):
      20 LOAD_CONST(test_worker)  22 MAKE_FUNCTION  24 STORE_NAME(test_worker)  26 LOAD_CONST(())
      28 STORE_NAME(__static_attributes__)  30 LOAD_FAST_BORROW(__classdict__)  32 STORE_NAME(__classdictcell__)
      34 LOAD_CONST(None)  36 RETURN_VALUE
```

#### `CombinedIsolation.test_worker`

```text
 12   def test_worker(self):
      0 RESUME(0)
 13   group = create(delegated_root(), 100, 64, 16)
      2 LOAD_GLOBAL(create + NULL)  12 LOAD_GLOBAL(delegated_root + NULL)  22 CALL(0)
      30 LOAD_SMALL_INT(100)  32 LOAD_SMALL_INT(64)  34 LOAD_SMALL_INT(16)  36 CALL(4)
      44 STORE_FAST(group)
 14   command = [sys.executable, "-m", "minikube_py.demo_svc.worker"]
      46 LOAD_GLOBAL(sys)  56 LOAD_ATTR(executable)  76 LOAD_CONST('-m')  78 LOAD_CONST('minikube_py.demo_svc.worker')
      80 BUILD_LIST(3)  82 STORE_FAST(command)
 15   worker = Replica({"command": command}, 0, group, namespaces=True)
      84 LOAD_GLOBAL(Replica + NULL)  94 LOAD_CONST('command')  96 LOAD_FAST_BORROW(command)
      98 BUILD_MAP(1)  100 LOAD_SMALL_INT(0)  102 LOAD_FAST_BORROW(group)  104 LOAD_CONST(True)
      106 LOAD_CONST(('namespaces',))  108 CALL_KW(4)  116 STORE_FAST(worker)
 16   try:
      118 NOP
 17   deadline = time.monotonic() + 20
      120 LOAD_GLOBAL(time)  130 LOAD_ATTR(monotonic)  150 PUSH_NULL  152 CALL(0)  160 LOAD_SMALL_INT(20)
      162 BINARY_OP(+)  174 STORE_FAST(deadline)
 18   while worker.port is None:
      176 LOAD_FAST_BORROW(worker)  178 LOAD_ATTR(port)  198 POP_JUMP_IF_NOT_NONE(to 378)
      202 NOT_TAKEN
 19   self.assertLess(time.monotonic(), deadline, worker.log)
      204 LOAD_FAST_BORROW(self)  206 LOAD_ATTR(assertLess + NULL|self)  226 LOAD_GLOBAL(time)
      236 LOAD_ATTR(monotonic)  256 PUSH_NULL  258 CALL(0)  266 LOAD_FAST_BORROW_LOAD_FAST_BORROW(deadline, worker)
      268 LOAD_ATTR(log)  288 CALL(3)  296 POP_TOP
 20   worker.drain()
      298 LOAD_FAST_BORROW(worker)  300 LOAD_ATTR(drain + NULL|self)  320 CALL(0)
      328 POP_TOP
 21   time.sleep(0.02)
      330 LOAD_GLOBAL(time)  340 LOAD_ATTR(sleep)  360 PUSH_NULL  362 LOAD_CONST(0.02)
      364 CALL(1)  372 POP_TOP  374 JUMP_BACKWARD(to 176)
 22   tasks = [Path("/proc") / p for p in (group / "cgroup.procs").read_text().split()]
      378 LOAD_FAST_BORROW(group)  380 LOAD_CONST('cgroup.procs')  382 BINARY_OP(/)
      394 LOAD_ATTR(read_text + NULL|self)  414 CALL(0)  422 LOAD_ATTR(split + NULL|self)
      442 CALL(0)  450 GET_ITER  452 LOAD_FAST_AND_CLEAR(p)  454 SWAP(2)  456 BUILD_LIST(0)
      458 SWAP(2)
 22   tasks = [Path("/proc") / p for p in (group / "cgroup.procs").read_text().split()]
      460 FOR_ITER(to 506)  464 STORE_FAST(p)  466 LOAD_GLOBAL(Path + NULL)  476 LOAD_CONST('/proc')
      478 CALL(1)  486 LOAD_FAST_BORROW(p)  488 BINARY_OP(/)  500 LIST_APPEND(2)  502 JUMP_BACKWARD(to 460)
 22   tasks = [Path("/proc") / p for p in (group / "cgroup.procs").read_text().split()]
      506 END_FOR  508 POP_ITER  510 STORE_FAST(tasks)  512 STORE_FAST(p)
 23   self.assertEqual(len(tasks), 3)
      514 LOAD_FAST_BORROW(self)  516 LOAD_ATTR(assertEqual + NULL|self)  536 LOAD_GLOBAL(len + NULL)
      546 LOAD_FAST_BORROW(tasks)  548 CALL(1)  556 LOAD_SMALL_INT(3)  558 CALL(2)  566 POP_TOP
 24   app, = [p for p in tasks if re.search(r"^NSpid:.*\s2$", (p / "status").read_text(), re.M)]
      568 LOAD_FAST_BORROW(tasks)  570 GET_ITER  572 LOAD_FAST_AND_CLEAR(p)  574 SWAP(2)
      576 BUILD_LIST(0)  578 SWAP(2)
 24   app, = [p for p in tasks if re.search(r"^NSpid:.*\s2$", (p / "status").read_text(), re.M)]
      580 FOR_ITER(to 728)  584 STORE_FAST(p)  586 LOAD_GLOBAL(re)  596 LOAD_ATTR(search)
      616 PUSH_NULL  618 LOAD_CONST('^NSpid:.*\\s2$')  620 LOAD_FAST_BORROW(p)  622 LOAD_CONST('status')
      624 BINARY_OP(/)  636 LOAD_ATTR(read_text + NULL|self)  656 CALL(0)  664 LOAD_GLOBAL(re)
      674 LOAD_ATTR(M)  694 CALL(3)  702 TO_BOOL  710 POP_JUMP_IF_TRUE(to 720)  714 NOT_TAKEN
      716 JUMP_BACKWARD(to 580)
 24   app, = [p for p in tasks if re.search(r"^NSpid:.*\s2$", (p / "status").read_text(), re.M)]
      720 LOAD_FAST_BORROW(p)  722 LIST_APPEND(2)  724 JUMP_BACKWARD(to 580)
 24   app, = [p for p in tasks if re.search(r"^NSpid:.*\s2$", (p / "status").read_text(), re.M)]
      728 END_FOR  730 POP_ITER  732 SWAP(2)  734 STORE_FAST(p)  736 UNPACK_SEQUENCE(1)
      740 STORE_FAST(app)
 25   for name, outside in identities().items():
      742 LOAD_GLOBAL(identities + NULL)  752 CALL(0)  760 LOAD_ATTR(items + NULL|self)
      780 CALL(0)  788 GET_ITER
 25   for name, outside in identities().items():
      790 FOR_ITER(to 914)  794 UNPACK_SEQUENCE(2)  798 STORE_FAST_STORE_FAST(name, outside)
 26   self.assertNotEqual(str((app / "ns" / name).readlink()), outside)
      800 LOAD_FAST_BORROW(self)  802 LOAD_ATTR(assertNotEqual + NULL|self)  822 LOAD_GLOBAL(str + NULL)
      832 LOAD_FAST_BORROW(app)  834 LOAD_CONST('ns')  836 BINARY_OP(/)  848 LOAD_FAST_BORROW(name)
      850 BINARY_OP(/)  862 LOAD_ATTR(readlink + NULL|self)  882 CALL(0)  890 CALL(1)
      898 LOAD_FAST_BORROW(outside)  900 CALL(2)  908 POP_TOP  910 JUMP_BACKWARD(to 790)
 25   for name, outside in identities().items():
      914 END_FOR  916 POP_ITER
 27   with urlopen(f"http://127.0.0.1:{worker.port}/", timeout=5) as reply:
      918 LOAD_GLOBAL(urlopen + NULL)  928 LOAD_CONST('http://127.0.0.1:')  930 LOAD_FAST_BORROW(worker)
      932 LOAD_ATTR(port)  952 FORMAT_SIMPLE  954 LOAD_CONST('/')  956 BUILD_STRING(3)
      958 LOAD_SMALL_INT(5)  960 LOAD_CONST(('timeout',))  962 CALL_KW(2)  970 COPY(1)
      972 LOAD_SPECIAL(__exit__)  974 SWAP(2)  976 SWAP(3)  978 LOAD_SPECIAL(__enter__)
      980 CALL(0)  988 STORE_FAST(reply)
 28   self.assertEqual((reply.status, reply.read()), (200, b"2\n"))
      990 LOAD_FAST_BORROW(self)  992 LOAD_ATTR(assertEqual + NULL|self)  1012 LOAD_FAST_BORROW(reply)
      1014 LOAD_ATTR(status)  1034 LOAD_FAST_BORROW(reply)  1036 LOAD_ATTR(read + NULL|self)
      1056 CALL(0)  1064 BUILD_TUPLE(2)  1066 LOAD_CONST((200, b'2\n'))  1068 CALL(2)
      1076 POP_TOP
 27   with urlopen(f"http://127.0.0.1:{worker.port}/", timeout=5) as reply:
      1078 LOAD_CONST(None)  1080 LOAD_CONST(None)  1082 LOAD_CONST(None)  1084 CALL(3)
      1092 POP_TOP
 30   code = worker.terminate()
      1094 LOAD_FAST_BORROW(worker)  1096 LOAD_ATTR(terminate + NULL|self)  1116 CALL(0)
      1124 STORE_FAST(code)
 31   self.assertEqual(code, 143)
      1126 LOAD_FAST_BORROW(self)  1128 LOAD_ATTR(assertEqual + NULL|self)  1148 LOAD_FAST_BORROW(code)
      1150 LOAD_SMALL_INT(143)  1152 CALL(2)  1160 POP_TOP
 32   self.assertFalse(group.exists())
      1162 LOAD_FAST_BORROW(self)  1164 LOAD_ATTR(assertFalse + NULL|self)  1184 LOAD_FAST_BORROW(group)
      1186 LOAD_ATTR(exists + NULL|self)  1206 CALL(0)  1214 CALL(1)  1222 POP_TOP  1224 LOAD_CONST(None)
      1226 RETURN_VALUE
  -   (compiler-generated)
      1228 SWAP(2)  1230 POP_TOP
 22   tasks = [Path("/proc") / p for p in (group / "cgroup.procs").read_text().split()]
      1232 SWAP(2)  1234 STORE_FAST(p)  1236 RERAISE(0)
  -   (compiler-generated)
      1238 SWAP(2)  1240 POP_TOP
 24   app, = [p for p in tasks if re.search(r"^NSpid:.*\s2$", (p / "status").read_text(), re.M)]
      1242 SWAP(2)  1244 STORE_FAST(p)  1246 RERAISE(0)
 27   with urlopen(f"http://127.0.0.1:{worker.port}/", timeout=5) as reply:
      1248 PUSH_EXC_INFO  1250 WITH_EXCEPT_START  1252 TO_BOOL  1260 POP_JUMP_IF_TRUE(to 1268)
      1264 NOT_TAKEN  1266 RERAISE(2)
 27   with urlopen(f"http://127.0.0.1:{worker.port}/", timeout=5) as reply:
      1268 POP_TOP  1270 POP_EXCEPT  1272 POP_TOP  1274 POP_TOP  1276 POP_TOP  1278 JUMP_BACKWARD_NO_INTERRUPT(to 1094)
  -   (compiler-generated)
      1280 COPY(3)  1282 POP_EXCEPT  1284 RERAISE(1)  1286 PUSH_EXC_INFO
 30   code = worker.terminate()
      1288 LOAD_FAST(worker)  1290 LOAD_ATTR(terminate + NULL|self)  1310 CALL(0)
      1318 STORE_FAST(code)  1320 RERAISE(0)
  -   (compiler-generated)
      1322 COPY(3)  1324 POP_EXCEPT  1326 RERAISE(1)
```

### `tools/namespace_vm.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   """Run the optional namespace test in a disposable x86-64 Linux guest."""
      2 LOAD_CONST('Run the optional namespace test in a disposable x86-64 Linux guest.')
      4 STORE_NAME(__doc__)
  2   import os
      6 LOAD_SMALL_INT(0)  8 LOAD_CONST(None)  10 IMPORT_NAME(os)  12 STORE_NAME(os)
  3   import re
      14 LOAD_SMALL_INT(0)  16 LOAD_CONST(None)  18 IMPORT_NAME(re)  20 STORE_NAME(re)
  4   import subprocess
      22 LOAD_SMALL_INT(0)  24 LOAD_CONST(None)  26 IMPORT_NAME(subprocess)  28 STORE_NAME(subprocess)
  5   import sys
      30 LOAD_SMALL_INT(0)  32 LOAD_CONST(None)  34 IMPORT_NAME(sys)  36 STORE_NAME(sys)
  6   from pathlib import Path
      38 LOAD_SMALL_INT(0)  40 LOAD_CONST(('Path',))  42 IMPORT_NAME(pathlib)  44 IMPORT_FROM(Path)
      46 STORE_NAME(Path)  48 POP_TOP
  7   from tempfile import TemporaryDirectory
      50 LOAD_SMALL_INT(0)  52 LOAD_CONST(('TemporaryDirectory',))  54 IMPORT_NAME(tempfile)
      56 IMPORT_FROM(TemporaryDirectory)  58 STORE_NAME(TemporaryDirectory)  60 POP_TOP
  8   INIT = """#!/bin/sh
      62 LOAD_CONST('#!/bin/sh\nexport PATH=/bin:/usr/bin PYTHONDONTWRITEBYTECODE=1 NO_COLOR=1\nbusybox mount -t proc proc /proc || exit 1\nbusybox mount -t devtmpfs devtmpfs /dev || exit 1\nbusybox ip link set lo up || exit 1\nif [ -e /combined ]; then\n    busybox mkdir -p /sys/fs/cgroup\n    busybox mount -t cgroup2 none /sys/fs/cgroup || exit 1\n    cd /sys/fs/cgroup || exit 1\n    echo "+cpu +memory +pids" > cgroup.subtree_control || exit 1\n    busybox mkdir scope || exit 1\n    busybox chown 1000:1000 scope scope/cgroup.procs scope/cgroup.subtree_control || exit 1\nfi\ncd /work || exit 1\npython3 -I -S -c \'\nimport os, sys\nfrom pathlib import Path\ntest = "check_combined" if Path("/combined").exists() else "check_namespaces"\nif test == "check_combined":\n    Path("/sys/fs/cgroup/scope/cgroup.procs").write_text(str(os.getpid()))\nos.setgroups([])\nos.setgid(1000)\nos.setuid(1000)\nprint(os.uname().release, sys.version.split()[0], os.getuid(), os.getgid(), flush=True)\nos.execl(sys.executable, "python3", "-m", "unittest", "-v", "minikube_py.isolation." + test)\n\'\necho "GUEST EXIT $?"\nbusybox poweroff -f\n')
      64 STORE_NAME(INIT)
 37   if __name__ == "__main__":
      66 LOAD_NAME(__name__)  68 LOAD_CONST('__main__')  70 COMPARE_OP(bool(==))  74 EXTENDED_ARG(3)
      76 POP_JUMP_IF_FALSE(to 1742)  80 NOT_TAKEN
 38   if len(sys.argv) < 2 or sys.argv[2:] not in ([], ["--combined"]):
      82 LOAD_NAME(len)  84 PUSH_NULL  86 LOAD_NAME(sys)  88 LOAD_ATTR(argv)  108 CALL(1)
      116 LOAD_SMALL_INT(2)  118 COMPARE_OP(bool(<))  122 POP_JUMP_IF_TRUE(to 182)
      126 NOT_TAKEN  128 LOAD_NAME(sys)  130 LOAD_ATTR(argv)  150 LOAD_CONST(slice(2, None, None))
      152 BINARY_OP([])  164 BUILD_LIST(0)  166 LOAD_CONST('--combined')  168 BUILD_LIST(1)
      170 BUILD_TUPLE(2)  172 CONTAINS_OP(not in)  176 POP_JUMP_IF_FALSE(to 218)  180 NOT_TAKEN
 39   sys.exit("usage: namespace_vm.py KERNEL [--combined]")
      182 LOAD_NAME(sys)  184 LOAD_ATTR(exit)  204 PUSH_NULL  206 LOAD_CONST('usage: namespace_vm.py KERNEL [--combined]')
      208 CALL(1)  216 POP_TOP
 40   with TemporaryDirectory() as tmp:
      218 LOAD_NAME(TemporaryDirectory)  220 PUSH_NULL  222 CALL(0)  230 COPY(1)  232 LOAD_SPECIAL(__exit__)
      234 SWAP(2)  236 SWAP(3)  238 LOAD_SPECIAL(__enter__)  240 CALL(0)  248 STORE_NAME(tmp)
 41   os.umask(0o022)
      250 LOAD_NAME(os)  252 LOAD_ATTR(umask)  272 PUSH_NULL  274 LOAD_SMALL_INT(18)
      276 CALL(1)  284 POP_TOP
 42   kernel = Path(sys.argv[1]).resolve(strict=True)
      286 LOAD_NAME(Path)  288 PUSH_NULL  290 LOAD_NAME(sys)  292 LOAD_ATTR(argv)  312 LOAD_SMALL_INT(1)
      314 BINARY_OP([])  326 CALL(1)  334 LOAD_ATTR(resolve + NULL|self)  354 LOAD_CONST(True)
      356 LOAD_CONST(('strict',))  358 CALL_KW(1)  366 STORE_NAME(kernel)
 43   root, image = Path(tmp) / "root", Path(tmp) / "initrd"
      368 LOAD_NAME(Path)  370 PUSH_NULL  372 LOAD_NAME(tmp)  374 CALL(1)  382 LOAD_CONST('root')
      384 BINARY_OP(/)  396 LOAD_NAME(Path)  398 PUSH_NULL  400 LOAD_NAME(tmp)  402 CALL(1)
      410 LOAD_CONST('initrd')  412 BINARY_OP(/)  424 SWAP(2)  426 STORE_NAME(root)
      428 STORE_NAME(image)
 44   for name in ("bin", "dev", "proc", "etc", "work"):
      430 LOAD_CONST(('bin', 'dev', 'proc', 'etc', 'work'))  432 GET_ITER
 44   for name in ("bin", "dev", "proc", "etc", "work"):
      434 FOR_ITER(to 494)  438 STORE_NAME(name)
 45   (root / name).mkdir(parents=True)
      440 LOAD_NAME(root)  442 LOAD_NAME(name)  444 BINARY_OP(/)  456 LOAD_ATTR(mkdir + NULL|self)
      476 LOAD_CONST(True)  478 LOAD_CONST(('parents',))  480 CALL_KW(1)  488 POP_TOP
      490 JUMP_BACKWARD(to 434)
 44   for name in ("bin", "dev", "proc", "etc", "work"):
      494 END_FOR  496 POP_ITER
 46   (root / "init").write_text(INIT)
      498 LOAD_NAME(root)  500 LOAD_CONST('init')  502 BINARY_OP(/)  514 LOAD_ATTR(write_text + NULL|self)
      534 LOAD_NAME(INIT)  536 CALL(1)  544 POP_TOP
 47   (root / "init").chmod(0o755)
      546 LOAD_NAME(root)  548 LOAD_CONST('init')  550 BINARY_OP(/)  562 LOAD_ATTR(chmod + NULL|self)
      582 LOAD_CONST(493)  584 CALL(1)  592 POP_TOP
 48   (root / "bin/sh").symlink_to("busybox")
      594 LOAD_NAME(root)  596 LOAD_CONST('bin/sh')  598 BINARY_OP(/)  610 LOAD_ATTR(symlink_to + NULL|self)
      630 LOAD_CONST('busybox')  632 CALL(1)  640 POP_TOP
 49   (root / "etc/hosts").write_text("127.0.0.1 localhost\n")
      642 LOAD_NAME(root)  644 LOAD_CONST('etc/hosts')  646 BINARY_OP(/)  658 LOAD_ATTR(write_text + NULL|self)
      678 LOAD_CONST('127.0.0.1 localhost\n')  680 CALL(1)  688 POP_TOP
 50   lib = Path("/usr/lib") / Path("/usr/bin/python3").resolve().name
      690 LOAD_NAME(Path)  692 PUSH_NULL  694 LOAD_CONST('/usr/lib')  696 CALL(1)  704 LOAD_NAME(Path)
      706 PUSH_NULL  708 LOAD_CONST('/usr/bin/python3')  710 CALL(1)  718 LOAD_ATTR(resolve + NULL|self)
      738 CALL(0)  746 LOAD_ATTR(name)  766 BINARY_OP(/)  778 STORE_NAME(lib)
 51   deps = subprocess.check_output(["ldd", "/usr/bin/python3", *lib.glob("lib-dynload/*.so")], text=True)
      780 LOAD_NAME(subprocess)  782 LOAD_ATTR(check_output)  802 PUSH_NULL  804 LOAD_CONST('ldd')
      806 LOAD_CONST('/usr/bin/python3')  808 BUILD_LIST(2)  810 LOAD_NAME(lib)  812 LOAD_ATTR(glob + NULL|self)
      832 LOAD_CONST('lib-dynload/*.so')  834 CALL(1)  842 LIST_EXTEND(1)  844 LOAD_CONST(True)
      846 LOAD_CONST(('text',))  848 CALL_KW(2)  856 STORE_NAME(deps)
 52   libs = set(re.findall(r"\s(/\S+) \(0x", deps))
      858 LOAD_NAME(set)  860 PUSH_NULL  862 LOAD_NAME(re)  864 LOAD_ATTR(findall)  884 PUSH_NULL
      886 LOAD_CONST('\\s(/\\S+) \\(0x')  888 LOAD_NAME(deps)  890 CALL(2)  898 CALL(1)
      906 STORE_NAME(libs)
 53   subprocess.run(["cp", "-Hr", "--parents", "/bin/busybox", "/usr/bin/python3", lib, *libs, root], check=True)
      908 LOAD_NAME(subprocess)  910 LOAD_ATTR(run)  930 PUSH_NULL  932 LOAD_CONST('cp')
      934 LOAD_CONST('-Hr')  936 LOAD_CONST('--parents')  938 LOAD_CONST('/bin/busybox')
      940 LOAD_CONST('/usr/bin/python3')  942 LOAD_NAME(lib)  944 BUILD_LIST(6)  946 LOAD_NAME(libs)
      948 LIST_EXTEND(1)  950 LOAD_NAME(root)  952 LIST_APPEND(1)  954 LOAD_CONST(True)
      956 LOAD_CONST(('check',))  958 CALL_KW(2)  966 POP_TOP
 54   files = ["demo_svc/worker", "isolation/launch", "isolation/namespaces", "isolation/check_namespaces"]
      968 BUILD_LIST(0)  970 LOAD_CONST(('demo_svc/worker', 'isolation/launch', 'isolation/namespaces', 'isolation/check_namespaces'))
      972 LIST_EXTEND(1)  974 STORE_NAME(files)
 55   if sys.argv[2:]:
      976 LOAD_NAME(sys)  978 LOAD_ATTR(argv)  998 LOAD_CONST(slice(2, None, None))
      1000 BINARY_OP([])  1012 TO_BOOL  1020 POP_JUMP_IF_FALSE(to 1094)  1024 NOT_TAKEN
 56   (root / "combined").touch()
      1026 LOAD_NAME(root)  1028 LOAD_CONST('combined')  1030 BINARY_OP(/)  1042 LOAD_ATTR(touch + NULL|self)
      1062 CALL(0)  1070 POP_TOP
 57   files += ["agent/process", "agent/replica", "isolation/cgroup", "isolation/check_combined"]
      1072 LOAD_NAME(files)  1074 BUILD_LIST(0)  1076 LOAD_CONST(('agent/process', 'agent/replica', 'isolation/cgroup', 'isolation/check_combined'))
      1078 LIST_EXTEND(1)  1080 BINARY_OP(+=)  1092 STORE_NAME(files)
 58   subprocess.run(["cp", "--parents", *(f"minikube_py/{f}.py" for f in files), root / "work"], check=True)
      1094 LOAD_NAME(subprocess)  1096 LOAD_ATTR(run)  1116 PUSH_NULL  1118 LOAD_CONST('cp')
      1120 LOAD_CONST('--parents')  1122 BUILD_LIST(2)  1124 LOAD_CONST(<genexpr>)
      1126 MAKE_FUNCTION  1128 LOAD_NAME(files)  1130 GET_ITER  1132 CALL(0)  1140 LIST_EXTEND(1)
      1142 LOAD_NAME(root)  1144 LOAD_CONST('work')  1146 BINARY_OP(/)  1158 LIST_APPEND(1)
      1160 LOAD_CONST(True)  1162 LOAD_CONST(('check',))  1164 CALL_KW(2)  1172 POP_TOP
 59   names = subprocess.check_output(["find", ".", "-print0"], cwd=root)
      1174 LOAD_NAME(subprocess)  1176 LOAD_ATTR(check_output)  1196 PUSH_NULL  1198 BUILD_LIST(0)
      1200 LOAD_CONST(('find', '.', '-print0'))  1202 LIST_EXTEND(1)  1204 LOAD_NAME(root)
      1206 LOAD_CONST(('cwd',))  1208 CALL_KW(2)  1216 STORE_NAME(names)
 60   with image.open("wb") as out:
      1218 LOAD_NAME(image)  1220 LOAD_ATTR(open + NULL|self)  1240 LOAD_CONST('wb')
      1242 CALL(1)  1250 COPY(1)  1252 LOAD_SPECIAL(__exit__)  1254 SWAP(2)  1256 SWAP(3)
      1258 LOAD_SPECIAL(__enter__)  1260 CALL(0)  1268 STORE_NAME(out)
 61   subprocess.run(["cpio", "-o0", "-Hnewc", "--owner=0:0", "--quiet"], cwd=root, input=names, stdout=out, check=True)
      1270 LOAD_NAME(subprocess)  1272 LOAD_ATTR(run)  1292 PUSH_NULL  1294 BUILD_LIST(0)
      1296 LOAD_CONST(('cpio', '-o0', '-Hnewc', '--owner=0:0', '--quiet'))  1298 LIST_EXTEND(1)
      1300 LOAD_NAME(root)  1302 LOAD_NAME(names)  1304 LOAD_NAME(out)  1306 LOAD_CONST(True)
      1308 LOAD_CONST(('cwd', 'input', 'stdout', 'check'))  1310 CALL_KW(5)  1318 POP_TOP
 60   with image.open("wb") as out:
      1320 LOAD_CONST(None)  1322 LOAD_CONST(None)  1324 LOAD_CONST(None)  1326 CALL(3)
      1334 POP_TOP
 62   cmd = "qemu-system-x86_64 -nodefaults -nographic -serial stdio -monitor none -no-reboot -nic none".split()
      1336 LOAD_CONST('qemu-system-x86_64 -nodefaults -nographic -serial stdio -monitor none -no-reboot -nic none')
      1338 LOAD_ATTR(split + NULL|self)  1358 CALL(0)  1366 STORE_NAME(cmd)
 63   cmd.extend("-accel tcg -cpu max -smp 2 -m 512M".split())
      1368 LOAD_NAME(cmd)  1370 LOAD_ATTR(extend + NULL|self)  1390 LOAD_CONST('-accel tcg -cpu max -smp 2 -m 512M')
      1392 LOAD_ATTR(split + NULL|self)  1412 CALL(0)  1420 CALL(1)  1428 POP_TOP
 64   cmd.extend(["-kernel", kernel, "-initrd", image, "-append", "console=ttyS0 quiet panic=1"])
      1430 LOAD_NAME(cmd)  1432 LOAD_ATTR(extend + NULL|self)  1452 LOAD_CONST('-kernel')
      1454 LOAD_NAME(kernel)  1456 LOAD_CONST('-initrd')  1458 LOAD_NAME(image)  1460 LOAD_CONST('-append')
      1462 LOAD_CONST('console=ttyS0 quiet panic=1')  1464 BUILD_LIST(6)  1466 CALL(1)
      1474 POP_TOP
 65   output = subprocess.check_output(cmd, timeout=120)
      1476 LOAD_NAME(subprocess)  1478 LOAD_ATTR(check_output)  1498 PUSH_NULL  1500 LOAD_NAME(cmd)
      1502 LOAD_SMALL_INT(120)  1504 LOAD_CONST(('timeout',))  1506 CALL_KW(2)  1514 STORE_NAME(output)
 66   sys.stdout.buffer.write(output)
      1516 LOAD_NAME(sys)  1518 LOAD_ATTR(stdout)  1538 LOAD_ATTR(buffer)  1558 LOAD_ATTR(write + NULL|self)
      1578 LOAD_NAME(output)  1580 CALL(1)  1588 POP_TOP
 67   sys.exit(0 if {b"OK", b"GUEST EXIT 0"}.issubset(output.splitlines()) and b"Ran 1 test in " in output else 1)
      1590 LOAD_NAME(sys)  1592 LOAD_ATTR(exit)  1612 PUSH_NULL  1614 LOAD_CONST(b'OK')
      1616 LOAD_CONST(b'GUEST EXIT 0')  1618 BUILD_SET(2)  1620 LOAD_ATTR(issubset + NULL|self)
      1640 LOAD_NAME(output)  1642 LOAD_ATTR(splitlines + NULL|self)  1662 CALL(0)
      1670 CALL(1)  1678 TO_BOOL  1686 POP_JUMP_IF_FALSE(to 1710)  1690 NOT_TAKEN  1692 LOAD_CONST(b'Ran 1 test in ')
      1694 LOAD_NAME(output)  1696 CONTAINS_OP(in)  1700 POP_JUMP_IF_FALSE(to 1710)
      1704 NOT_TAKEN  1706 LOAD_SMALL_INT(0)  1708 JUMP_FORWARD(to 1712)
 67   sys.exit(0 if {b"OK", b"GUEST EXIT 0"}.issubset(output.splitlines()) and b"Ran 1 test in " in output else 1)
      1710 LOAD_SMALL_INT(1)
 67   sys.exit(0 if {b"OK", b"GUEST EXIT 0"}.issubset(output.splitlines()) and b"Ran 1 test in " in output else 1)
      1712 CALL(1)  1720 POP_TOP
 40   with TemporaryDirectory() as tmp:
      1722 LOAD_CONST(None)  1724 LOAD_CONST(None)  1726 LOAD_CONST(None)  1728 CALL(3)
      1736 POP_TOP  1738 LOAD_CONST(None)  1740 RETURN_VALUE
 37   if __name__ == "__main__":
      1742 LOAD_CONST(None)  1744 RETURN_VALUE
 60   with image.open("wb") as out:
      1746 PUSH_EXC_INFO  1748 WITH_EXCEPT_START  1750 TO_BOOL  1758 POP_JUMP_IF_TRUE(to 1766)
      1762 NOT_TAKEN  1764 RERAISE(2)
 60   with image.open("wb") as out:
      1766 POP_TOP  1768 POP_EXCEPT  1770 POP_TOP  1772 POP_TOP  1774 POP_TOP  1776 JUMP_BACKWARD_NO_INTERRUPT(to 1336)
  -   (compiler-generated)
      1778 COPY(3)  1780 POP_EXCEPT  1782 RERAISE(1)
 40   with TemporaryDirectory() as tmp:
      1784 PUSH_EXC_INFO  1786 WITH_EXCEPT_START  1788 TO_BOOL  1796 POP_JUMP_IF_TRUE(to 1804)
      1800 NOT_TAKEN  1802 RERAISE(2)
 40   with TemporaryDirectory() as tmp:
      1804 POP_TOP  1806 POP_EXCEPT  1808 POP_TOP  1810 POP_TOP  1812 POP_TOP  1814 LOAD_CONST(None)
      1816 RETURN_VALUE
  -   (compiler-generated)
      1818 COPY(3)  1820 POP_EXCEPT  1822 RERAISE(1)
```

#### `<genexpr>`

```text
 58   subprocess.run(["cp", "--parents", *(f"minikube_py/{f}.py" for f in files), root / "work"], check=True)
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 58   subprocess.run(["cp", "--parents", *(f"minikube_py/{f}.py" for f in files), root / "work"], check=True)
      8 FOR_ITER(to 34)  12 STORE_FAST(f)  14 LOAD_CONST('minikube_py/')  16 LOAD_FAST_BORROW(f)
      18 FORMAT_SIMPLE  20 LOAD_CONST('.py')  22 BUILD_STRING(3)  24 YIELD_VALUE(0)
      26 RESUME(5)  28 POP_TOP  30 JUMP_BACKWARD(to 8)
 58   subprocess.run(["cp", "--parents", *(f"minikube_py/{f}.py" for f in files), root / "work"], check=True)
      34 END_FOR  36 POP_ITER  38 LOAD_CONST(None)  40 RETURN_VALUE
  -   (compiler-generated)
      42 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  44 RERAISE(1)
```

### Python privilege drop inside the guest

Line numbers count from the newline after the opening quote of the Python command. BusyBox shell commands have no CPython bytecode.

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  2   import os, sys
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)  10 LOAD_SMALL_INT(0)
      12 LOAD_CONST(None)  14 IMPORT_NAME(sys)  16 STORE_NAME(sys)
  3   from pathlib import Path
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(('Path',))  22 IMPORT_NAME(pathlib)  24 IMPORT_FROM(Path)
      26 STORE_NAME(Path)  28 POP_TOP
  4   test = "check_combined" if Path("/combined").exists() else "check_namespaces"
      30 LOAD_NAME(Path)  32 PUSH_NULL  34 LOAD_CONST('/combined')  36 CALL(1)  44 LOAD_ATTR(exists + NULL|self)
      64 CALL(0)  72 TO_BOOL  80 POP_JUMP_IF_FALSE(to 90)  84 NOT_TAKEN  86 LOAD_CONST('check_combined')
      88 JUMP_FORWARD(to 92)
  4   test = "check_combined" if Path("/combined").exists() else "check_namespaces"
      90 LOAD_CONST('check_namespaces')
  4   test = "check_combined" if Path("/combined").exists() else "check_namespaces"
      92 STORE_NAME(test)
  5   if test == "check_combined":
      94 LOAD_NAME(test)  96 LOAD_CONST('check_combined')  98 COMPARE_OP(bool(==))
      102 POP_JUMP_IF_FALSE(to 196)  106 NOT_TAKEN
  6   Path("/sys/fs/cgroup/scope/cgroup.procs").write_text(str(os.getpid()))
      108 LOAD_NAME(Path)  110 PUSH_NULL  112 LOAD_CONST('/sys/fs/cgroup/scope/cgroup.procs')
      114 CALL(1)  122 LOAD_ATTR(write_text + NULL|self)  142 LOAD_NAME(str)  144 PUSH_NULL
      146 LOAD_NAME(os)  148 LOAD_ATTR(getpid)  168 PUSH_NULL  170 CALL(0)  178 CALL(1)
      186 CALL(1)  194 POP_TOP
  7   os.setgroups([])
      196 LOAD_NAME(os)  198 LOAD_ATTR(setgroups)  218 PUSH_NULL  220 BUILD_LIST(0)
      222 CALL(1)  230 POP_TOP
  8   os.setgid(1000)
      232 LOAD_NAME(os)  234 LOAD_ATTR(setgid)  254 PUSH_NULL  256 LOAD_CONST(1000)
      258 CALL(1)  266 POP_TOP
  9   os.setuid(1000)
      268 LOAD_NAME(os)  270 LOAD_ATTR(setuid)  290 PUSH_NULL  292 LOAD_CONST(1000)
      294 CALL(1)  302 POP_TOP
 10   print(os.uname().release, sys.version.split()[0], os.getuid(), os.getgid(), flush=True)
      304 LOAD_NAME(print)  306 PUSH_NULL  308 LOAD_NAME(os)  310 LOAD_ATTR(uname)  330 PUSH_NULL
      332 CALL(0)  340 LOAD_ATTR(release)  360 LOAD_NAME(sys)  362 LOAD_ATTR(version)
      382 LOAD_ATTR(split + NULL|self)  402 CALL(0)  410 LOAD_SMALL_INT(0)  412 BINARY_OP([])
      424 LOAD_NAME(os)  426 LOAD_ATTR(getuid)  446 PUSH_NULL  448 CALL(0)  456 LOAD_NAME(os)
      458 LOAD_ATTR(getgid)  478 PUSH_NULL  480 CALL(0)  488 LOAD_CONST(True)  490 LOAD_CONST(('flush',))
      492 CALL_KW(5)  500 POP_TOP
 11   os.execl(sys.executable, "python3", "-m", "unittest", "-v", "minikube_py.isolation." + test)
      502 LOAD_NAME(os)  504 LOAD_ATTR(execl)  524 PUSH_NULL  526 LOAD_NAME(sys)  528 LOAD_ATTR(executable)
      548 LOAD_CONST('python3')  550 LOAD_CONST('-m')  552 LOAD_CONST('unittest')
      554 LOAD_CONST('-v')  556 LOAD_CONST('minikube_py.isolation.')  558 LOAD_NAME(test)
      560 BINARY_OP(+)  572 CALL(6)  580 POP_TOP  582 LOAD_CONST(None)  584 RETURN_VALUE
```
