# 014 — Observe worker output without blocking

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `a2e1b49`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/014-perf-replica.md`.

- `minikube_py/agent/process.py` at blob `9fd7a490d5c57c660e1ec9f1df91935e9aededb1`
- `minikube_py/agent/replica.py` at blob `b63d1b60e2ee81f049a227a1166364ce2497a15c`

Ten local child checks recovered port 43000, retained the last 65,536 of 200,000 stderr bytes and reaped exit code zero. A 4 KiB in-memory drain averaged 1.04 µs.

The following check can be repeated in the repository root.

```sh
python3 - <<'PY'
from minikube_py.agent.replica import Replica
import sys
for _ in range(10):
    r = Replica(dict(command=[sys.executable, "-c",
        'import os;os.write(1,b"43000\\n");os.write(2,b"x"*200000)']), 0)
    while (code := r.poll()) is None:
        pass
    assert (r.port, code, r.log) == (43000, 0, b'x' * 65536) and r.output.closed
PY
```

The independent timing feeds 4 KiB from BytesIO into an already full
buffer. It measures copying and trimming without kernel pipe I/O or startup.
Stored bytes are bounded at 64 KiB per replica after each call. Extension,
partition and trimming can transiently use more memory. Nonblocking reads
avoid waiting on an empty pipe. Repeatedly polling without a pause would
consume CPU, so the check's busy loop is only for testing.

[Step-by-step explanation](014-explain-replica.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 10,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 10000 -s 'from minikube_py.agent.replica import Replica; from io import BytesIO; r=Replica.__new__(Replica); r.log=bytearray(65536); r.output=BytesIO(b"x"*4096); r.port=43000' 'r.output.seek(0); r.drain()'
```

Batch times in ns were 10808631, 10685553, 10893024, 10323538, 10011084, 10276108, 10244421, 10201003, 10139856.

- Mean = 93,583,218 / 90,000 = **1,039.81 ns/op**.
- Idealized local target = fastest batch / 10,000 = **1,001.11 ns/op**.
  Gap = 38.71 ns/op or 3.87%.
- Practical target = third fastest batch / 10,000 = **1,020.10 ns/op**.
  Gap = 19.71 ns/op or 1.93%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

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
  6   def spawn(command, group=None, merge_stderr=False):
      26 LOAD_CONST((None, False))  28 LOAD_CONST(spawn)  30 MAKE_FUNCTION  32 SET_FUNCTION_ATTRIBUTE(defaults)
      34 STORE_NAME(spawn)
 30   def reap(pid):
      36 LOAD_CONST(reap)  38 MAKE_FUNCTION  40 STORE_NAME(reap)
 35   def stop(pid, grace=1.0):
      42 LOAD_CONST((1.0,))  44 LOAD_CONST(stop)  46 MAKE_FUNCTION  48 SET_FUNCTION_ATTRIBUTE(defaults)
      50 STORE_NAME(stop)  52 LOAD_CONST(None)  54 RETURN_VALUE
