# 046 — Verify a namespaced HTTP worker and fix signal exit status

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `7aac717`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/046-perf-namespace-worker.md`.

- `minikube_py/isolation/launch.py` at blob `3b0dba0ec17ba9491858c9cbdc0e35859eef0d8c`
- `minikube_py/isolation/check_namespaces.py` at blob `c5d7b24bd3c2948dd39d96de2f6014b8d0ba1b4d`

`python3 -m unittest -v test_namespace` passed both host tests. In a disposable Linux guest, all 10 calls to `WorkerIsolation("test_worker").test_worker()` verified four new namespace IDs, HTTP 200 from PID 2 and exit 143. The original launcher reported 241.

The initial unmodified launcher passed the namespace and HTTP assertions
but failed on `241 != 143`. The changed branch passed the same scenario.
Only the two Python files listed above changed executable code. The
host denied writing `/proc/self/setgroups`, so these runs answer two
different questions.

**Native host.** How long does a fork, self-TERM, wait and status
translation take here? No namespace setup or HTTP is in this measurement.
The child exits before it can run another iteration. The test restores
the parent's handler after each wait. Each iteration owns one child.
Fork creates a new task and initially shares memory using copy-on-write.
The kernel schedules both tasks and the parent may block in `waitpid`.
The comparison and subtraction in lines 12–13 are constant work. The
timings cover the entire cycle and cannot isolate those instructions.

**Disposable guest.** Can an ordinary user execute the whole launcher on
Linux with user mappings enabled? QEMU 10.2.1 used software emulation
(TCG), two virtual CPUs, 512 MiB, no network adapter and a RAM filesystem.
The guest ran the same Ubuntu kernel build and Python version as the host.
After dropping supplementary groups and selecting GID and UID 1000, the
runner timed one new test instance per sample. Guest monotonic wall times
include Python startup of both launcher and worker, namespaces, pipes,
one loopback GET and shutdown. They exclude VM boot and importing the
test module. Treat these as emulation measurements only. A native full
namespace timing remains unavailable on this host.

Each test starts three descendants. With this fixed worker the two lines
fit in one 4 KiB read, although the pipe may split them. The waiting loop
scans the accumulated bytes for newlines. An arbitrary writer could grow
this buffer and force repeated copying. This fixture runs only the known
short producer. Procfs lookups, process startup, HTTP and scheduler waits
are inferred costs. No per-syscall CPU time or RSS was measured.

[Step-by-step explanation](046-explain-namespace-worker.md)

### Linux guest with user mappings

```sh
# On compatible Linux, from the project root as a regular user
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
import time
from minikube_py.isolation.check_namespaces import WorkerIsolation
for i in range(10):
    t = time.perf_counter_ns()
    WorkerIsolation("test_worker").test_worker()
    print("CYCLE", i, time.perf_counter_ns() - t, flush=True)
PY
```

Batch times in nanoseconds, including one initial warm-up excluded from the calculations, were 9448787023, 7465245048, 7305385472, 7960349502, 8512251249, 8280400057, 9163603521, 8318939395, 7974440055, 8249280861. Each batch ran one complete cycle. The mean was 8.137 s per cycle.

- Mean = 73229895160 / 9 = **8136655017.78 ns/op**.
- Idealized target under best observed conditions = 7305385472 / 1 = 7305385472.00 ns/op. Gap = 831269545.78 ns/op (11.38%).
- Practical third-fastest batch = 7960349502 / 1 = 7960349502.00 ns/op. Gap = 176305515.78 ns/op (2.21%).

Each percentage is (mean / target − 1) × 100. Three batches reached the practical target. The idealized estimate assumes the fastest batch could be sustained. This finite run cannot establish a physical limit.

### Host supervision only

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 25 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 25 -s 'from minikube_py.isolation.launch import supervise; import os, signal; old = signal.getsignal(signal.SIGTERM)' 'pid = os.fork()
if pid == 0:
    os.kill(os.getpid(), signal.SIGTERM)
    os._exit(127)
try:
    status = supervise(pid)
finally:
    signal.signal(signal.SIGTERM, old)
assert status == 143'
```

Batch times in ns were 24646112, 27353443, 27747653, 27517009, 27412951, 24586897, 26990139, 26087279, 25193422.

