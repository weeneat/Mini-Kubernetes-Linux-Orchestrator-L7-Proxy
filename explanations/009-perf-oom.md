# 009 — Test memory enforcement with a sibling worker

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `0d69863`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/009-perf-oom.md`.

- `minikube_py/agent/process.py` at blob `820e730f8170f9754956adc50baec806bc09b497`
- `minikube_py/isolation/check.py` at blob `6ad6c0972b081048ed1e5f1f73ffee085f2ee27d`

The delegated command in the report passed 10 of 10 trials. Each confirmed one kernel OOM kill and a successful GET from the original sibling PID. Mean launch-to-reap time after warm-up was 87.60 ms.

Each sample covers fork, cgroup attachment, exec, interpreter startup,
allocation until failure, kernel termination and waitpid. The parent waits
while the child faults in pages. The 50% CPU budget can add throttling.
These times are not measurements of kernel OOM handling alone. Group creation
and the sibling check occur outside timing. The delegated service reported
84 MiB peak memory across all groups, zero swap and 790 ms total CPU.
All ten sibling checks returned PID 3240515. No proxy ran during this check.

[Step-by-step explanation](009-explain-oom.md)

### Reproduce the measurement

```sh
systemd-run --user --wait --pipe --collect --property=Delegate=yes --same-dir --property=OOMPolicy=continue python3 -m minikube_py.isolation.check
```

Batch times in nanoseconds, including one initial warm-up excluded from the calculations, were 72570494, 108765608, 71254471, 67358807, 118193577, 93158689, 72617342, 85432396, 86115057, 85477787. Each batch ran 1 operation(s).

- Mean = 788373734 / 9 = **87597081.56 ns/op**.
- Idealized target under best observed conditions = 67358807 / 1 = 67358807.00 ns/op. Gap = 20238274.56 ns/op (30.05%).
- Practical third-fastest batch = 72617342 / 1 = 72617342.00 ns/op. Gap = 14979739.56 ns/op (20.63%).

Each percentage is (mean / target − 1) × 100. Three batches reached the practical target. The idealized estimate assumes the fastest batch could be sustained. This finite run cannot establish a physical limit.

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
  6   def spawn(command, group=None):
      26 LOAD_CONST((None,))  28 LOAD_CONST(spawn)  30 MAKE_FUNCTION  32 SET_FUNCTION_ATTRIBUTE(defaults)
      34 STORE_NAME(spawn)
 28   def reap(pid):
      36 LOAD_CONST(reap)  38 MAKE_FUNCTION  40 STORE_NAME(reap)
 33   def stop(pid, grace=1.0):
      42 LOAD_CONST((1.0,))  44 LOAD_CONST(stop)  46 MAKE_FUNCTION  48 SET_FUNCTION_ATTRIBUTE(defaults)
      50 STORE_NAME(stop)  52 LOAD_CONST(None)  54 RETURN_VALUE
```

#### `spawn`

