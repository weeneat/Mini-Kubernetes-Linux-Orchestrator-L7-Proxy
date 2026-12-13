# 005 — Grace deadline and forced exit

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `982b823`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/005-perf-shutdown.md`.

- `minikube_py/agent/process.py` at blob `f60fb63ed6df640088eb93e70e5e6269c03995e8`
- `test_process.py` at blob `a756bc437a64f3bdc009bd00208f9be6db79a2fb`

`python3 -m unittest -v test_process` passed both checks in 0.117 s on the host.
The normal worker exited on SIGTERM. A child ignoring it required SIGKILL.
To isolate the grace path, run the following in a fresh interpreter. The
timed run used the local sandbox. Each sample is in ns and excludes startup.

```sh
python3 - <<'PY'
from test_process import ProcessTest
from unittest.mock import patch
from minikube_py.agent.process import stop
from time import monotonic_ns

def timed(pid, grace):
    start = monotonic_ns()
    result = stop(pid, grace)
    print(monotonic_ns()-start)
    return result

with patch("test_process.stop", timed):
    for _ in range(10):
        ProcessTest().test_escalation()
PY
```

Warm-up was 30,568,997. The nine timed results were 30656898, 30667050,
30553713, 30510209, 30928901, 30623519, 30535996, 30589162 and 30642124.
All ten children ignored SIGTERM, were killed after the grace period and were reaped.

- Mean = 275,707,572 ns / 9 = **30.6342 ms**.
- Ideal floor = the full 30 ms grace period with instantaneous escalation.
  Excess = 0.6342 ms, or (30.634175 / 30 − 1) × 100 = **2.11%**.
- Practical target = third shortest of nine trials = 30.553713 ms.
  Excess = 0.08046 ms, or (30.634175 / 30.553713 − 1) × 100 = **0.26%**.

For a 30 ms grace period, the parent typically checks waitpid immediately,
then near 10, 20 and 30 ms. Each failed check does constant bookkeeping.
The parent sleeps between calls, so wall time includes deliberate waiting.
The overhead includes scheduling, signal delivery and reaping. The test
did not measure their individual contributions. Memory is constant per call.
See the [walkthrough](005-explain-shutdown.md) for both exit paths.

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
  2   import signal
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(signal)  16 STORE_NAME(signal)
  3   import time
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(time)  24 STORE_NAME(time)
  6   def spawn(command):
      26 LOAD_CONST(spawn)  28 MAKE_FUNCTION  30 STORE_NAME(spawn)
 26   def reap(pid):
      32 LOAD_CONST(reap)  34 MAKE_FUNCTION  36 STORE_NAME(reap)
 31   def stop(pid, grace=1.0):
      38 LOAD_CONST((1.0,))  40 LOAD_CONST(stop)  42 MAKE_FUNCTION  44 SET_FUNCTION_ATTRIBUTE(defaults)
      46 STORE_NAME(stop)  48 LOAD_CONST(None)  50 RETURN_VALUE
```

#### `spawn`