```

#### `spawn`

```text
  6   def spawn(command, group=None, merge_stderr=False):
      0 RESUME(0)
  8   reader, writer = os.pipe()
      2 LOAD_GLOBAL(os)  12 LOAD_ATTR(pipe)  32 PUSH_NULL  34 CALL(0)  42 UNPACK_SEQUENCE(2)
      46 STORE_FAST_STORE_FAST(reader, writer)
  9   try:
      48 NOP
 10   pid = os.fork()
      50 LOAD_GLOBAL(os)  60 LOAD_ATTR(fork)  80 PUSH_NULL  82 CALL(0)  90 STORE_FAST(pid)
 15   if pid == 0:
      92 LOAD_FAST(pid)  94 LOAD_SMALL_INT(0)  96 COMPARE_OP(bool(==))  100 POP_JUMP_IF_FALSE(to 476)
      104 NOT_TAKEN
 16   try:
      106 NOP
 17   os.close(reader)
      108 LOAD_GLOBAL(os)  118 LOAD_ATTR(close)  138 PUSH_NULL  140 LOAD_FAST(reader)
      142 CALL(1)  150 POP_TOP
 18   os.dup2(writer, 1)
      152 LOAD_GLOBAL(os)  162 LOAD_ATTR(dup2)  182 PUSH_NULL  184 LOAD_FAST(writer)
      186 LOAD_SMALL_INT(1)  188 CALL(2)  196 POP_TOP
 19   if merge_stderr:
      198 LOAD_FAST(merge_stderr)  200 TO_BOOL  208 POP_JUMP_IF_FALSE(to 260)  212 NOT_TAKEN
 20   os.dup2(writer, 2)
      214 LOAD_GLOBAL(os)  224 LOAD_ATTR(dup2)  244 PUSH_NULL  246 LOAD_FAST(writer)
      248 LOAD_SMALL_INT(2)  250 CALL(2)  258 POP_TOP
 21   if group is not None:
      260 LOAD_FAST(group)  262 POP_JUMP_IF_NONE(to 372)  266 NOT_TAKEN
 22   (group / "cgroup.procs").write_text(str(os.getpid()))
      268 LOAD_FAST(group)  270 LOAD_CONST('cgroup.procs')  272 BINARY_OP(/)  284 LOAD_ATTR(write_text + NULL|self)
      304 LOAD_GLOBAL(str + NULL)  314 LOAD_GLOBAL(os)  324 LOAD_ATTR(getpid)  344 PUSH_NULL
      346 CALL(0)  354 CALL(1)  362 CALL(1)  370 POP_TOP
 23   os.execvp(command[0], command)
      372 LOAD_GLOBAL(os)  382 LOAD_ATTR(execvp)  402 PUSH_NULL  404 LOAD_FAST(command)
      406 LOAD_SMALL_INT(0)  408 BINARY_OP([])  420 LOAD_FAST(command)  422 CALL(2)
      430 POP_TOP
 25   os._exit(127)
      432 LOAD_GLOBAL(os)  442 LOAD_ATTR(_exit)  462 PUSH_NULL  464 LOAD_SMALL_INT(127)
      466 CALL(1)  474 POP_TOP
 26   os.close(writer)
      476 LOAD_GLOBAL(os)  486 LOAD_ATTR(close)  506 PUSH_NULL  508 LOAD_FAST(writer)
      510 CALL(1)  518 POP_TOP
 27   return pid, os.fdopen(reader, "rb")
      520 LOAD_FAST(pid)  522 LOAD_GLOBAL(os)  532 LOAD_ATTR(fdopen)  552 PUSH_NULL
      554 LOAD_FAST(reader)  556 LOAD_CONST('rb')  558 CALL(2)  566 BUILD_TUPLE(2)  568 RETURN_VALUE
  -   (compiler-generated)
      570 PUSH_EXC_INFO
 11   except OSError:
      572 LOAD_GLOBAL(OSError)  582 CHECK_EXC_MATCH  584 POP_JUMP_IF_FALSE(to 682)
      588 NOT_TAKEN  590 POP_TOP
 12   os.close(reader)
      592 LOAD_GLOBAL(os)  602 LOAD_ATTR(close)  622 PUSH_NULL  624 LOAD_FAST(reader)
      626 CALL(1)  634 POP_TOP
 13   os.close(writer)
      636 LOAD_GLOBAL(os)  646 LOAD_ATTR(close)  666 PUSH_NULL  668 LOAD_FAST(writer)
      670 CALL(1)  678 POP_TOP
 14   raise
      680 RAISE_VARARGS(0)
 11   except OSError:
      682 RERAISE(0)
  -   (compiler-generated)
      684 COPY(3)  686 POP_EXCEPT  688 RERAISE(1)  690 PUSH_EXC_INFO
 25   os._exit(127)
      692 LOAD_GLOBAL(os)  702 LOAD_ATTR(_exit)  722 PUSH_NULL  724 LOAD_SMALL_INT(127)
      726 CALL(1)  734 POP_TOP  736 RERAISE(0)
  -   (compiler-generated)
      738 COPY(3)  740 POP_EXCEPT  742 RERAISE(1)