```text
  6   def spawn(command, group=None):
      0 RESUME(0)
  8   reader, writer = os.pipe()
      2 LOAD_GLOBAL(os)  12 LOAD_ATTR(pipe)  32 PUSH_NULL  34 CALL(0)  42 UNPACK_SEQUENCE(2)
      46 STORE_FAST_STORE_FAST(reader, writer)
  9   try:
      48 NOP
 10   pid = os.fork()
      50 LOAD_GLOBAL(os)  60 LOAD_ATTR(fork)  80 PUSH_NULL  82 CALL(0)  90 STORE_FAST(pid)
 15   if pid == 0:
      92 LOAD_FAST(pid)  94 LOAD_SMALL_INT(0)  96 COMPARE_OP(bool(==))  100 POP_JUMP_IF_FALSE(to 414)
      104 NOT_TAKEN
 16   try:
      106 NOP
 17   os.close(reader)
      108 LOAD_GLOBAL(os)  118 LOAD_ATTR(close)  138 PUSH_NULL  140 LOAD_FAST(reader)
      142 CALL(1)  150 POP_TOP
 18   os.dup2(writer, 1)
      152 LOAD_GLOBAL(os)  162 LOAD_ATTR(dup2)  182 PUSH_NULL  184 LOAD_FAST(writer)
      186 LOAD_SMALL_INT(1)  188 CALL(2)  196 POP_TOP
 19   if group is not None:
      198 LOAD_FAST(group)  200 POP_JUMP_IF_NONE(to 310)  204 NOT_TAKEN
 20   (group / "cgroup.procs").write_text(str(os.getpid()))
      206 LOAD_FAST(group)  208 LOAD_CONST('cgroup.procs')  210 BINARY_OP(/)  222 LOAD_ATTR(write_text + NULL|self)
      242 LOAD_GLOBAL(str + NULL)  252 LOAD_GLOBAL(os)  262 LOAD_ATTR(getpid)  282 PUSH_NULL
      284 CALL(0)  292 CALL(1)  300 CALL(1)  308 POP_TOP
 21   os.execvp(command[0], command)
      310 LOAD_GLOBAL(os)  320 LOAD_ATTR(execvp)  340 PUSH_NULL  342 LOAD_FAST(command)
      344 LOAD_SMALL_INT(0)  346 BINARY_OP([])  358 LOAD_FAST(command)  360 CALL(2)
      368 POP_TOP
 23   os._exit(127)
      370 LOAD_GLOBAL(os)  380 LOAD_ATTR(_exit)  400 PUSH_NULL  402 LOAD_SMALL_INT(127)
      404 CALL(1)  412 POP_TOP
 24   os.close(writer)
      414 LOAD_GLOBAL(os)  424 LOAD_ATTR(close)  444 PUSH_NULL  446 LOAD_FAST(writer)
      448 CALL(1)  456 POP_TOP
 25   return pid, os.fdopen(reader, "rb")
      458 LOAD_FAST(pid)  460 LOAD_GLOBAL(os)  470 LOAD_ATTR(fdopen)  490 PUSH_NULL
      492 LOAD_FAST(reader)  494 LOAD_CONST('rb')  496 CALL(2)  504 BUILD_TUPLE(2)  506 RETURN_VALUE
  -   (compiler-generated)
      508 PUSH_EXC_INFO
 11   except OSError:
      510 LOAD_GLOBAL(OSError)  520 CHECK_EXC_MATCH  522 POP_JUMP_IF_FALSE(to 620)
      526 NOT_TAKEN  528 POP_TOP
 12   os.close(reader)
      530 LOAD_GLOBAL(os)  540 LOAD_ATTR(close)  560 PUSH_NULL  562 LOAD_FAST(reader)
      564 CALL(1)  572 POP_TOP
 13   os.close(writer)
      574 LOAD_GLOBAL(os)  584 LOAD_ATTR(close)  604 PUSH_NULL  606 LOAD_FAST(writer)
      608 CALL(1)  616 POP_TOP
 14   raise
      618 RAISE_VARARGS(0)
 11   except OSError:
      620 RERAISE(0)
  -   (compiler-generated)
      622 COPY(3)  624 POP_EXCEPT  626 RERAISE(1)  628 PUSH_EXC_INFO
 23   os._exit(127)
      630 LOAD_GLOBAL(os)  640 LOAD_ATTR(_exit)  660 PUSH_NULL  662 LOAD_SMALL_INT(127)
      664 CALL(1)  672 POP_TOP  674 RERAISE(0)
  -   (compiler-generated)
      676 COPY(3)  678 POP_EXCEPT  680 RERAISE(1)
```

#### `reap`