```text
  6   def spawn(command):
      0 RESUME(0)
  8   reader, writer = os.pipe()
      2 LOAD_GLOBAL(os)  12 LOAD_ATTR(pipe)  32 PUSH_NULL  34 CALL(0)  42 UNPACK_SEQUENCE(2)
      46 STORE_FAST_STORE_FAST(reader, writer)
  9   try:
      48 NOP
 10   pid = os.fork()
      50 LOAD_GLOBAL(os)  60 LOAD_ATTR(fork)  80 PUSH_NULL  82 CALL(0)  90 STORE_FAST(pid)
 15   if pid == 0:
      92 LOAD_FAST(pid)  94 LOAD_SMALL_INT(0)  96 COMPARE_OP(bool(==))  100 POP_JUMP_IF_FALSE(to 302)
      104 NOT_TAKEN
 16   try:
      106 NOP
 17   os.close(reader)
      108 LOAD_GLOBAL(os)  118 LOAD_ATTR(close)  138 PUSH_NULL  140 LOAD_FAST(reader)
      142 CALL(1)  150 POP_TOP
 18   os.dup2(writer, 1)
      152 LOAD_GLOBAL(os)  162 LOAD_ATTR(dup2)  182 PUSH_NULL  184 LOAD_FAST(writer)
      186 LOAD_SMALL_INT(1)  188 CALL(2)  196 POP_TOP
 19   os.execvp(command[0], command)
      198 LOAD_GLOBAL(os)  208 LOAD_ATTR(execvp)  228 PUSH_NULL  230 LOAD_FAST(command)
      232 LOAD_SMALL_INT(0)  234 BINARY_OP([])  246 LOAD_FAST(command)  248 CALL(2)
      256 POP_TOP
 21   os._exit(127)
      258 LOAD_GLOBAL(os)  268 LOAD_ATTR(_exit)  288 PUSH_NULL  290 LOAD_SMALL_INT(127)
      292 CALL(1)  300 POP_TOP
 22   os.close(writer)
      302 LOAD_GLOBAL(os)  312 LOAD_ATTR(close)  332 PUSH_NULL  334 LOAD_FAST(writer)
      336 CALL(1)  344 POP_TOP
 23   return pid, os.fdopen(reader, "rb")
      346 LOAD_FAST(pid)  348 LOAD_GLOBAL(os)  358 LOAD_ATTR(fdopen)  378 PUSH_NULL
      380 LOAD_FAST(reader)  382 LOAD_CONST('rb')  384 CALL(2)  392 BUILD_TUPLE(2)  394 RETURN_VALUE
  -   (compiler-generated)
      396 PUSH_EXC_INFO
 11   except OSError:
      398 LOAD_GLOBAL(OSError)  408 CHECK_EXC_MATCH  410 POP_JUMP_IF_FALSE(to 508)
      414 NOT_TAKEN  416 POP_TOP
 12   os.close(reader)
      418 LOAD_GLOBAL(os)  428 LOAD_ATTR(close)  448 PUSH_NULL  450 LOAD_FAST(reader)
      452 CALL(1)  460 POP_TOP
 13   os.close(writer)
      462 LOAD_GLOBAL(os)  472 LOAD_ATTR(close)  492 PUSH_NULL  494 LOAD_FAST(writer)
      496 CALL(1)  504 POP_TOP
 14   raise
      506 RAISE_VARARGS(0)
 11   except OSError:
      508 RERAISE(0)
  -   (compiler-generated)
      510 COPY(3)  512 POP_EXCEPT  514 RERAISE(1)  516 PUSH_EXC_INFO
 21   os._exit(127)
      518 LOAD_GLOBAL(os)  528 LOAD_ATTR(_exit)  548 PUSH_NULL  550 LOAD_SMALL_INT(127)
      552 CALL(1)  560 POP_TOP  562 RERAISE(0)
  -   (compiler-generated)
      564 COPY(3)  566 POP_EXCEPT  568 RERAISE(1)
```

#### `reap`

```text
 26   def reap(pid):
      0 RESUME(0)
 27   _, status = os.waitpid(pid, 0)
      2 LOAD_GLOBAL(os)  12 LOAD_ATTR(waitpid)  32 PUSH_NULL  34 LOAD_FAST_BORROW(pid)
      36 LOAD_SMALL_INT(0)  38 CALL(2)  46 UNPACK_SEQUENCE(2)  50 STORE_FAST_STORE_FAST(_, status)
 28   return os.waitstatus_to_exitcode(status)
      52 LOAD_GLOBAL(os)  62 LOAD_ATTR(waitstatus_to_exitcode)  82 PUSH_NULL  84 LOAD_FAST_BORROW(status)
      86 CALL(1)  94 RETURN_VALUE
```

#### `stop`

