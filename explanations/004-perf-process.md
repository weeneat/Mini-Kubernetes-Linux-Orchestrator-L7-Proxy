# 004 — Launch and reap one child

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `e950aec`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/004-perf-process.md`.

- `minikube_py/agent/process.py` at blob `4b45685f9bcf08d1ea62c3bd07de41e25434c8ae`
- `test_process.py` at blob `152601f2e1107fdd8ad48954fe9e967bff29975a`

`python3 -m unittest -v test_process` passed in 0.070 s using host loopback.
The child announced its port, the parent sent SIGTERM and collected exit code
−15, and the kernel rejected a second wait for that PID. A separate check
of 20 nonexistent executables returned 127 each time with no net change to
the parent's open descriptor count.

### How much does the process lifecycle cost?

Use a minimal successful command to exclude Python worker imports and
networking. Run this from the repository root in a fresh Python process.
The timed run used the sandbox. Each pair is wall ns and summed child CPU ns
for 100 serial cycles. Discard the first pair as warm-up.

```sh
python3 - <<'PY'
from minikube_py.agent.process import spawn, reap
from resource import getrusage, RUSAGE_CHILDREN
from time import perf_counter_ns

def cpu():
    usage = getrusage(RUSAGE_CHILDREN)
    return round((usage.ru_utime + usage.ru_stime) * 1e9)

for batch in range(10):
    before = cpu()
    start = perf_counter_ns()
    for i in range(100):
        pid, output = spawn(['/usr/bin/true'])
        output.close()
        assert reap(pid) == 0
    elapsed = perf_counter_ns() - start
    print(elapsed, cpu() - before)
PY
```

```text
113864231 96358000
98880397 83699000
111279203 94311000
107771220 90076000
119367144 101171000
115359790 96151000
106709859 88587000
114097087 95571000
121029861 101457000
108881598 91319000
```

### Calculations

- All 900 measured exits succeeded. Wall time was 1,003,376,159 ns.
  The mean was 1,003,376,159 / 900 = **1,114.86 µs** per cycle.
- Idealized floor at the observed child CPU cost is 842,342,000 / 900 =
  **935.94 µs**. The parent launches one child at a time. Assuming all
  parent work overlaps with the child and the child never has to wait
  gives a deliberately optimistic bound. Gap = 178.93 µs, or
  (1,003,376,159 / 842,342,000 − 1) × 100 = **19.12%** above the floor.
- Third fastest batch out of nine gives a practical short-run target of
  107,771,220 / 100 = **1,077.71 µs** per cycle. Gap = 37.15 µs,
  or (1,003,376,159 / (9 × 107,771,220) − 1) × 100 = **3.45%**.
  These values describe this executable and parent process size. The full
  worker test duration above includes interpreter startup and HTTP imports.

### Follow a launch

With `['/usr/bin/true']`, `fork` returns zero to the child and a positive PID
to the parent. The child redirects standard output with `dup2`. On success
`execvp` replaces the child image, so the child never reaches the fallback
exit. The parent closes its write end so a reader can observe EOF. In this
benchmark there is no output. The parent closes the read end and blocks in
`waitpid` until the child exits. It converts the encoded status to zero.

Each iteration creates a pipe and process, sets up descriptors, loads an
executable and collects an exit status. Linux can share memory pages until
they are written, but copying page tables still costs work. Only one child
and a bounded number of descriptors are live. The gap includes parent CPU
and time off CPU. Individual syscall times and peak memory were not measured.
A child that fills a pipe can block if the parent waits before reading.
The agent must drain logs before it can supervise arbitrary verbose commands.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/agent/process.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)
  4   def spawn(command):
      10 LOAD_CONST(spawn)  12 MAKE_FUNCTION  14 STORE_NAME(spawn)
 24   def reap(pid):
      16 LOAD_CONST(reap)  18 MAKE_FUNCTION  20 STORE_NAME(reap)  22 LOAD_CONST(None)
      24 RETURN_VALUE
```

#### `spawn`