- Mean = 237,534,905 / 225 = **1,055,710.69 ns/op**.
- Idealized local target = fastest batch / 25 = **983,475.88 ns/op**.
  Gap = 72,234.81 ns/op or 7.34%.
- Practical target = third fastest batch / 25 = **1,007,736.88 ns/op**.
  Gap = 47,973.81 ns/op or 4.76%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/isolation/launch.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)
  2   import signal
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(signal)  16 STORE_NAME(signal)
  3   import sys
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(sys)  24 STORE_NAME(sys)
  5   from minikube_py.isolation.namespaces import LIBC, enter
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('LIBC', 'enter'))  30 IMPORT_NAME(minikube_py.isolation.namespaces)
      32 IMPORT_FROM(LIBC)  34 STORE_NAME(LIBC)  36 IMPORT_FROM(enter)  38 STORE_NAME(enter)
      40 POP_TOP
  7   def supervise(child):
      42 LOAD_CONST(supervise)  44 MAKE_FUNCTION  46 STORE_NAME(supervise)
 15   def main(command):
      48 LOAD_CONST(main)  50 MAKE_FUNCTION  52 STORE_NAME(main)
 39   if __name__ == "__main__":
      54 LOAD_NAME(__name__)  56 LOAD_CONST('__main__')  58 COMPARE_OP(bool(==))  62 POP_JUMP_IF_FALSE(to 130)
      66 NOT_TAKEN
 40   raise SystemExit(main(sys.argv[1:]))
      68 LOAD_NAME(SystemExit)  70 PUSH_NULL  72 LOAD_NAME(main)  74 PUSH_NULL  76 LOAD_NAME(sys)
      78 LOAD_ATTR(argv)  98 LOAD_CONST(slice(1, None, None))  100 BINARY_OP([])  112 CALL(1)
      120 CALL(1)  128 RAISE_VARARGS(1)
 39   if __name__ == "__main__":
      130 LOAD_CONST(None)  132 RETURN_VALUE
```

#### `supervise`

```text
  -   (compiler-generated)
      0 MAKE_CELL(child)
  7   def supervise(child):
      2 RESUME(0)
  8   signal.signal(signal.SIGTERM, lambda *_: os.kill(child, signal.SIGTERM))
      4 LOAD_GLOBAL(signal)  14 LOAD_ATTR(signal)  34 PUSH_NULL  36 LOAD_GLOBAL(signal)
      46 LOAD_ATTR(SIGTERM)  66 LOAD_FAST_BORROW(child)  68 BUILD_TUPLE(1)  70 LOAD_CONST(<lambda>)
      72 MAKE_FUNCTION  74 SET_FUNCTION_ATTRIBUTE(closure)  76 CALL(2)  84 POP_TOP
  9   while True:
      86 NOP
 10   pid, status = os.waitpid(-1, 0)
      88 LOAD_GLOBAL(os)  98 LOAD_ATTR(waitpid)  118 PUSH_NULL  120 LOAD_CONST(-1)  122 LOAD_SMALL_INT(0)
      124 CALL(2)  132 UNPACK_SEQUENCE(2)  136 STORE_FAST_STORE_FAST(pid, status)
 11   if pid == child:
      138 LOAD_FAST_BORROW(pid)  140 LOAD_DEREF(child)  142 COMPARE_OP(bool(==))  146 POP_JUMP_IF_TRUE(to 156)
      150 NOT_TAKEN  152 JUMP_BACKWARD(to 86)
 12   code = os.waitstatus_to_exitcode(status)
      156 LOAD_GLOBAL(os)  166 LOAD_ATTR(waitstatus_to_exitcode)  186 PUSH_NULL  188 LOAD_FAST_BORROW(status)
      190 CALL(1)  198 STORE_FAST(code)
 13   return code if code >= 0 else 128 - code
      200 LOAD_FAST_BORROW(code)  202 LOAD_SMALL_INT(0)  204 COMPARE_OP(bool(>=))
      208 POP_JUMP_IF_FALSE(to 218)  212 NOT_TAKEN  214 LOAD_FAST_BORROW(code)  216 RETURN_VALUE
 13   return code if code >= 0 else 128 - code
      218 LOAD_SMALL_INT(128)  220 LOAD_FAST_BORROW(code)  222 BINARY_OP(-)  234 RETURN_VALUE