```text
 28   def reap(pid):
      0 RESUME(0)
 29   _, status = os.waitpid(pid, 0)
      2 LOAD_GLOBAL(os)  12 LOAD_ATTR(waitpid)  32 PUSH_NULL  34 LOAD_FAST_BORROW(pid)
      36 LOAD_SMALL_INT(0)  38 CALL(2)  46 UNPACK_SEQUENCE(2)  50 STORE_FAST_STORE_FAST(_, status)
 30   return os.waitstatus_to_exitcode(status)
      52 LOAD_GLOBAL(os)  62 LOAD_ATTR(waitstatus_to_exitcode)  82 PUSH_NULL  84 LOAD_FAST_BORROW(status)
      86 CALL(1)  94 RETURN_VALUE
```

#### `stop`

```text
 33   def stop(pid, grace=1.0):
      0 RESUME(0)
 35   deadline = time.monotonic() + grace
      2 LOAD_GLOBAL(time)  12 LOAD_ATTR(monotonic)  32 PUSH_NULL  34 CALL(0)  42 LOAD_FAST_BORROW(grace)
      44 BINARY_OP(+)  56 STORE_FAST(deadline)
 36   os.kill(pid, signal.SIGTERM)
      58 LOAD_GLOBAL(os)  68 LOAD_ATTR(kill)  88 PUSH_NULL  90 LOAD_FAST_BORROW(pid)
      92 LOAD_GLOBAL(signal)  102 LOAD_ATTR(SIGTERM)  122 CALL(2)  130 POP_TOP
 37   while True:
      132 NOP
 38   exited, status = os.waitpid(pid, os.WNOHANG)
      134 LOAD_GLOBAL(os)  144 LOAD_ATTR(waitpid)  164 PUSH_NULL  166 LOAD_FAST_BORROW(pid)
      168 LOAD_GLOBAL(os)  178 LOAD_ATTR(WNOHANG)  198 CALL(2)  206 UNPACK_SEQUENCE(2)
      210 STORE_FAST_STORE_FAST(exited, status)
 39   if exited:
      212 LOAD_FAST_BORROW(exited)  214 TO_BOOL  222 POP_JUMP_IF_FALSE(to 272)  226 NOT_TAKEN
 40   return os.waitstatus_to_exitcode(status)
      228 LOAD_GLOBAL(os)  238 LOAD_ATTR(waitstatus_to_exitcode)  258 PUSH_NULL  260 LOAD_FAST_BORROW(status)
      262 CALL(1)  270 RETURN_VALUE
 41   remaining = deadline - time.monotonic()
      272 LOAD_FAST_BORROW(deadline)  274 LOAD_GLOBAL(time)  284 LOAD_ATTR(monotonic)
      304 PUSH_NULL  306 CALL(0)  314 BINARY_OP(-)  326 STORE_FAST(remaining)
 42   if remaining <= 0:
      328 LOAD_FAST_BORROW(remaining)  330 LOAD_SMALL_INT(0)  332 COMPARE_OP(bool(<=))
      336 POP_JUMP_IF_FALSE(to 438)  340 NOT_TAKEN
 43   os.kill(pid, signal.SIGKILL)
      342 LOAD_GLOBAL(os)  352 LOAD_ATTR(kill)  372 PUSH_NULL  374 LOAD_FAST_BORROW(pid)
      376 LOAD_GLOBAL(signal)  386 LOAD_ATTR(SIGKILL)  406 CALL(2)  414 POP_TOP
 44   return reap(pid)
      416 LOAD_GLOBAL(reap + NULL)  426 LOAD_FAST_BORROW(pid)  428 CALL(1)  436 RETURN_VALUE
 45   time.sleep(min(0.01, remaining))
      438 LOAD_GLOBAL(time)  448 LOAD_ATTR(sleep)  468 PUSH_NULL  470 LOAD_GLOBAL(min + NULL)
      480 LOAD_CONST(0.01)  482 LOAD_FAST_BORROW(remaining)  484 CALL(2)  492 CALL(1)
      500 POP_TOP  502 JUMP_BACKWARD(to 132)
```