```

#### `reap`

```text
 30   def reap(pid):
      0 RESUME(0)
 31   _, status = os.waitpid(pid, 0)
      2 LOAD_GLOBAL(os)  12 LOAD_ATTR(waitpid)  32 PUSH_NULL  34 LOAD_FAST_BORROW(pid)
      36 LOAD_SMALL_INT(0)  38 CALL(2)  46 UNPACK_SEQUENCE(2)  50 STORE_FAST_STORE_FAST(_, status)
 32   return os.waitstatus_to_exitcode(status)
      52 LOAD_GLOBAL(os)  62 LOAD_ATTR(waitstatus_to_exitcode)  82 PUSH_NULL  84 LOAD_FAST_BORROW(status)
      86 CALL(1)  94 RETURN_VALUE
```

#### `stop`

```text
 35   def stop(pid, grace=1.0):
      0 RESUME(0)
 37   deadline = time.monotonic() + grace
      2 LOAD_GLOBAL(time)  12 LOAD_ATTR(monotonic)  32 PUSH_NULL  34 CALL(0)  42 LOAD_FAST_BORROW(grace)
      44 BINARY_OP(+)  56 STORE_FAST(deadline)
 38   os.kill(pid, signal.SIGTERM)
      58 LOAD_GLOBAL(os)  68 LOAD_ATTR(kill)  88 PUSH_NULL  90 LOAD_FAST_BORROW(pid)
      92 LOAD_GLOBAL(signal)  102 LOAD_ATTR(SIGTERM)  122 CALL(2)  130 POP_TOP
 39   while True:
      132 NOP
 40   exited, status = os.waitpid(pid, os.WNOHANG)
      134 LOAD_GLOBAL(os)  144 LOAD_ATTR(waitpid)  164 PUSH_NULL  166 LOAD_FAST_BORROW(pid)
      168 LOAD_GLOBAL(os)  178 LOAD_ATTR(WNOHANG)  198 CALL(2)  206 UNPACK_SEQUENCE(2)
      210 STORE_FAST_STORE_FAST(exited, status)
 41   if exited:
      212 LOAD_FAST_BORROW(exited)  214 TO_BOOL  222 POP_JUMP_IF_FALSE(to 272)  226 NOT_TAKEN
 42   return os.waitstatus_to_exitcode(status)
      228 LOAD_GLOBAL(os)  238 LOAD_ATTR(waitstatus_to_exitcode)  258 PUSH_NULL  260 LOAD_FAST_BORROW(status)
      262 CALL(1)  270 RETURN_VALUE
 43   remaining = deadline - time.monotonic()
      272 LOAD_FAST_BORROW(deadline)  274 LOAD_GLOBAL(time)  284 LOAD_ATTR(monotonic)
      304 PUSH_NULL  306 CALL(0)  314 BINARY_OP(-)  326 STORE_FAST(remaining)
 44   if remaining <= 0:
      328 LOAD_FAST_BORROW(remaining)  330 LOAD_SMALL_INT(0)  332 COMPARE_OP(bool(<=))
      336 POP_JUMP_IF_FALSE(to 438)  340 NOT_TAKEN
 45   os.kill(pid, signal.SIGKILL)
      342 LOAD_GLOBAL(os)  352 LOAD_ATTR(kill)  372 PUSH_NULL  374 LOAD_FAST_BORROW(pid)
      376 LOAD_GLOBAL(signal)  386 LOAD_ATTR(SIGKILL)  406 CALL(2)  414 POP_TOP
 46   return reap(pid)
      416 LOAD_GLOBAL(reap + NULL)  426 LOAD_FAST_BORROW(pid)  428 CALL(1)  436 RETURN_VALUE
 47   time.sleep(min(0.01, remaining))
      438 LOAD_GLOBAL(time)  448 LOAD_ATTR(sleep)  468 PUSH_NULL  470 LOAD_GLOBAL(min + NULL)
      480 LOAD_CONST(0.01)  482 LOAD_FAST_BORROW(remaining)  484 CALL(2)  492 CALL(1)
      500 POP_TOP  502 JUMP_BACKWARD(to 132)