```text
 31   def stop(pid, grace=1.0):
      0 RESUME(0)
 33   deadline = time.monotonic() + grace
      2 LOAD_GLOBAL(time)  12 LOAD_ATTR(monotonic)  32 PUSH_NULL  34 CALL(0)  42 LOAD_FAST_BORROW(grace)
      44 BINARY_OP(+)  56 STORE_FAST(deadline)
 34   os.kill(pid, signal.SIGTERM)
      58 LOAD_GLOBAL(os)  68 LOAD_ATTR(kill)  88 PUSH_NULL  90 LOAD_FAST_BORROW(pid)
      92 LOAD_GLOBAL(signal)  102 LOAD_ATTR(SIGTERM)  122 CALL(2)  130 POP_TOP
 35   while True:
      132 NOP
 36   exited, status = os.waitpid(pid, os.WNOHANG)
      134 LOAD_GLOBAL(os)  144 LOAD_ATTR(waitpid)  164 PUSH_NULL  166 LOAD_FAST_BORROW(pid)
      168 LOAD_GLOBAL(os)  178 LOAD_ATTR(WNOHANG)  198 CALL(2)  206 UNPACK_SEQUENCE(2)
      210 STORE_FAST_STORE_FAST(exited, status)
 37   if exited:
      212 LOAD_FAST_BORROW(exited)  214 TO_BOOL  222 POP_JUMP_IF_FALSE(to 272)  226 NOT_TAKEN
 38   return os.waitstatus_to_exitcode(status)
      228 LOAD_GLOBAL(os)  238 LOAD_ATTR(waitstatus_to_exitcode)  258 PUSH_NULL  260 LOAD_FAST_BORROW(status)
      262 CALL(1)  270 RETURN_VALUE
 39   remaining = deadline - time.monotonic()
      272 LOAD_FAST_BORROW(deadline)  274 LOAD_GLOBAL(time)  284 LOAD_ATTR(monotonic)
      304 PUSH_NULL  306 CALL(0)  314 BINARY_OP(-)  326 STORE_FAST(remaining)
 40   if remaining <= 0:
      328 LOAD_FAST_BORROW(remaining)  330 LOAD_SMALL_INT(0)  332 COMPARE_OP(bool(<=))
      336 POP_JUMP_IF_FALSE(to 438)  340 NOT_TAKEN
 41   os.kill(pid, signal.SIGKILL)
      342 LOAD_GLOBAL(os)  352 LOAD_ATTR(kill)  372 PUSH_NULL  374 LOAD_FAST_BORROW(pid)
      376 LOAD_GLOBAL(signal)  386 LOAD_ATTR(SIGKILL)  406 CALL(2)  414 POP_TOP
 42   return reap(pid)
      416 LOAD_GLOBAL(reap + NULL)  426 LOAD_FAST_BORROW(pid)  428 CALL(1)  436 RETURN_VALUE
 43   time.sleep(min(0.01, remaining))
      438 LOAD_GLOBAL(time)  448 LOAD_ATTR(sleep)  468 PUSH_NULL  470 LOAD_GLOBAL(min + NULL)
      480 LOAD_CONST(0.01)  482 LOAD_FAST_BORROW(remaining)  484 CALL(2)  492 CALL(1)
      500 POP_TOP  502 JUMP_BACKWARD(to 132)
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
  5   import time
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(time)  40 STORE_NAME(time)
  6   import unittest
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(None)  46 IMPORT_NAME(unittest)  48 STORE_NAME(unittest)
  8   from minikube_py.agent.process import spawn, stop
      50 LOAD_SMALL_INT(0)  52 LOAD_CONST(('spawn', 'stop'))  54 IMPORT_NAME(minikube_py.agent.process)
      56 IMPORT_FROM(spawn)  58 STORE_NAME(spawn)  60 IMPORT_FROM(stop)  62 STORE_NAME(stop)
      64 POP_TOP
 11   class ProcessTest(unittest.TestCase):
      66 LOAD_BUILD_CLASS  68 PUSH_NULL  70 LOAD_CONST(ProcessTest)  72 MAKE_FUNCTION
      74 LOAD_CONST('ProcessTest')  76 LOAD_NAME(unittest)  78 LOAD_ATTR(TestCase)
      98 CALL(3)  106 STORE_NAME(ProcessTest)  108 LOAD_CONST(None)  110 RETURN_VALUE
```

#### `ProcessTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 11   class ProcessTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('ProcessTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(11)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 12   def test_worker(self):
      20 LOAD_CONST(test_worker)  22 MAKE_FUNCTION  24 STORE_NAME(test_worker)
 24   def test_escalation(self):
      26 LOAD_CONST(test_escalation)  28 MAKE_FUNCTION  30 STORE_NAME(test_escalation)
      32 LOAD_CONST(())  34 STORE_NAME(__static_attributes__)  36 LOAD_FAST_BORROW(__classdict__)
      38 STORE_NAME(__classdictcell__)  40 LOAD_CONST(None)  42 RETURN_VALUE