```text
  4   def spawn(command):
      0 RESUME(0)
  6   reader, writer = os.pipe()
      2 LOAD_GLOBAL(os)  12 LOAD_ATTR(pipe)  32 PUSH_NULL  34 CALL(0)  42 UNPACK_SEQUENCE(2)
      46 STORE_FAST_STORE_FAST(reader, writer)
  7   try:
      48 NOP
  8   pid = os.fork()
      50 LOAD_GLOBAL(os)  60 LOAD_ATTR(fork)  80 PUSH_NULL  82 CALL(0)  90 STORE_FAST(pid)
 13   if pid == 0:
      92 LOAD_FAST(pid)  94 LOAD_SMALL_INT(0)  96 COMPARE_OP(bool(==))  100 POP_JUMP_IF_FALSE(to 302)
      104 NOT_TAKEN
 14   try:
      106 NOP
 15   os.close(reader)
      108 LOAD_GLOBAL(os)  118 LOAD_ATTR(close)  138 PUSH_NULL  140 LOAD_FAST(reader)
      142 CALL(1)  150 POP_TOP
 16   os.dup2(writer, 1)
      152 LOAD_GLOBAL(os)  162 LOAD_ATTR(dup2)  182 PUSH_NULL  184 LOAD_FAST(writer)
      186 LOAD_SMALL_INT(1)  188 CALL(2)  196 POP_TOP
 17   os.execvp(command[0], command)
      198 LOAD_GLOBAL(os)  208 LOAD_ATTR(execvp)  228 PUSH_NULL  230 LOAD_FAST(command)
      232 LOAD_SMALL_INT(0)  234 BINARY_OP([])  246 LOAD_FAST(command)  248 CALL(2)
      256 POP_TOP
 19   os._exit(127)
      258 LOAD_GLOBAL(os)  268 LOAD_ATTR(_exit)  288 PUSH_NULL  290 LOAD_SMALL_INT(127)
      292 CALL(1)  300 POP_TOP
 20   os.close(writer)
      302 LOAD_GLOBAL(os)  312 LOAD_ATTR(close)  332 PUSH_NULL  334 LOAD_FAST(writer)
      336 CALL(1)  344 POP_TOP
 21   return pid, os.fdopen(reader, "rb")
      346 LOAD_FAST(pid)  348 LOAD_GLOBAL(os)  358 LOAD_ATTR(fdopen)  378 PUSH_NULL
      380 LOAD_FAST(reader)  382 LOAD_CONST('rb')  384 CALL(2)  392 BUILD_TUPLE(2)  394 RETURN_VALUE
  -   (compiler-generated)
      396 PUSH_EXC_INFO
  9   except OSError:
      398 LOAD_GLOBAL(OSError)  408 CHECK_EXC_MATCH  410 POP_JUMP_IF_FALSE(to 508)
      414 NOT_TAKEN  416 POP_TOP
 10   os.close(reader)
      418 LOAD_GLOBAL(os)  428 LOAD_ATTR(close)  448 PUSH_NULL  450 LOAD_FAST(reader)
      452 CALL(1)  460 POP_TOP
 11   os.close(writer)
      462 LOAD_GLOBAL(os)  472 LOAD_ATTR(close)  492 PUSH_NULL  494 LOAD_FAST(writer)
      496 CALL(1)  504 POP_TOP
 12   raise
      506 RAISE_VARARGS(0)
  9   except OSError:
      508 RERAISE(0)
  -   (compiler-generated)
      510 COPY(3)  512 POP_EXCEPT  514 RERAISE(1)  516 PUSH_EXC_INFO
 19   os._exit(127)
      518 LOAD_GLOBAL(os)  528 LOAD_ATTR(_exit)  548 PUSH_NULL  550 LOAD_SMALL_INT(127)
      552 CALL(1)  560 POP_TOP  562 RERAISE(0)
  -   (compiler-generated)
      564 COPY(3)  566 POP_EXCEPT  568 RERAISE(1)
```

#### `reap`

```text
 24   def reap(pid):
      0 RESUME(0)
 25   _, status = os.waitpid(pid, 0)
      2 LOAD_GLOBAL(os)  12 LOAD_ATTR(waitpid)  32 PUSH_NULL  34 LOAD_FAST_BORROW(pid)
      36 LOAD_SMALL_INT(0)  38 CALL(2)  46 UNPACK_SEQUENCE(2)  50 STORE_FAST_STORE_FAST(_, status)
 26   return os.waitstatus_to_exitcode(status)
      52 LOAD_GLOBAL(os)  62 LOAD_ATTR(waitstatus_to_exitcode)  82 PUSH_NULL  84 LOAD_FAST_BORROW(status)
      86 CALL(1)  94 RETURN_VALUE
```