```

### `minikube_py/agent/replica.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)
  2   import time
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(time)  16 STORE_NAME(time)
  4   from minikube_py.agent.process import spawn, stop
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(('spawn', 'stop'))  22 IMPORT_NAME(minikube_py.agent.process)
      24 IMPORT_FROM(spawn)  26 STORE_NAME(spawn)  28 IMPORT_FROM(stop)  30 STORE_NAME(stop)
      32 POP_TOP
  7   class Replica:
      34 LOAD_BUILD_CLASS  36 PUSH_NULL  38 LOAD_CONST(Replica)  40 MAKE_FUNCTION  42 LOAD_CONST('Replica')
      44 CALL(2)  52 STORE_NAME(Replica)  54 LOAD_CONST(None)  56 RETURN_VALUE
```

#### `Replica`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  7   class Replica:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Replica')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(7)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  8   def __init__(self, spec, bucket, group=None):
      20 LOAD_CONST((None,))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION  26 SET_FUNCTION_ATTRIBUTE(defaults)
      28 STORE_NAME(__init__)
 19   def drain(self):
      30 LOAD_CONST(drain)  32 MAKE_FUNCTION  34 STORE_NAME(drain)
 29   def poll(self):
      36 LOAD_CONST(poll)  38 MAKE_FUNCTION  40 STORE_NAME(poll)
 37   def terminate(self):
      42 LOAD_CONST(terminate)  44 MAKE_FUNCTION  46 STORE_NAME(terminate)
 42   def release(self):
      48 LOAD_CONST(release)  50 MAKE_FUNCTION  52 STORE_NAME(release)  54 LOAD_CONST(('bucket', 'group', 'log', 'output', 'pid', 'port', 'ready', 'spec', 'started'))
      56 STORE_NAME(__static_attributes__)  58 LOAD_FAST_BORROW(__classdict__)  60 STORE_NAME(__classdictcell__)
      62 LOAD_CONST(None)  64 RETURN_VALUE
```

#### `Replica.__init__`

```text
  8   def __init__(self, spec, bucket, group=None):
      0 RESUME(0)
  9   self.spec = spec
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, self)  4 STORE_ATTR(spec)
 10   self.bucket = bucket
      14 LOAD_FAST_BORROW_LOAD_FAST_BORROW(bucket, self)  16 STORE_ATTR(bucket)
 11   self.group = group
      26 LOAD_FAST_BORROW_LOAD_FAST_BORROW(group, self)  28 STORE_ATTR(group)
 12   self.started = time.monotonic()
      38 LOAD_GLOBAL(time)  48 LOAD_ATTR(monotonic)  68 PUSH_NULL  70 CALL(0)  78 LOAD_FAST_BORROW(self)
      80 STORE_ATTR(started)
 13   self.ready = False
      90 LOAD_CONST(False)  92 LOAD_FAST_BORROW(self)  94 STORE_ATTR(ready)
 14   self.port = None
      104 LOAD_CONST(None)  106 LOAD_FAST_BORROW(self)  108 STORE_ATTR(port)
 15   self.log = bytearray()
      118 LOAD_GLOBAL(bytearray + NULL)  128 CALL(0)  136 LOAD_FAST_BORROW(self)  138 STORE_ATTR(log)
 16   self.pid, self.output = spawn(spec["command"], group, merge_stderr=True)
      148 LOAD_GLOBAL(spawn + NULL)  158 LOAD_FAST_BORROW(spec)  160 LOAD_CONST('command')
      162 BINARY_OP([])  174 LOAD_FAST_BORROW(group)  176 LOAD_CONST(True)  178 LOAD_CONST(('merge_stderr',))
      180 CALL_KW(3)  188 UNPACK_SEQUENCE(2)  192 LOAD_FAST_BORROW(self)  194 STORE_ATTR(pid)
      204 LOAD_FAST_BORROW(self)  206 STORE_ATTR(output)
 17   os.set_blocking(self.output.fileno(), False)
      216 LOAD_GLOBAL(os)  226 LOAD_ATTR(set_blocking)  246 PUSH_NULL  248 LOAD_FAST_BORROW(self)
      250 LOAD_ATTR(output)  270 LOAD_ATTR(fileno + NULL|self)  290 CALL(0)  298 LOAD_CONST(False)
      300 CALL(2)  308 POP_TOP  310 LOAD_CONST(None)  312 RETURN_VALUE
```