```

#### `supervise.<locals>.<lambda>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
  8   signal.signal(signal.SIGTERM, lambda *_: os.kill(child, signal.SIGTERM))
      2 RESUME(0)  4 LOAD_GLOBAL(os)  14 LOAD_ATTR(kill)  34 PUSH_NULL  36 LOAD_DEREF(child)
      38 LOAD_GLOBAL(signal)  48 LOAD_ATTR(SIGTERM)  68 CALL(2)  76 RETURN_VALUE
```

#### `main`

```text
 15   def main(command):
      0 RESUME(0)
 16   enter()
      2 LOAD_GLOBAL(enter + NULL)  12 CALL(0)  20 POP_TOP
 17   reader, writer = os.pipe()
      22 LOAD_GLOBAL(os)  32 LOAD_ATTR(pipe)  52 PUSH_NULL  54 CALL(0)  62 UNPACK_SEQUENCE(2)
      66 STORE_FAST_STORE_FAST(reader, writer)
 18   init = os.fork()
      68 LOAD_GLOBAL(os)  78 LOAD_ATTR(fork)  98 PUSH_NULL  100 CALL(0)  108 STORE_FAST(init)
 19   if init:
      110 LOAD_FAST_BORROW(init)  112 TO_BOOL  120 POP_JUMP_IF_FALSE(to 240)  124 NOT_TAKEN
 20   os.close(reader)
      126 LOAD_GLOBAL(os)  136 LOAD_ATTR(close)  156 PUSH_NULL  158 LOAD_FAST_BORROW(reader)
      160 CALL(1)  168 POP_TOP
 21   code = supervise(init)
      170 LOAD_GLOBAL(supervise + NULL)  180 LOAD_FAST_BORROW(init)  182 CALL(1)  190 STORE_FAST(code)
 22   os.close(writer)
      192 LOAD_GLOBAL(os)  202 LOAD_ATTR(close)  222 PUSH_NULL  224 LOAD_FAST_BORROW(writer)
      226 CALL(1)  234 POP_TOP
 23   return code
      236 LOAD_FAST_BORROW(code)  238 RETURN_VALUE
 24   os.close(writer)
      240 LOAD_GLOBAL(os)  250 LOAD_ATTR(close)  270 PUSH_NULL  272 LOAD_FAST_BORROW(writer)
      274 CALL(1)  282 POP_TOP
 25   if LIBC.prctl(1, signal.SIGKILL, 0, 0, 0) != 0:
      284 LOAD_GLOBAL(LIBC)  294 LOAD_ATTR(prctl)  314 PUSH_NULL  316 LOAD_SMALL_INT(1)
      318 LOAD_GLOBAL(signal)  328 LOAD_ATTR(SIGKILL)  348 LOAD_SMALL_INT(0)  350 LOAD_SMALL_INT(0)
      352 LOAD_SMALL_INT(0)  354 CALL(5)  362 LOAD_SMALL_INT(0)  364 COMPARE_OP(bool(!=))
      368 POP_JUMP_IF_FALSE(to 418)  372 NOT_TAKEN
 26   os._exit(125)
      374 LOAD_GLOBAL(os)  384 LOAD_ATTR(_exit)  404 PUSH_NULL  406 LOAD_SMALL_INT(125)
      408 CALL(1)  416 POP_TOP
 27   os.set_blocking(reader, False)
      418 LOAD_GLOBAL(os)  428 LOAD_ATTR(set_blocking)  448 PUSH_NULL  450 LOAD_FAST_BORROW(reader)
      452 LOAD_CONST(False)  454 CALL(2)  462 POP_TOP
 28   try:
      464 NOP
 29   if not os.read(reader, 1):
      466 LOAD_GLOBAL(os)  476 LOAD_ATTR(read)  496 PUSH_NULL  498 LOAD_FAST_BORROW(reader)
      500 LOAD_SMALL_INT(1)  502 CALL(2)  510 TO_BOOL  518 POP_JUMP_IF_TRUE(to 568)
      522 NOT_TAKEN
 30   os._exit(125)
      524 LOAD_GLOBAL(os)  534 LOAD_ATTR(_exit)  554 PUSH_NULL  556 LOAD_SMALL_INT(125)
      558 CALL(1)  566 POP_TOP
 33   os.close(reader)
      568 LOAD_GLOBAL(os)  578 LOAD_ATTR(close)  598 PUSH_NULL  600 LOAD_FAST(reader)
      602 CALL(1)  610 POP_TOP
 34   child = os.fork()
      612 LOAD_GLOBAL(os)  622 LOAD_ATTR(fork)  642 PUSH_NULL  644 CALL(0)  652 STORE_FAST(child)
 35   if child == 0:
      654 LOAD_FAST(child)  656 LOAD_SMALL_INT(0)  658 COMPARE_OP(bool(==))  662 POP_JUMP_IF_FALSE(to 728)
      666 NOT_TAKEN
 36   os.execvp(command[0], command)
      668 LOAD_GLOBAL(os)  678 LOAD_ATTR(execvp)  698 PUSH_NULL  700 LOAD_FAST(command)
      702 LOAD_SMALL_INT(0)  704 BINARY_OP([])  716 LOAD_FAST(command)  718 CALL(2)
      726 POP_TOP
 37   os._exit(supervise(child))
      728 LOAD_GLOBAL(os)  738 LOAD_ATTR(_exit)  758 PUSH_NULL  760 LOAD_GLOBAL(supervise + NULL)
      770 LOAD_FAST(child)  772 CALL(1)  780 CALL(1)  788 POP_TOP  790 LOAD_CONST(None)
      792 RETURN_VALUE
  -   (compiler-generated)
      794 PUSH_EXC_INFO
 31   except BlockingIOError:
      796 LOAD_GLOBAL(BlockingIOError)  806 CHECK_EXC_MATCH  808 POP_JUMP_IF_FALSE(to 820)
      812 NOT_TAKEN  814 POP_TOP
 32   pass  # The outer supervisor still holds its write end.
      816 POP_EXCEPT  818 JUMP_BACKWARD_NO_INTERRUPT(to 568)
 31   except BlockingIOError:
      820 RERAISE(0)
  -   (compiler-generated)
      822 COPY(3)  824 POP_EXCEPT  826 RERAISE(1)