```

#### `ProcessTest.test_worker`

```text
 12   def test_worker(self):
      0 RESUME(0)
 13   pid, output = spawn([sys.executable, "-m", "minikube_py.demo_svc.worker"])
      2 LOAD_GLOBAL(spawn + NULL)  12 LOAD_GLOBAL(sys)  22 LOAD_ATTR(executable)  42 LOAD_CONST('-m')
      44 LOAD_CONST('minikube_py.demo_svc.worker')  46 BUILD_LIST(3)  48 CALL(1)  56 UNPACK_SEQUENCE(2)
      60 STORE_FAST_STORE_FAST(pid, output)
 14   with output:
      62 LOAD_FAST(output)  64 COPY(1)  66 LOAD_SPECIAL(__exit__)  68 SWAP(2)  70 SWAP(3)
      72 LOAD_SPECIAL(__enter__)  74 CALL(0)  82 POP_TOP
 15   try:
      84 NOP
 16   self.assertTrue(select.select([output], [], [], 5)[0])
      86 LOAD_FAST_BORROW(self)  88 LOAD_ATTR(assertTrue + NULL|self)  108 LOAD_GLOBAL(select)
      118 LOAD_ATTR(select)  138 PUSH_NULL  140 LOAD_FAST_BORROW(output)  142 BUILD_LIST(1)
      144 BUILD_LIST(0)  146 BUILD_LIST(0)  148 LOAD_SMALL_INT(5)  150 CALL(4)  158 LOAD_SMALL_INT(0)
      160 BINARY_OP([])  172 CALL(1)  180 POP_TOP
 17   self.assertIn(int(output.readline()), range(1, 65536))
      182 LOAD_FAST_BORROW(self)  184 LOAD_ATTR(assertIn + NULL|self)  204 LOAD_GLOBAL(int + NULL)
      214 LOAD_FAST_BORROW(output)  216 LOAD_ATTR(readline + NULL|self)  236 CALL(0)
      244 CALL(1)  252 LOAD_GLOBAL(range + NULL)  262 LOAD_SMALL_INT(1)  264 LOAD_CONST(65536)
      266 CALL(2)  274 CALL(2)  282 POP_TOP
 19   code = stop(pid)
      284 LOAD_GLOBAL(stop + NULL)  294 LOAD_FAST_BORROW(pid)  296 CALL(1)  304 STORE_FAST(code)
      306 NOP
 14   with output:
      308 LOAD_CONST(None)  310 LOAD_CONST(None)  312 LOAD_CONST(None)  314 CALL(3)
      322 POP_TOP
 20   self.assertEqual(code, -signal.SIGTERM)
      324 LOAD_FAST_BORROW(self)  326 LOAD_ATTR(assertEqual + NULL|self)  346 LOAD_FAST_CHECK(code)
      348 LOAD_GLOBAL(signal)  358 LOAD_ATTR(SIGTERM)  378 UNARY_NEGATIVE  380 CALL(2)
      388 POP_TOP
 21   with self.assertRaises(ChildProcessError):
      390 LOAD_FAST_BORROW(self)  392 LOAD_ATTR(assertRaises + NULL|self)  412 LOAD_GLOBAL(ChildProcessError)
      422 CALL(1)  430 COPY(1)  432 LOAD_SPECIAL(__exit__)  434 SWAP(2)  436 SWAP(3)  438 LOAD_SPECIAL(__enter__)
      440 CALL(0)  448 POP_TOP
 22   os.waitpid(pid, os.WNOHANG)
      450 LOAD_GLOBAL(os)  460 LOAD_ATTR(waitpid)  480 PUSH_NULL  482 LOAD_FAST_BORROW(pid)
      484 LOAD_GLOBAL(os)  494 LOAD_ATTR(WNOHANG)  514 CALL(2)  522 POP_TOP
 21   with self.assertRaises(ChildProcessError):
      524 LOAD_CONST(None)  526 LOAD_CONST(None)  528 LOAD_CONST(None)  530 CALL(3)
      538 POP_TOP  540 LOAD_CONST(None)  542 RETURN_VALUE
  -   (compiler-generated)
      544 PUSH_EXC_INFO
 19   code = stop(pid)
      546 LOAD_GLOBAL(stop + NULL)  556 LOAD_FAST(pid)  558 CALL(1)  566 STORE_FAST(code)
      568 RERAISE(0)
  -   (compiler-generated)
      570 COPY(3)  572 POP_EXCEPT  574 RERAISE(1)
 14   with output:
      576 PUSH_EXC_INFO  578 WITH_EXCEPT_START  580 TO_BOOL  588 POP_JUMP_IF_TRUE(to 596)
      592 NOT_TAKEN  594 RERAISE(2)
 14   with output:
      596 POP_TOP  598 POP_EXCEPT  600 POP_TOP  602 POP_TOP  604 POP_TOP  606 JUMP_BACKWARD_NO_INTERRUPT(to 324)
  -   (compiler-generated)
      608 COPY(3)  610 POP_EXCEPT  612 RERAISE(1)
 21   with self.assertRaises(ChildProcessError):
      614 PUSH_EXC_INFO  616 WITH_EXCEPT_START  618 TO_BOOL  626 POP_JUMP_IF_TRUE(to 634)
      630 NOT_TAKEN  632 RERAISE(2)
 21   with self.assertRaises(ChildProcessError):
      634 POP_TOP  636 POP_EXCEPT  638 POP_TOP  640 POP_TOP  642 POP_TOP  644 LOAD_CONST(None)
      646 RETURN_VALUE
  -   (compiler-generated)
      648 COPY(3)  650 POP_EXCEPT  652 RERAISE(1)