#### `Replica.drain`

```text
 19   def drain(self):
      0 RESUME(0)
 20   data = self.output.read1(65536)
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(output)  24 LOAD_ATTR(read1 + NULL|self)
      44 LOAD_CONST(65536)  46 CALL(1)  54 STORE_FAST(data)
 21   if data:
      56 LOAD_FAST_BORROW(data)  58 TO_BOOL  66 POP_JUMP_IF_FALSE(to 452)  70 NOT_TAKEN
 22   self.log.extend(data)
      72 LOAD_FAST_BORROW(self)  74 LOAD_ATTR(log)  94 LOAD_ATTR(extend + NULL|self)
      114 LOAD_FAST_BORROW(data)  116 CALL(1)  124 POP_TOP
 23   if self.port is None and b"\n" in self.log:
      126 LOAD_FAST_BORROW(self)  128 LOAD_ATTR(port)  148 POP_JUMP_IF_NOT_NONE(to 418)
      152 NOT_TAKEN  154 LOAD_CONST(b'\n')  156 LOAD_FAST_BORROW(self)  158 LOAD_ATTR(log)
      178 CONTAINS_OP(in)  182 POP_JUMP_IF_FALSE(to 418)  186 NOT_TAKEN
 24   line = self.log.partition(b"\n")[0]
      188 LOAD_FAST_BORROW(self)  190 LOAD_ATTR(log)  210 LOAD_ATTR(partition + NULL|self)
      230 LOAD_CONST(b'\n')  232 CALL(1)  240 LOAD_SMALL_INT(0)  242 BINARY_OP([])  254 STORE_FAST(line)
 25   if len(line) <= 5 and line.isdigit() and 0 < int(line) <= 65535:
      256 LOAD_GLOBAL(len + NULL)  266 LOAD_FAST_BORROW(line)  268 CALL(1)  276 LOAD_SMALL_INT(5)
      278 COMPARE_OP(bool(<=))  282 POP_JUMP_IF_FALSE(to 418)  286 NOT_TAKEN  288 LOAD_FAST_BORROW(line)
      290 LOAD_ATTR(isdigit + NULL|self)  310 CALL(0)  318 TO_BOOL  326 POP_JUMP_IF_FALSE(to 418)
      330 NOT_TAKEN  332 LOAD_SMALL_INT(0)  334 LOAD_GLOBAL(int + NULL)  344 LOAD_FAST_BORROW(line)
      346 CALL(1)  354 SWAP(2)  356 COPY(2)  358 COMPARE_OP(bool(<))  362 POP_JUMP_IF_FALSE(to 382)
      366 NOT_TAKEN  368 LOAD_CONST(65535)  370 COMPARE_OP(bool(<=))  374 POP_JUMP_IF_FALSE(to 418)
      378 NOT_TAKEN  380 JUMP_FORWARD(to 386)
 25   if len(line) <= 5 and line.isdigit() and 0 < int(line) <= 65535:
      382 POP_TOP  384 JUMP_FORWARD(to 418)
 26   self.port = int(line)
      386 LOAD_GLOBAL(int + NULL)  396 LOAD_FAST_BORROW(line)  398 CALL(1)  406 LOAD_FAST_BORROW(self)
      408 STORE_ATTR(port)
 27   del self.log[:-65536]
      418 LOAD_FAST_BORROW(self)  420 LOAD_ATTR(log)  440 LOAD_CONST(None)  442 LOAD_CONST(-65536)
      444 BUILD_SLICE(2)  446 DELETE_SUBSCR  448 LOAD_CONST(None)  450 RETURN_VALUE
 21   if data:
      452 LOAD_CONST(None)  454 RETURN_VALUE
```