```

### `minikube_py/isolation/check_namespaces.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import json
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(json)  8 STORE_NAME(json)
  2   import os
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(os)  16 STORE_NAME(os)
  3   import select
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(select)  24 STORE_NAME(select)
  4   import signal
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(signal)  32 STORE_NAME(signal)
  5   import subprocess
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(subprocess)  40 STORE_NAME(subprocess)
  6   import sys
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(None)  46 IMPORT_NAME(sys)  48 STORE_NAME(sys)
  7   import time
      50 LOAD_SMALL_INT(0)  52 LOAD_CONST(None)  54 IMPORT_NAME(time)  56 STORE_NAME(time)
  8   import unittest
      58 LOAD_SMALL_INT(0)  60 LOAD_CONST(None)  62 IMPORT_NAME(unittest)  64 STORE_NAME(unittest)
  9   from contextlib import closing
      66 LOAD_SMALL_INT(0)  68 LOAD_CONST(('closing',))  70 IMPORT_NAME(contextlib)
      72 IMPORT_FROM(closing)  74 STORE_NAME(closing)  76 POP_TOP
 10   from http.client import HTTPConnection
      78 LOAD_SMALL_INT(0)  80 LOAD_CONST(('HTTPConnection',))  82 IMPORT_NAME(http.client)
      84 IMPORT_FROM(HTTPConnection)  86 STORE_NAME(HTTPConnection)  88 POP_TOP
 11   from minikube_py.isolation.namespaces import identities
      90 LOAD_SMALL_INT(0)  92 LOAD_CONST(('identities',))  94 IMPORT_NAME(minikube_py.isolation.namespaces)
      96 IMPORT_FROM(identities)  98 STORE_NAME(identities)  100 POP_TOP
 13   WORKER = """
      102 LOAD_CONST('\nimport json, os, runpy\nfrom minikube_py.isolation.namespaces import identities\nprint(json.dumps([identities(), os.getpid(), os.getppid(), os.getuid(), os.getgid()]), flush=True)\nrunpy.run_module("minikube_py.demo_svc.worker", run_name="__main__")\n')
      104 STORE_NAME(WORKER)
 20   class WorkerIsolation(unittest.TestCase):
      106 LOAD_BUILD_CLASS  108 PUSH_NULL  110 LOAD_CONST(WorkerIsolation)  112 MAKE_FUNCTION
      114 LOAD_CONST('WorkerIsolation')  116 LOAD_NAME(unittest)  118 LOAD_ATTR(TestCase)
      138 CALL(3)  146 STORE_NAME(WorkerIsolation)  148 LOAD_CONST(None)  150 RETURN_VALUE
```

#### `WorkerIsolation`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 20   class WorkerIsolation(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('WorkerIsolation')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(20)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 21   def test_worker(self):
      20 LOAD_CONST(test_worker)  22 MAKE_FUNCTION  24 STORE_NAME(test_worker)  26 LOAD_CONST(())
      28 STORE_NAME(__static_attributes__)  30 LOAD_FAST_BORROW(__classdict__)  32 STORE_NAME(__classdictcell__)
      34 LOAD_CONST(None)  36 RETURN_VALUE
```

#### `WorkerIsolation.test_worker`

```text
 21   def test_worker(self):
      0 RESUME(0)
 22   cmd = [sys.executable, "-m", "minikube_py.isolation.launch", sys.executable, "-c", WORKER]
      2 LOAD_GLOBAL(sys)  12 LOAD_ATTR(executable)  32 LOAD_CONST('-m')  34 LOAD_CONST('minikube_py.isolation.launch')
      36 LOAD_GLOBAL(sys)  46 LOAD_ATTR(executable)  66 LOAD_CONST('-c')  68 LOAD_GLOBAL(WORKER)
      78 BUILD_LIST(6)  80 STORE_FAST(cmd)
 23   with subprocess.Popen(cmd, stdout=subprocess.PIPE, start_new_session=True) as child:
      82 LOAD_GLOBAL(subprocess)  92 LOAD_ATTR(Popen)  112 PUSH_NULL  114 LOAD_FAST_BORROW(cmd)
      116 LOAD_GLOBAL(subprocess)  126 LOAD_ATTR(PIPE)  146 LOAD_CONST(True)  148 LOAD_CONST(('stdout', 'start_new_session'))
      150 CALL_KW(3)  158 COPY(1)  160 LOAD_SPECIAL(__exit__)  162 SWAP(2)  164 SWAP(3)
      166 LOAD_SPECIAL(__enter__)  168 CALL(0)  176 STORE_FAST(child)
 24   try:
      178 NOP
 25   data = b""
      180 LOAD_CONST(b'')  182 STORE_FAST(data)
 26   deadline = time.monotonic() + 15
      184 LOAD_GLOBAL(time)  194 LOAD_ATTR(monotonic)  214 PUSH_NULL  216 CALL(0)  224 LOAD_SMALL_INT(15)
      226 BINARY_OP(+)  238 STORE_FAST(deadline)
 27   while data.count(b"\n") < 2:
      240 LOAD_FAST_BORROW(data)  242 LOAD_ATTR(count + NULL|self)  262 LOAD_CONST(b'\n')
      264 CALL(1)  272 LOAD_SMALL_INT(2)  274 COMPARE_OP(bool(<))  278 POP_JUMP_IF_FALSE(to 626)
      282 NOT_TAKEN
 28   remaining = max(0, deadline - time.monotonic())
      284 LOAD_GLOBAL(max + NULL)  294 LOAD_SMALL_INT(0)  296 LOAD_FAST_BORROW(deadline)
      298 LOAD_GLOBAL(time)  308 LOAD_ATTR(monotonic)  328 PUSH_NULL  330 CALL(0)  338 BINARY_OP(-)
      350 CALL(2)  358 STORE_FAST(remaining)
 29   self.assertTrue(select.select([child.stdout], [], [], remaining)[0])
      360 LOAD_FAST_BORROW(self)  362 LOAD_ATTR(assertTrue + NULL|self)  382 LOAD_GLOBAL(select)
      392 LOAD_ATTR(select)  412 PUSH_NULL  414 LOAD_FAST_BORROW(child)  416 LOAD_ATTR(stdout)
      436 BUILD_LIST(1)  438 BUILD_LIST(0)  440 BUILD_LIST(0)  442 LOAD_FAST_BORROW(remaining)
      444 CALL(4)  452 LOAD_SMALL_INT(0)  454 BINARY_OP([])  466 CALL(1)  474 POP_TOP
 30   chunk = os.read(child.stdout.fileno(), 4096)
      476 LOAD_GLOBAL(os)  486 LOAD_ATTR(read)  506 PUSH_NULL  508 LOAD_FAST_BORROW(child)
      510 LOAD_ATTR(stdout)  530 LOAD_ATTR(fileno + NULL|self)  550 CALL(0)  558 LOAD_CONST(4096)
      560 CALL(2)  568 STORE_FAST(chunk)
 31   self.assertTrue(chunk, "worker exited before announcing its port")
      570 LOAD_FAST_BORROW(self)  572 LOAD_ATTR(assertTrue + NULL|self)  592 LOAD_FAST_BORROW(chunk)
      594 LOAD_CONST('worker exited before announcing its port')  596 CALL(2)  604 POP_TOP
 32   data += chunk
      606 LOAD_FAST_BORROW_LOAD_FAST_BORROW(data, chunk)  608 BINARY_OP(+=)  620 STORE_FAST(data)
      622 JUMP_BACKWARD(to 240)
 33   metadata, port = data.splitlines()
      626 LOAD_FAST_BORROW(data)  628 LOAD_ATTR(splitlines + NULL|self)  648 CALL(0)
      656 UNPACK_SEQUENCE(2)  660 STORE_FAST_STORE_FAST(metadata, port)
 34   links, *ids = json.loads(metadata)
      662 LOAD_GLOBAL(json)  672 LOAD_ATTR(loads)  692 PUSH_NULL  694 LOAD_FAST_BORROW(metadata)
      696 CALL(1)  704 UNPACK_EX(1)  706 STORE_FAST_STORE_FAST(links, ids)
 35   self.assertEqual(ids, [2, 1, 0, 0])
      708 LOAD_FAST_BORROW(self)  710 LOAD_ATTR(assertEqual + NULL|self)  730 LOAD_FAST_BORROW(ids)
      732 BUILD_LIST(0)  734 LOAD_CONST((2, 1, 0, 0))  736 LIST_EXTEND(1)  738 CALL(2)
      746 POP_TOP
 36   self.assertEqual(set(links), {"user", "ipc", "uts", "pid"})
      748 LOAD_FAST_BORROW(self)  750 LOAD_ATTR(assertEqual + NULL|self)  770 LOAD_GLOBAL(set + NULL)
      780 LOAD_FAST_BORROW(links)  782 CALL(1)  790 BUILD_SET(0)  792 LOAD_CONST(frozenset({'user', 'ipc', 'uts', 'pid'}))
      794 SET_UPDATE(1)  796 CALL(2)  804 POP_TOP
 37   for name, outside in identities().items():
      806 LOAD_GLOBAL(identities + NULL)  816 CALL(0)  824 LOAD_ATTR(items + NULL|self)
      844 CALL(0)  852 GET_ITER
 37   for name, outside in identities().items():
      854 FOR_ITER(to 916)  858 UNPACK_SEQUENCE(2)  862 STORE_FAST_STORE_FAST(name, outside)
 38   self.assertNotEqual(links[name], outside)
      864 LOAD_FAST_BORROW(self)  866 LOAD_ATTR(assertNotEqual + NULL|self)  886 LOAD_FAST_BORROW_LOAD_FAST_BORROW(links, name)
      888 BINARY_OP([])  900 LOAD_FAST_BORROW(outside)  902 CALL(2)  910 POP_TOP  912 JUMP_BACKWARD(to 854)
 37   for name, outside in identities().items():
      916 END_FOR  918 POP_ITER
 39   with closing(HTTPConnection("127.0.0.1", int(port), timeout=5)) as client:
      920 LOAD_GLOBAL(closing + NULL)  930 LOAD_GLOBAL(HTTPConnection + NULL)  940 LOAD_CONST('127.0.0.1')
      942 LOAD_GLOBAL(int + NULL)  952 LOAD_FAST_BORROW(port)  954 CALL(1)  962 LOAD_SMALL_INT(5)
      964 LOAD_CONST(('timeout',))  966 CALL_KW(3)  974 CALL(1)  982 COPY(1)  984 LOAD_SPECIAL(__exit__)
      986 SWAP(2)  988 SWAP(3)  990 LOAD_SPECIAL(__enter__)  992 CALL(0)  1000 STORE_FAST(client)
 40   client.request("GET", "/")
      1002 LOAD_FAST_BORROW(client)  1004 LOAD_ATTR(request + NULL|self)  1024 LOAD_CONST('GET')
      1026 LOAD_CONST('/')  1028 CALL(2)  1036 POP_TOP
 41   with client.getresponse() as reply:
      1038 LOAD_FAST_BORROW(client)  1040 LOAD_ATTR(getresponse + NULL|self)  1060 CALL(0)
      1068 COPY(1)  1070 LOAD_SPECIAL(__exit__)  1072 SWAP(2)  1074 SWAP(3)  1076 LOAD_SPECIAL(__enter__)
      1078 CALL(0)  1086 STORE_FAST(reply)
 42   self.assertEqual((reply.status, reply.read()), (200, b"2\n"))
      1088 LOAD_FAST_BORROW(self)  1090 LOAD_ATTR(assertEqual + NULL|self)  1110 LOAD_FAST_BORROW(reply)
      1112 LOAD_ATTR(status)  1132 LOAD_FAST_BORROW(reply)  1134 LOAD_ATTR(read + NULL|self)
      1154 CALL(0)  1162 BUILD_TUPLE(2)  1164 LOAD_CONST((200, b'2\n'))  1166 CALL(2)
      1174 POP_TOP
 41   with client.getresponse() as reply:
      1176 LOAD_CONST(None)  1178 LOAD_CONST(None)  1180 LOAD_CONST(None)  1182 CALL(3)
      1190 POP_TOP
 39   with closing(HTTPConnection("127.0.0.1", int(port), timeout=5)) as client:
      1192 LOAD_CONST(None)  1194 LOAD_CONST(None)  1196 LOAD_CONST(None)  1198 CALL(3)
      1206 POP_TOP
 43   child.terminate()
      1208 LOAD_FAST_BORROW(child)  1210 LOAD_ATTR(terminate + NULL|self)  1230 CALL(0)
      1238 POP_TOP
 44   child.communicate(timeout=5)
      1240 LOAD_FAST_BORROW(child)  1242 LOAD_ATTR(communicate + NULL|self)  1262 LOAD_SMALL_INT(5)
      1264 LOAD_CONST(('timeout',))  1266 CALL_KW(1)  1274 POP_TOP
 45   self.assertEqual(child.returncode, 128 + signal.SIGTERM)
      1276 LOAD_FAST_BORROW(self)  1278 LOAD_ATTR(assertEqual + NULL|self)  1298 LOAD_FAST_BORROW(child)
      1300 LOAD_ATTR(returncode)  1320 LOAD_SMALL_INT(128)  1322 LOAD_GLOBAL(signal)
      1332 LOAD_ATTR(SIGTERM)  1352 BINARY_OP(+)  1364 CALL(2)  1372 POP_TOP
 47   if child.poll() is None:
      1374 LOAD_FAST_BORROW(child)  1376 LOAD_ATTR(poll + NULL|self)  1396 CALL(0)
      1404 POP_JUMP_IF_NOT_NONE(to 1504)  1408 NOT_TAKEN
 48   os.killpg(child.pid, signal.SIGKILL)
      1410 LOAD_GLOBAL(os)  1420 LOAD_ATTR(killpg)  1440 PUSH_NULL  1442 LOAD_FAST_BORROW(child)
      1444 LOAD_ATTR(pid)  1464 LOAD_GLOBAL(signal)  1474 LOAD_ATTR(SIGKILL)  1494 CALL(2)
      1502 POP_TOP
 23   with subprocess.Popen(cmd, stdout=subprocess.PIPE, start_new_session=True) as child:
      1504 LOAD_CONST(None)  1506 LOAD_CONST(None)  1508 LOAD_CONST(None)  1510 CALL(3)
      1518 POP_TOP  1520 LOAD_CONST(None)  1522 RETURN_VALUE
 41   with client.getresponse() as reply:
      1524 PUSH_EXC_INFO  1526 WITH_EXCEPT_START  1528 TO_BOOL  1536 POP_JUMP_IF_TRUE(to 1544)
      1540 NOT_TAKEN  1542 RERAISE(2)
 41   with client.getresponse() as reply:
      1544 POP_TOP  1546 POP_EXCEPT  1548 POP_TOP  1550 POP_TOP  1552 POP_TOP  1554 JUMP_BACKWARD_NO_INTERRUPT(to 1192)
  -   (compiler-generated)
      1556 COPY(3)  1558 POP_EXCEPT  1560 RERAISE(1)
 39   with closing(HTTPConnection("127.0.0.1", int(port), timeout=5)) as client:
      1562 PUSH_EXC_INFO  1564 WITH_EXCEPT_START  1566 TO_BOOL  1574 POP_JUMP_IF_TRUE(to 1582)
      1578 NOT_TAKEN  1580 RERAISE(2)
 39   with closing(HTTPConnection("127.0.0.1", int(port), timeout=5)) as client:
      1582 POP_TOP  1584 POP_EXCEPT  1586 POP_TOP  1588 POP_TOP  1590 POP_TOP  1592 JUMP_BACKWARD_NO_INTERRUPT(to 1208)
  -   (compiler-generated)
      1594 COPY(3)  1596 POP_EXCEPT  1598 RERAISE(1)  1600 PUSH_EXC_INFO
 47   if child.poll() is None:
      1602 LOAD_FAST(child)  1604 LOAD_ATTR(poll + NULL|self)  1624 CALL(0)  1632 POP_JUMP_IF_NOT_NONE(to 1734)
      1636 NOT_TAKEN
 48   os.killpg(child.pid, signal.SIGKILL)
      1638 LOAD_GLOBAL(os)  1648 LOAD_ATTR(killpg)  1668 PUSH_NULL  1670 LOAD_FAST(child)
      1672 LOAD_ATTR(pid)  1692 LOAD_GLOBAL(signal)  1702 LOAD_ATTR(SIGKILL)  1722 CALL(2)
      1730 POP_TOP  1732 RERAISE(0)
 47   if child.poll() is None:
      1734 RERAISE(0)
  -   (compiler-generated)
      1736 COPY(3)  1738 POP_EXCEPT  1740 RERAISE(1)
 23   with subprocess.Popen(cmd, stdout=subprocess.PIPE, start_new_session=True) as child:
      1742 PUSH_EXC_INFO  1744 WITH_EXCEPT_START  1746 TO_BOOL  1754 POP_JUMP_IF_TRUE(to 1762)
      1758 NOT_TAKEN  1760 RERAISE(2)
 23   with subprocess.Popen(cmd, stdout=subprocess.PIPE, start_new_session=True) as child:
      1762 POP_TOP  1764 POP_EXCEPT  1766 POP_TOP  1768 POP_TOP  1770 POP_TOP  1772 LOAD_CONST(None)
      1774 RETURN_VALUE
  -   (compiler-generated)
      1776 COPY(3)  1778 POP_EXCEPT  1780 RERAISE(1)
```

### Worker program passed to Python with -c

Lines here count from the first newline in the WORKER string.

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  2   import json, os, runpy
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(json)  8 STORE_NAME(json)
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(os)  16 STORE_NAME(os)
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(runpy)  24 STORE_NAME(runpy)
  3   from minikube_py.isolation.namespaces import identities
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('identities',))  30 IMPORT_NAME(minikube_py.isolation.namespaces)
      32 IMPORT_FROM(identities)  34 STORE_NAME(identities)  36 POP_TOP
  4   print(json.dumps([identities(), os.getpid(), os.getppid(), os.getuid(), os.getgid()]), flush=True)
      38 LOAD_NAME(print)  40 PUSH_NULL  42 LOAD_NAME(json)  44 LOAD_ATTR(dumps)  64 PUSH_NULL
      66 LOAD_NAME(identities)  68 PUSH_NULL  70 CALL(0)  78 LOAD_NAME(os)  80 LOAD_ATTR(getpid)
      100 PUSH_NULL  102 CALL(0)  110 LOAD_NAME(os)  112 LOAD_ATTR(getppid)  132 PUSH_NULL
      134 CALL(0)  142 LOAD_NAME(os)  144 LOAD_ATTR(getuid)  164 PUSH_NULL  166 CALL(0)
      174 LOAD_NAME(os)  176 LOAD_ATTR(getgid)  196 PUSH_NULL  198 CALL(0)  206 BUILD_LIST(5)
      208 CALL(1)  216 LOAD_CONST(True)  218 LOAD_CONST(('flush',))  220 CALL_KW(2)
      228 POP_TOP
  5   runpy.run_module("minikube_py.demo_svc.worker", run_name="__main__")
      230 LOAD_NAME(runpy)  232 LOAD_ATTR(run_module)  252 PUSH_NULL  254 LOAD_CONST('minikube_py.demo_svc.worker')
      256 LOAD_CONST('__main__')  258 LOAD_CONST(('run_name',))  260 CALL_KW(2)  268 POP_TOP
      270 LOAD_CONST(None)  272 RETURN_VALUE
```