### `test_process.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)
  2   import select
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(select)  16 STORE_NAME(select)
  3   import signal
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(signal)  24 STORE_NAME(signal)
  4   import sys
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(sys)  32 STORE_NAME(sys)
  5   import unittest
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(unittest)  40 STORE_NAME(unittest)
  7   from minikube_py.agent.process import reap, spawn
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(('reap', 'spawn'))  46 IMPORT_NAME(minikube_py.agent.process)
      48 IMPORT_FROM(reap)  50 STORE_NAME(reap)  52 IMPORT_FROM(spawn)  54 STORE_NAME(spawn)
      56 POP_TOP
 10   class ProcessTest(unittest.TestCase):
      58 LOAD_BUILD_CLASS  60 PUSH_NULL  62 LOAD_CONST(ProcessTest)  64 MAKE_FUNCTION
      66 LOAD_CONST('ProcessTest')  68 LOAD_NAME(unittest)  70 LOAD_ATTR(TestCase)
      90 CALL(3)  98 STORE_NAME(ProcessTest)  100 LOAD_CONST(None)  102 RETURN_VALUE
```

#### `ProcessTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 10   class ProcessTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('ProcessTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(10)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 11   def test_worker(self):
      20 LOAD_CONST(test_worker)  22 MAKE_FUNCTION  24 STORE_NAME(test_worker)  26 LOAD_CONST(())
      28 STORE_NAME(__static_attributes__)  30 LOAD_FAST_BORROW(__classdict__)  32 STORE_NAME(__classdictcell__)
      34 LOAD_CONST(None)  36 RETURN_VALUE
```

#### `ProcessTest.test_worker`

```text
 11   def test_worker(self):
      0 RESUME(0)
 12   pid, output = spawn([sys.executable, "-m", "minikube_py.demo_svc.worker"])
      2 LOAD_GLOBAL(spawn + NULL)  12 LOAD_GLOBAL(sys)  22 LOAD_ATTR(executable)  42 LOAD_CONST('-m')
      44 LOAD_CONST('minikube_py.demo_svc.worker')  46 BUILD_LIST(3)  48 CALL(1)  56 UNPACK_SEQUENCE(2)
      60 STORE_FAST_STORE_FAST(pid, output)
 13   with output:
      62 LOAD_FAST(output)  64 COPY(1)  66 LOAD_SPECIAL(__exit__)  68 SWAP(2)  70 SWAP(3)
      72 LOAD_SPECIAL(__enter__)  74 CALL(0)  82 POP_TOP
 14   try:
      84 NOP
 15   self.assertTrue(select.select([output], [], [], 5)[0])
      86 LOAD_FAST_BORROW(self)  88 LOAD_ATTR(assertTrue + NULL|self)  108 LOAD_GLOBAL(select)
      118 LOAD_ATTR(select)  138 PUSH_NULL  140 LOAD_FAST_BORROW(output)  142 BUILD_LIST(1)
      144 BUILD_LIST(0)  146 BUILD_LIST(0)  148 LOAD_SMALL_INT(5)  150 CALL(4)  158 LOAD_SMALL_INT(0)
      160 BINARY_OP([])  172 CALL(1)  180 POP_TOP
 16   self.assertIn(int(output.readline()), range(1, 65536))
      182 LOAD_FAST_BORROW(self)  184 LOAD_ATTR(assertIn + NULL|self)  204 LOAD_GLOBAL(int + NULL)
      214 LOAD_FAST_BORROW(output)  216 LOAD_ATTR(readline + NULL|self)  236 CALL(0)
      244 CALL(1)  252 LOAD_GLOBAL(range + NULL)  262 LOAD_SMALL_INT(1)  264 LOAD_CONST(65536)
      266 CALL(2)  274 CALL(2)  282 POP_TOP
 18   os.kill(pid, signal.SIGTERM)
      284 LOAD_GLOBAL(os)  294 LOAD_ATTR(kill)  314 PUSH_NULL  316 LOAD_FAST_BORROW(pid)
      318 LOAD_GLOBAL(signal)  328 LOAD_ATTR(SIGTERM)  348 CALL(2)  356 POP_TOP
 19   code = reap(pid)
      358 LOAD_GLOBAL(reap + NULL)  368 LOAD_FAST_BORROW(pid)  370 CALL(1)  378 STORE_FAST(code)
      380 NOP
 13   with output:
      382 LOAD_CONST(None)  384 LOAD_CONST(None)  386 LOAD_CONST(None)  388 CALL(3)
      396 POP_TOP
 20   self.assertEqual(code, -signal.SIGTERM)
      398 LOAD_FAST_BORROW(self)  400 LOAD_ATTR(assertEqual + NULL|self)  420 LOAD_FAST_CHECK(code)
      422 LOAD_GLOBAL(signal)  432 LOAD_ATTR(SIGTERM)  452 UNARY_NEGATIVE  454 CALL(2)
      462 POP_TOP
 21   with self.assertRaises(ChildProcessError):
      464 LOAD_FAST_BORROW(self)  466 LOAD_ATTR(assertRaises + NULL|self)  486 LOAD_GLOBAL(ChildProcessError)
      496 CALL(1)  504 COPY(1)  506 LOAD_SPECIAL(__exit__)  508 SWAP(2)  510 SWAP(3)  512 LOAD_SPECIAL(__enter__)
      514 CALL(0)  522 POP_TOP
 22   os.waitpid(pid, os.WNOHANG)
      524 LOAD_GLOBAL(os)  534 LOAD_ATTR(waitpid)  554 PUSH_NULL  556 LOAD_FAST_BORROW(pid)
      558 LOAD_GLOBAL(os)  568 LOAD_ATTR(WNOHANG)  588 CALL(2)  596 POP_TOP
 21   with self.assertRaises(ChildProcessError):
      598 LOAD_CONST(None)  600 LOAD_CONST(None)  602 LOAD_CONST(None)  604 CALL(3)
      612 POP_TOP  614 LOAD_CONST(None)  616 RETURN_VALUE
  -   (compiler-generated)
      618 PUSH_EXC_INFO
 18   os.kill(pid, signal.SIGTERM)
      620 LOAD_GLOBAL(os)  630 LOAD_ATTR(kill)  650 PUSH_NULL  652 LOAD_FAST(pid)  654 LOAD_GLOBAL(signal)
      664 LOAD_ATTR(SIGTERM)  684 CALL(2)  692 POP_TOP
 19   code = reap(pid)
      694 LOAD_GLOBAL(reap + NULL)  704 LOAD_FAST(pid)  706 CALL(1)  714 STORE_FAST(code)
      716 RERAISE(0)
  -   (compiler-generated)
      718 COPY(3)  720 POP_EXCEPT  722 RERAISE(1)
 13   with output:
      724 PUSH_EXC_INFO  726 WITH_EXCEPT_START  728 TO_BOOL  736 POP_JUMP_IF_TRUE(to 744)
      740 NOT_TAKEN  742 RERAISE(2)
 13   with output:
      744 POP_TOP  746 POP_EXCEPT  748 POP_TOP  750 POP_TOP  752 POP_TOP  754 JUMP_BACKWARD_NO_INTERRUPT(to 398)
  -   (compiler-generated)
      756 COPY(3)  758 POP_EXCEPT  760 RERAISE(1)
 21   with self.assertRaises(ChildProcessError):
      762 PUSH_EXC_INFO  764 WITH_EXCEPT_START  766 TO_BOOL  774 POP_JUMP_IF_TRUE(to 782)
      778 NOT_TAKEN  780 RERAISE(2)
 21   with self.assertRaises(ChildProcessError):
      782 POP_TOP  784 POP_EXCEPT  786 POP_TOP  788 POP_TOP  790 POP_TOP  792 LOAD_CONST(None)
      794 RETURN_VALUE
  -   (compiler-generated)
      796 COPY(3)  798 POP_EXCEPT  800 RERAISE(1)
```