#### `Replica.poll`

```text
 29   def poll(self):
      0 RESUME(0)
 30   self.drain()
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(drain + NULL|self)  24 CALL(0)  32 POP_TOP
 31   pid, status = os.waitpid(self.pid, os.WNOHANG)
      34 LOAD_GLOBAL(os)  44 LOAD_ATTR(waitpid)  64 PUSH_NULL  66 LOAD_FAST_BORROW(self)
      68 LOAD_ATTR(pid)  88 LOAD_GLOBAL(os)  98 LOAD_ATTR(WNOHANG)  118 CALL(2)  126 UNPACK_SEQUENCE(2)
      130 STORE_FAST_STORE_FAST(pid, status)
 32   if pid:
      132 LOAD_FAST_BORROW(pid)  134 TO_BOOL  142 POP_JUMP_IF_FALSE(to 256)  146 NOT_TAKEN
 33   self.drain()
      148 LOAD_FAST_BORROW(self)  150 LOAD_ATTR(drain + NULL|self)  170 CALL(0)  178 POP_TOP
 34   self.release()
      180 LOAD_FAST_BORROW(self)  182 LOAD_ATTR(release + NULL|self)  202 CALL(0)
      210 POP_TOP
 35   return os.waitstatus_to_exitcode(status)
      212 LOAD_GLOBAL(os)  222 LOAD_ATTR(waitstatus_to_exitcode)  242 PUSH_NULL  244 LOAD_FAST_BORROW(status)
      246 CALL(1)  254 RETURN_VALUE
 32   if pid:
      256 LOAD_CONST(None)  258 RETURN_VALUE
```

#### `Replica.terminate`

```text
 37   def terminate(self):
      0 RESUME(0)
 38   code = stop(self.pid)
      2 LOAD_GLOBAL(stop + NULL)  12 LOAD_FAST_BORROW(self)  14 LOAD_ATTR(pid)  34 CALL(1)
      42 STORE_FAST(code)
 39   self.release()
      44 LOAD_FAST_BORROW(self)  46 LOAD_ATTR(release + NULL|self)  66 CALL(0)  74 POP_TOP
 40   return code
      76 LOAD_FAST_BORROW(code)  78 RETURN_VALUE
```

#### `Replica.release`

```text
 42   def release(self):
      0 RESUME(0)
 43   self.output.close()
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(output)  24 LOAD_ATTR(close + NULL|self)
      44 CALL(0)  52 POP_TOP
 44   if self.group:
      54 LOAD_FAST_BORROW(self)  56 LOAD_ATTR(group)  76 TO_BOOL  84 POP_JUMP_IF_FALSE(to 146)
      88 NOT_TAKEN
 45   self.group.rmdir()
      90 LOAD_FAST_BORROW(self)  92 LOAD_ATTR(group)  112 LOAD_ATTR(rmdir + NULL|self)
      132 CALL(0)  140 POP_TOP  142 LOAD_CONST(None)  144 RETURN_VALUE
 44   if self.group:
      146 LOAD_CONST(None)  148 RETURN_VALUE
```