### `minikube_py/isolation/check.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import select
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(select)  8 STORE_NAME(select)
  2   import signal
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(signal)  16 STORE_NAME(signal)
  3   import sys
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(sys)  24 STORE_NAME(sys)
  4   import time
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(time)  32 STORE_NAME(time)
  5   from contextlib import ExitStack
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(('ExitStack',))  38 IMPORT_NAME(contextlib)
      40 IMPORT_FROM(ExitStack)  42 STORE_NAME(ExitStack)  44 POP_TOP
  6   from http.client import HTTPConnection
      46 LOAD_SMALL_INT(0)  48 LOAD_CONST(('HTTPConnection',))  50 IMPORT_NAME(http.client)
      52 IMPORT_FROM(HTTPConnection)  54 STORE_NAME(HTTPConnection)  56 POP_TOP
  8   from minikube_py.agent.process import spawn, reap, stop
      58 LOAD_SMALL_INT(0)  60 LOAD_CONST(('spawn', 'reap', 'stop'))  62 IMPORT_NAME(minikube_py.agent.process)
      64 IMPORT_FROM(spawn)  66 STORE_NAME(spawn)  68 IMPORT_FROM(reap)  70 STORE_NAME(reap)
      72 IMPORT_FROM(stop)  74 STORE_NAME(stop)  76 POP_TOP
  9   from minikube_py.isolation.cgroup import create, delegated_root
      78 LOAD_SMALL_INT(0)  80 LOAD_CONST(('create', 'delegated_root'))  82 IMPORT_NAME(minikube_py.isolation.cgroup)
      84 IMPORT_FROM(create)  86 STORE_NAME(create)  88 IMPORT_FROM(delegated_root)
      90 STORE_NAME(delegated_root)  92 POP_TOP
 12   def check():
      94 LOAD_CONST(check)  96 MAKE_FUNCTION  98 STORE_NAME(check)
 46   if __name__ == "__main__":
      100 LOAD_NAME(__name__)  102 LOAD_CONST('__main__')  104 COMPARE_OP(bool(==))
      108 POP_JUMP_IF_FALSE(to 132)  112 NOT_TAKEN
 47   check()
      114 LOAD_NAME(check)  116 PUSH_NULL  118 CALL(0)  126 POP_TOP  128 LOAD_CONST(None)
      130 RETURN_VALUE
 46   if __name__ == "__main__":
      132 LOAD_CONST(None)  134 RETURN_VALUE