```

#### `ProcessTest.test_escalation`

```text
 24   def test_escalation(self):
      0 RESUME(0)
 25   program = """
      2 LOAD_CONST('\nimport signal\nsignal.signal(signal.SIGTERM, signal.SIG_IGN)\nprint("ready", flush=True)\nsignal.pause()\n')
      4 STORE_FAST(program)
 31   pid, output = spawn([sys.executable, "-c", program])
      6 LOAD_GLOBAL(spawn + NULL)  16 LOAD_GLOBAL(sys)  26 LOAD_ATTR(executable)  46 LOAD_CONST('-c')
      48 LOAD_FAST_BORROW(program)  50 BUILD_LIST(3)  52 CALL(1)  60 UNPACK_SEQUENCE(2)
      64 STORE_FAST_STORE_FAST(pid, output)
 32   with output:
      66 LOAD_FAST(output)  68 COPY(1)  70 LOAD_SPECIAL(__exit__)  72 SWAP(2)  74 SWAP(3)
      76 LOAD_SPECIAL(__enter__)  78 CALL(0)  86 POP_TOP
 33   try:
      88 NOP
 34   self.assertTrue(select.select([output], [], [], 5)[0])
      90 LOAD_FAST_BORROW(self)  92 LOAD_ATTR(assertTrue + NULL|self)  112 LOAD_GLOBAL(select)
      122 LOAD_ATTR(select)  142 PUSH_NULL  144 LOAD_FAST_BORROW(output)  146 BUILD_LIST(1)
      148 BUILD_LIST(0)  150 BUILD_LIST(0)  152 LOAD_SMALL_INT(5)  154 CALL(4)  162 LOAD_SMALL_INT(0)
      164 BINARY_OP([])  176 CALL(1)  184 POP_TOP
 35   self.assertEqual(output.readline(), b"ready\n")
      186 LOAD_FAST_BORROW(self)  188 LOAD_ATTR(assertEqual + NULL|self)  208 LOAD_FAST_BORROW(output)
      210 LOAD_ATTR(readline + NULL|self)  230 CALL(0)  238 LOAD_CONST(b'ready\n')
      240 CALL(2)  248 POP_TOP
 37   start = time.monotonic_ns()
      250 LOAD_GLOBAL(time)  260 LOAD_ATTR(monotonic_ns)  280 PUSH_NULL  282 CALL(0)
      290 STORE_FAST(start)
 38   code = stop(pid, grace=0.03)
      292 LOAD_GLOBAL(stop + NULL)  302 LOAD_FAST_BORROW(pid)  304 LOAD_CONST(0.03)
      306 LOAD_CONST(('grace',))  308 CALL_KW(2)  316 STORE_FAST(code)
 39   elapsed = time.monotonic_ns() - start
      318 LOAD_GLOBAL(time)  328 LOAD_ATTR(monotonic_ns)  348 PUSH_NULL  350 CALL(0)
      358 LOAD_FAST_BORROW(start)  360 BINARY_OP(-)  372 STORE_FAST(elapsed)  374 NOP
 32   with output:
      376 LOAD_CONST(None)  378 LOAD_CONST(None)  380 LOAD_CONST(None)  382 CALL(3)
      390 POP_TOP
 40   self.assertEqual(code, -signal.SIGKILL)
      392 LOAD_FAST_BORROW(self)  394 LOAD_ATTR(assertEqual + NULL|self)  414 LOAD_FAST_CHECK(code)
      416 LOAD_GLOBAL(signal)  426 LOAD_ATTR(SIGKILL)  446 UNARY_NEGATIVE  448 CALL(2)
      456 POP_TOP
 41   self.assertGreaterEqual(elapsed, 30_000_000)
      458 LOAD_FAST_BORROW(self)  460 LOAD_ATTR(assertGreaterEqual + NULL|self)
      480 LOAD_FAST_CHECK(elapsed)  482 LOAD_CONST(30000000)  484 CALL(2)  492 POP_TOP
 42   with self.assertRaises(ChildProcessError):
      494 LOAD_FAST_BORROW(self)  496 LOAD_ATTR(assertRaises + NULL|self)  516 LOAD_GLOBAL(ChildProcessError)
      526 CALL(1)  534 COPY(1)  536 LOAD_SPECIAL(__exit__)  538 SWAP(2)  540 SWAP(3)  542 LOAD_SPECIAL(__enter__)
      544 CALL(0)  552 POP_TOP
 43   os.waitpid(pid, os.WNOHANG)
      554 LOAD_GLOBAL(os)  564 LOAD_ATTR(waitpid)  584 PUSH_NULL  586 LOAD_FAST_BORROW(pid)
      588 LOAD_GLOBAL(os)  598 LOAD_ATTR(WNOHANG)  618 CALL(2)  626 POP_TOP
 42   with self.assertRaises(ChildProcessError):
      628 LOAD_CONST(None)  630 LOAD_CONST(None)  632 LOAD_CONST(None)  634 CALL(3)
      642 POP_TOP  644 LOAD_CONST(None)  646 RETURN_VALUE
  -   (compiler-generated)
      648 PUSH_EXC_INFO
 37   start = time.monotonic_ns()
      650 LOAD_GLOBAL(time)  660 LOAD_ATTR(monotonic_ns)  680 PUSH_NULL  682 CALL(0)
      690 STORE_FAST(start)
 38   code = stop(pid, grace=0.03)
      692 LOAD_GLOBAL(stop + NULL)  702 LOAD_FAST(pid)  704 LOAD_CONST(0.03)  706 LOAD_CONST(('grace',))
      708 CALL_KW(2)  716 STORE_FAST(code)
 39   elapsed = time.monotonic_ns() - start
      718 LOAD_GLOBAL(time)  728 LOAD_ATTR(monotonic_ns)  748 PUSH_NULL  750 CALL(0)
      758 LOAD_FAST(start)  760 BINARY_OP(-)  772 STORE_FAST(elapsed)  774 RERAISE(0)
  -   (compiler-generated)
      776 COPY(3)  778 POP_EXCEPT  780 RERAISE(1)
 32   with output:
      782 PUSH_EXC_INFO  784 WITH_EXCEPT_START  786 TO_BOOL  794 POP_JUMP_IF_TRUE(to 802)
      798 NOT_TAKEN  800 RERAISE(2)
 32   with output:
      802 POP_TOP  804 POP_EXCEPT  806 POP_TOP  808 POP_TOP  810 POP_TOP  812 JUMP_BACKWARD_NO_INTERRUPT(to 392)
  -   (compiler-generated)
      814 COPY(3)  816 POP_EXCEPT  818 RERAISE(1)
 42   with self.assertRaises(ChildProcessError):
      820 PUSH_EXC_INFO  822 WITH_EXCEPT_START  824 TO_BOOL  832 POP_JUMP_IF_TRUE(to 840)
      836 NOT_TAKEN  838 RERAISE(2)
 42   with self.assertRaises(ChildProcessError):
      840 POP_TOP  842 POP_EXCEPT  844 POP_TOP  846 POP_TOP  848 POP_TOP  850 LOAD_CONST(None)
      852 RETURN_VALUE
  -   (compiler-generated)
      854 COPY(3)  856 POP_EXCEPT  858 RERAISE(1)
```