```

#### `check`

```text
 12   def check():
      0 RESUME(0)
 13   root = delegated_root()
      2 LOAD_GLOBAL(delegated_root + NULL)  12 CALL(0)  20 STORE_FAST(root)
 14   with ExitStack() as stack:
      22 LOAD_GLOBAL(ExitStack + NULL)  32 CALL(0)  40 COPY(1)  42 LOAD_SPECIAL(__exit__)
      44 SWAP(2)  46 SWAP(3)  48 LOAD_SPECIAL(__enter__)  50 CALL(0)  58 STORE_FAST(stack)
 15   healthy = create(root, 50, 64, 16)
      60 LOAD_GLOBAL(create + NULL)  70 LOAD_FAST_BORROW(root)  72 LOAD_SMALL_INT(50)
      74 LOAD_SMALL_INT(64)  76 LOAD_SMALL_INT(16)  78 CALL(4)  86 STORE_FAST(healthy)
 16   stack.callback(healthy.rmdir)
      88 LOAD_FAST_BORROW(stack)  90 LOAD_ATTR(callback + NULL|self)  110 LOAD_FAST_BORROW(healthy)
      112 LOAD_ATTR(rmdir)  132 CALL(1)  140 POP_TOP
 17   pid, output = spawn([sys.executable, "-m", "minikube_py.demo_svc.worker"], healthy)
      142 LOAD_GLOBAL(spawn + NULL)  152 LOAD_GLOBAL(sys)  162 LOAD_ATTR(executable)
      182 LOAD_CONST('-m')  184 LOAD_CONST('minikube_py.demo_svc.worker')  186 BUILD_LIST(3)
      188 LOAD_FAST_BORROW(healthy)  190 CALL(2)  198 UNPACK_SEQUENCE(2)  202 STORE_FAST_STORE_FAST(pid, output)
 18   stack.callback(stop, pid)
      204 LOAD_FAST_BORROW(stack)  206 LOAD_ATTR(callback + NULL|self)  226 LOAD_GLOBAL(stop)
      236 LOAD_FAST_BORROW(pid)  238 CALL(2)  246 POP_TOP
 19   with output:
      248 LOAD_FAST(output)  250 COPY(1)  252 LOAD_SPECIAL(__exit__)  254 SWAP(2)  256 SWAP(3)
      258 LOAD_SPECIAL(__enter__)  260 CALL(0)  268 POP_TOP
 20   if not select.select([output], [], [], 5)[0]:
      270 LOAD_GLOBAL(select)  280 LOAD_ATTR(select)  300 PUSH_NULL  302 LOAD_FAST_BORROW(output)
      304 BUILD_LIST(1)  306 BUILD_LIST(0)  308 BUILD_LIST(0)  310 LOAD_SMALL_INT(5)
      312 CALL(4)  320 LOAD_SMALL_INT(0)  322 BINARY_OP([])  334 TO_BOOL  342 POP_JUMP_IF_TRUE(to 370)
      346 NOT_TAKEN
 21   raise TimeoutError(pid)
      348 LOAD_GLOBAL(TimeoutError + NULL)  358 LOAD_FAST_BORROW(pid)  360 CALL(1)
      368 RAISE_VARARGS(1)
 22   port = int(output.readline())
      370 LOAD_GLOBAL(int + NULL)  380 LOAD_FAST_BORROW(output)  382 LOAD_ATTR(readline + NULL|self)
      402 CALL(0)  410 CALL(1)  418 STORE_FAST(port)
 19   with output:
      420 LOAD_CONST(None)  422 LOAD_CONST(None)  424 LOAD_CONST(None)  426 CALL(3)
      434 POP_TOP
 23   for trial in range(10):
      436 LOAD_GLOBAL(range + NULL)  446 LOAD_SMALL_INT(10)  448 CALL(1)  456 GET_ITER
 23   for trial in range(10):
      458 EXTENDED_ARG(1)  460 FOR_ITER(to 1210)  464 STORE_FAST(trial)
 24   group = create(root, 50, 64, 16)
      466 LOAD_GLOBAL(create + NULL)  476 LOAD_FAST_BORROW(root)  478 LOAD_SMALL_INT(50)
      480 LOAD_SMALL_INT(64)  482 LOAD_SMALL_INT(16)  484 CALL(4)  492 STORE_FAST(group)
 25   try:
      494 NOP
 26   start = time.perf_counter_ns()
      496 LOAD_GLOBAL(time)  506 LOAD_ATTR(perf_counter_ns)  526 PUSH_NULL  528 CALL(0)
      536 STORE_FAST(start)
 27   allocation = "bytearray(500 * 1024**2)"
      538 LOAD_CONST('bytearray(500 * 1024**2)')  540 STORE_FAST(allocation)
 28   victim, pipe = spawn([sys.executable, "-c", allocation], group)
      542 LOAD_GLOBAL(spawn + NULL)  552 LOAD_GLOBAL(sys)  562 LOAD_ATTR(executable)
      582 LOAD_CONST('-c')  584 LOAD_FAST_BORROW(allocation)  586 BUILD_LIST(3)  588 LOAD_FAST_BORROW(group)
      590 CALL(2)  598 UNPACK_SEQUENCE(2)  602 STORE_FAST_STORE_FAST(victim, pipe)
 29   pipe.close()
      604 LOAD_FAST_BORROW(pipe)  606 LOAD_ATTR(close + NULL|self)  626 CALL(0)  634 POP_TOP
 30   code = reap(victim)
      636 LOAD_GLOBAL(reap + NULL)  646 LOAD_FAST_BORROW(victim)  648 CALL(1)  656 STORE_FAST(code)
 31   elapsed = time.perf_counter_ns() - start
      658 LOAD_GLOBAL(time)  668 LOAD_ATTR(perf_counter_ns)  688 PUSH_NULL  690 CALL(0)
      698 LOAD_FAST_BORROW(start)  700 BINARY_OP(-)  712 STORE_FAST(elapsed)
 32   events = (group / "memory.events").read_text().splitlines()
      714 LOAD_FAST_BORROW(group)  716 LOAD_CONST('memory.events')  718 BINARY_OP(/)
      730 LOAD_ATTR(read_text + NULL|self)  750 CALL(0)  758 LOAD_ATTR(splitlines + NULL|self)
      778 CALL(0)  786 STORE_FAST(events)
 33   if code != -signal.SIGKILL or "oom_kill 1" not in events:
      788 LOAD_FAST_BORROW(code)  790 LOAD_GLOBAL(signal)  800 LOAD_ATTR(SIGKILL)
      820 UNARY_NEGATIVE  822 COMPARE_OP(bool(!=))  826 POP_JUMP_IF_TRUE(to 846)  830 NOT_TAKEN
      832 LOAD_CONST('oom_kill 1')  834 LOAD_FAST_BORROW(events)  836 CONTAINS_OP(not in)
      840 POP_JUMP_IF_FALSE(to 868)  844 NOT_TAKEN
 34   raise RuntimeError(code, events)
      846 LOAD_GLOBAL(RuntimeError + NULL)  856 LOAD_FAST_BORROW_LOAD_FAST_BORROW(code, events)
      858 CALL(2)  866 RAISE_VARARGS(1)
 35   client = HTTPConnection("127.0.0.1", port, timeout=2)
      868 LOAD_GLOBAL(HTTPConnection + NULL)  878 LOAD_CONST('127.0.0.1')  880 LOAD_FAST_CHECK(port)
      882 LOAD_SMALL_INT(2)  884 LOAD_CONST(('timeout',))  886 CALL_KW(3)  894 STORE_FAST(client)
 36   client.request("GET", "/")
      896 LOAD_FAST_BORROW(client)  898 LOAD_ATTR(request + NULL|self)  918 LOAD_CONST('GET')
      920 LOAD_CONST('/')  922 CALL(2)  930 POP_TOP
 37   with client.getresponse() as response:
      932 LOAD_FAST_BORROW(client)  934 LOAD_ATTR(getresponse + NULL|self)  954 CALL(0)
      962 COPY(1)  964 LOAD_SPECIAL(__exit__)  966 SWAP(2)  968 SWAP(3)  970 LOAD_SPECIAL(__enter__)
      972 CALL(0)  980 STORE_FAST(response)
 38   if response.status != 200 or int(response.read()) != pid:
      982 LOAD_FAST_BORROW(response)  984 LOAD_ATTR(status)  1004 LOAD_SMALL_INT(200)
      1006 COMPARE_OP(bool(!=))  1010 POP_JUMP_IF_TRUE(to 1076)  1014 NOT_TAKEN  1016 LOAD_GLOBAL(int + NULL)
      1026 LOAD_FAST_BORROW(response)  1028 LOAD_ATTR(read + NULL|self)  1048 CALL(0)
      1056 CALL(1)  1064 LOAD_FAST_BORROW(pid)  1066 COMPARE_OP(bool(!=))  1070 POP_JUMP_IF_FALSE(to 1098)
      1074 NOT_TAKEN
 39   raise RuntimeError("sibling failed")
      1076 LOAD_GLOBAL(RuntimeError + NULL)  1086 LOAD_CONST('sibling failed')  1088 CALL(1)
      1096 RAISE_VARARGS(1)
 38   if response.status != 200 or int(response.read()) != pid:
      1098 NOP
 37   with client.getresponse() as response:
      1100 LOAD_CONST(None)  1102 LOAD_CONST(None)  1104 LOAD_CONST(None)  1106 CALL(3)
      1114 POP_TOP
 40   client.close()
      1116 LOAD_FAST_BORROW(client)  1118 LOAD_ATTR(close + NULL|self)  1138 CALL(0)
      1146 POP_TOP
 41   print(victim, elapsed, pid)
      1148 LOAD_GLOBAL(print + NULL)  1158 LOAD_FAST_BORROW_LOAD_FAST_BORROW(victim, elapsed)
      1160 LOAD_FAST_BORROW(pid)  1162 CALL(3)  1170 POP_TOP
 43   group.rmdir()
      1172 LOAD_FAST_BORROW(group)  1174 LOAD_ATTR(rmdir + NULL|self)  1194 CALL(0)
      1202 POP_TOP  1204 EXTENDED_ARG(1)  1206 JUMP_BACKWARD(to 458)
 23   for trial in range(10):
      1210 END_FOR  1212 POP_ITER
 14   with ExitStack() as stack:
      1214 LOAD_CONST(None)  1216 LOAD_CONST(None)  1218 LOAD_CONST(None)  1220 CALL(3)
      1228 POP_TOP  1230 LOAD_CONST(None)  1232 RETURN_VALUE
 19   with output:
      1234 PUSH_EXC_INFO  1236 WITH_EXCEPT_START  1238 TO_BOOL  1246 POP_JUMP_IF_TRUE(to 1254)
      1250 NOT_TAKEN  1252 RERAISE(2)
 19   with output:
      1254 POP_TOP  1256 POP_EXCEPT  1258 POP_TOP  1260 POP_TOP  1262 POP_TOP  1264 EXTENDED_ARG(1)
      1266 JUMP_BACKWARD_NO_INTERRUPT(to 436)
  -   (compiler-generated)
      1268 COPY(3)  1270 POP_EXCEPT  1272 RERAISE(1)
 37   with client.getresponse() as response:
      1274 PUSH_EXC_INFO  1276 WITH_EXCEPT_START  1278 TO_BOOL  1286 POP_JUMP_IF_TRUE(to 1294)
      1290 NOT_TAKEN  1292 RERAISE(2)
 37   with client.getresponse() as response:
      1294 POP_TOP  1296 POP_EXCEPT  1298 POP_TOP  1300 POP_TOP  1302 POP_TOP  1304 JUMP_BACKWARD_NO_INTERRUPT(to 1116)
  -   (compiler-generated)
      1306 COPY(3)  1308 POP_EXCEPT  1310 RERAISE(1)  1312 PUSH_EXC_INFO
 43   group.rmdir()
      1314 LOAD_FAST(group)  1316 LOAD_ATTR(rmdir + NULL|self)  1336 CALL(0)  1344 POP_TOP
      1346 RERAISE(0)
  -   (compiler-generated)
      1348 COPY(3)  1350 POP_EXCEPT  1352 RERAISE(1)
 14   with ExitStack() as stack:
      1354 PUSH_EXC_INFO  1356 WITH_EXCEPT_START  1358 TO_BOOL  1366 POP_JUMP_IF_TRUE(to 1374)
      1370 NOT_TAKEN  1372 RERAISE(2)
 14   with ExitStack() as stack:
      1374 POP_TOP  1376 POP_EXCEPT  1378 POP_TOP  1380 POP_TOP  1382 POP_TOP  1384 LOAD_CONST(None)
      1386 RETURN_VALUE
  -   (compiler-generated)
      1388 COPY(3)  1390 POP_EXCEPT  1392 RERAISE(1)
```
