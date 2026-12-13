# 007 — Reach two workers through one listener

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `fadffa1`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/007-perf-two-workers.md`.

- `minikube_py/bench.py` at blob `cd6ff133b07b79a5d6526d4e318f04d9cd449acc`

`python3 -m minikube_py.bench` verified 920 alternating PID responses on EpollSelector while a partial request stayed open. The timed 900 reached 1,038 requests/s with zero errors. ExitStack stopped and reaped both workers.

Each timed request includes client and proxy work in the same event loop,
two loopback TCP connections and a worker in a separate process. Socket
readiness and backpressure can suspend a task. The time includes those waits
and does not isolate worker CPU. One serial client uses a fixed number of
active sockets. The expectation list scales with batch size. Kernel state can
survive close. Worker startup and shutdown are outside these intervals.
The direct worker benchmark uses a different client, so subtracting its
latency would misattribute part of the difference to proxy processing.

[Step-by-step explanation](007-explain-two-workers.md)

### Measured loopback traffic

Run `python3 -m minikube_py.bench` on the host. The first row identifies the selector and PID to port mapping. Following rows give request count and elapsed ns. Exclude the 20 warm-up GETs. Each timed batch checked 100 status codes and PIDs with one fresh connection per request.

```text
EpollSelector {3232197: 41375, 3232200: 46317}
20 20128236
100 94169839
100 93765986
100 94002614
100 103635145
100 99245870
100 101621672
100 91128512
100 93991137
100 95484971
```

Observed 900 × 10⁹ / 867045746 = **1038.01 requests/s** with no failures. Mean elapsed time was 963.38 µs/request.

- Idealized best batch gives 100 × 10⁹ / 91128512 = 1097.35 requests/s. Gap = 59.34 requests/s (5.41%).
- Practical third-fastest batch gives 100 × 10⁹ / 93991137 = 1063.93 requests/s. Gap = 25.92 requests/s (2.44%).

The ideal scenario assumes all nine batches sustain the best observed rate. This is a workload-specific estimate. The hardware limit remains unknown. At least three batches met the practical target. Percentage gaps divide target minus measured throughput by target.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/bench.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import asyncio
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(asyncio)  8 STORE_NAME(asyncio)
  2   import select
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(select)  16 STORE_NAME(select)
  3   import selectors
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(selectors)  24 STORE_NAME(selectors)
  4   import sys
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(sys)  32 STORE_NAME(sys)
  5   import time
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(time)  40 STORE_NAME(time)
  6   from contextlib import ExitStack
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(('ExitStack',))  46 IMPORT_NAME(contextlib)
      48 IMPORT_FROM(ExitStack)  50 STORE_NAME(ExitStack)  52 POP_TOP
  7   from itertools import cycle
      54 LOAD_SMALL_INT(0)  56 LOAD_CONST(('cycle',))  58 IMPORT_NAME(itertools)  60 IMPORT_FROM(cycle)
      62 STORE_NAME(cycle)  64 POP_TOP
  9   from minikube_py.agent.process import spawn, stop
      66 LOAD_SMALL_INT(0)  68 LOAD_CONST(('spawn', 'stop'))  70 IMPORT_NAME(minikube_py.agent.process)
      72 IMPORT_FROM(spawn)  74 STORE_NAME(spawn)  76 IMPORT_FROM(stop)  78 STORE_NAME(stop)
      80 POP_TOP
 10   from minikube_py.proxy.server import listen
      82 LOAD_SMALL_INT(0)  84 LOAD_CONST(('listen',))  86 IMPORT_NAME(minikube_py.proxy.server)
      88 IMPORT_FROM(listen)  90 STORE_NAME(listen)  92 POP_TOP
 13   async def exercise(workers):
      94 LOAD_CONST(exercise)  96 MAKE_FUNCTION  98 STORE_NAME(exercise)
 35   def main():
      100 LOAD_CONST(main)  102 MAKE_FUNCTION  104 STORE_NAME(main)
 49   if __name__ == "__main__":
      106 LOAD_NAME(__name__)  108 LOAD_CONST('__main__')  110 COMPARE_OP(bool(==))
      114 POP_JUMP_IF_FALSE(to 138)  118 NOT_TAKEN
 50   main()
      120 LOAD_NAME(main)  122 PUSH_NULL  124 CALL(0)  132 POP_TOP  134 LOAD_CONST(None)
      136 RETURN_VALUE
 49   if __name__ == "__main__":
      138 LOAD_CONST(None)  140 RETURN_VALUE
```

#### `exercise`

```text
 13   async def exercise(workers):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 14   choose = cycle(workers.values()).__next__
      6 LOAD_GLOBAL(cycle + NULL)  16 LOAD_FAST_BORROW(workers)  18 LOAD_ATTR(values + NULL|self)
      38 CALL(0)  46 CALL(1)  54 LOAD_ATTR(__next__)  74 STORE_FAST(choose)
 15   async with await listen(choose, timeout=10) as server:
      76 LOAD_GLOBAL(listen + NULL)  86 LOAD_FAST_BORROW(choose)  88 LOAD_SMALL_INT(10)
      90 LOAD_CONST(('timeout',))  92 CALL_KW(2)  100 GET_AWAITABLE(0)  102 LOAD_CONST(None)
 15   async with await listen(choose, timeout=10) as server:
      104 SEND(to 114)  108 YIELD_VALUE(1)  110 RESUME(3)  112 JUMP_BACKWARD_NO_INTERRUPT(to 104)
 15   async with await listen(choose, timeout=10) as server:
      114 END_SEND  116 COPY(1)  118 LOAD_SPECIAL(__aexit__)  120 SWAP(2)  122 SWAP(3)
      124 LOAD_SPECIAL(__aenter__)  126 CALL(0)  134 GET_AWAITABLE(1)  136 LOAD_CONST(None)
 15   async with await listen(choose, timeout=10) as server:
      138 SEND(to 148)  142 YIELD_VALUE(1)  144 RESUME(3)  146 JUMP_BACKWARD_NO_INTERRUPT(to 138)
 15   async with await listen(choose, timeout=10) as server:
      148 END_SEND  150 STORE_FAST(server)
 16   address = server.sockets[0].getsockname()
      152 LOAD_FAST_BORROW(server)  154 LOAD_ATTR(sockets)  174 LOAD_SMALL_INT(0)
      176 BINARY_OP([])  188 LOAD_ATTR(getsockname + NULL|self)  208 CALL(0)  216 STORE_FAST(address)
 17   _, slow = await asyncio.open_connection(*address)
      218 LOAD_GLOBAL(asyncio)  228 LOAD_ATTR(open_connection)  248 PUSH_NULL  250 LOAD_FAST_BORROW(address)
      252 PUSH_NULL  254 CALL_FUNCTION_EX  256 GET_AWAITABLE(0)  258 LOAD_CONST(None)
 17   _, slow = await asyncio.open_connection(*address)
      260 SEND(to 270)  264 YIELD_VALUE(1)  266 RESUME(3)  268 JUMP_BACKWARD_NO_INTERRUPT(to 260)
 17   _, slow = await asyncio.open_connection(*address)
      270 END_SEND  272 UNPACK_SEQUENCE(2)  276 STORE_FAST_STORE_FAST(_, slow)
 18   try:
      278 NOP
 19   slow.write(b"GET / HTTP/1.1\r\n")
      280 LOAD_FAST_BORROW(slow)  282 LOAD_ATTR(write + NULL|self)  302 LOAD_CONST(b'GET / HTTP/1.1\r\n')
      304 CALL(1)  312 POP_TOP
 20   for count in [20] + [100] * 9:
      314 LOAD_SMALL_INT(20)  316 BUILD_LIST(1)  318 LOAD_SMALL_INT(100)  320 BUILD_LIST(1)
      322 LOAD_SMALL_INT(9)  324 BINARY_OP(*)  336 BINARY_OP(+)  348 GET_ITER
 20   for count in [20] + [100] * 9:
      350 EXTENDED_ARG(1)  352 FOR_ITER(to 902)  356 STORE_FAST(count)
 21   start = time.perf_counter_ns()
      358 LOAD_GLOBAL(time)  368 LOAD_ATTR(perf_counter_ns)  388 PUSH_NULL  390 CALL(0)
      398 STORE_FAST(start)
 22   for expected in list(workers) * (count // 2):
      400 LOAD_GLOBAL(list + NULL)  410 LOAD_FAST_BORROW(workers)  412 CALL(1)  420 LOAD_FAST_BORROW(count)
      422 LOAD_SMALL_INT(2)  424 BINARY_OP(//)  436 BINARY_OP(*)  448 GET_ITER
 22   for expected in list(workers) * (count // 2):
      450 FOR_ITER(to 816)  454 STORE_FAST(expected)
 23   reader, writer = await asyncio.open_connection(*address)
      456 LOAD_GLOBAL(asyncio)  466 LOAD_ATTR(open_connection)  486 PUSH_NULL  488 LOAD_FAST_BORROW(address)
      490 PUSH_NULL  492 CALL_FUNCTION_EX  494 GET_AWAITABLE(0)  496 LOAD_CONST(None)
 23   reader, writer = await asyncio.open_connection(*address)
      498 SEND(to 508)  502 YIELD_VALUE(1)  504 RESUME(3)  506 JUMP_BACKWARD_NO_INTERRUPT(to 498)
 23   reader, writer = await asyncio.open_connection(*address)
      508 END_SEND  510 UNPACK_SEQUENCE(2)  514 STORE_FAST_STORE_FAST(reader, writer)
 24   writer.write(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
      516 LOAD_FAST_BORROW(writer)  518 LOAD_ATTR(write + NULL|self)  538 LOAD_CONST(b'GET / HTTP/1.1\r\nHost: localhost\r\n\r\n')
      540 CALL(1)  548 POP_TOP
 25   reply = await asyncio.wait_for(reader.read(), 2)
      550 LOAD_GLOBAL(asyncio)  560 LOAD_ATTR(wait_for)  580 PUSH_NULL  582 LOAD_FAST_BORROW(reader)
      584 LOAD_ATTR(read + NULL|self)  604 CALL(0)  612 LOAD_SMALL_INT(2)  614 CALL(2)
      622 GET_AWAITABLE(0)  624 LOAD_CONST(None)
 25   reply = await asyncio.wait_for(reader.read(), 2)
      626 SEND(to 636)  630 YIELD_VALUE(1)  632 RESUME(3)  634 JUMP_BACKWARD_NO_INTERRUPT(to 626)
 25   reply = await asyncio.wait_for(reader.read(), 2)
      636 END_SEND  638 STORE_FAST(reply)
 26   writer.close()
      640 LOAD_FAST_BORROW(writer)  642 LOAD_ATTR(close + NULL|self)  662 CALL(0)
      670 POP_TOP
 27   status, _, body = reply.partition(b"\r\n\r\n")
      672 LOAD_FAST_BORROW(reply)  674 LOAD_ATTR(partition + NULL|self)  694 LOAD_CONST(b'\r\n\r\n')
      696 CALL(1)  704 UNPACK_SEQUENCE(3)  708 STORE_FAST_STORE_FAST(status, _)  710 STORE_FAST(body)
 28   if not status.startswith(b"HTTP/1.0 200 ") or int(body) != expected:
      712 LOAD_FAST_BORROW(status)  714 LOAD_ATTR(startswith + NULL|self)  734 LOAD_CONST(b'HTTP/1.0 200 ')
      736 CALL(1)  744 TO_BOOL  752 POP_JUMP_IF_FALSE(to 794)  756 NOT_TAKEN  758 LOAD_GLOBAL(int + NULL)
      768 LOAD_FAST_BORROW(body)  770 CALL(1)  778 LOAD_FAST_BORROW(expected)  780 COMPARE_OP(bool(!=))
      784 POP_JUMP_IF_TRUE(to 794)  788 NOT_TAKEN  790 JUMP_BACKWARD(to 450)
 29   raise RuntimeError(reply)
      794 LOAD_GLOBAL(RuntimeError + NULL)  804 LOAD_FAST_BORROW(reply)  806 CALL(1)
      814 RAISE_VARARGS(1)
 22   for expected in list(workers) * (count // 2):
      816 END_FOR  818 POP_ITER
 30   print(count, time.perf_counter_ns() - start)
      820 LOAD_GLOBAL(print + NULL)  830 LOAD_FAST_BORROW(count)  832 LOAD_GLOBAL(time)
      842 LOAD_ATTR(perf_counter_ns)  862 PUSH_NULL  864 CALL(0)  872 LOAD_FAST_BORROW(start)
      874 BINARY_OP(-)  886 CALL(2)  894 POP_TOP  896 EXTENDED_ARG(1)  898 JUMP_BACKWARD(to 350)
 20   for count in [20] + [100] * 9:
      902 END_FOR  904 POP_ITER
 32   slow.close()
      906 LOAD_FAST_BORROW(slow)  908 LOAD_ATTR(close + NULL|self)  928 CALL(0)  936 POP_TOP
 15   async with await listen(choose, timeout=10) as server:
      938 LOAD_CONST(None)  940 LOAD_CONST(None)  942 LOAD_CONST(None)  944 CALL(3)
      952 GET_AWAITABLE(2)  954 LOAD_CONST(None)
 15   async with await listen(choose, timeout=10) as server:
      956 SEND(to 966)  960 YIELD_VALUE(1)  962 RESUME(3)  964 JUMP_BACKWARD_NO_INTERRUPT(to 956)
 15   async with await listen(choose, timeout=10) as server:
      966 END_SEND  968 POP_TOP  970 LOAD_CONST(None)  972 RETURN_VALUE  974 CLEANUP_THROW
      976 EXTENDED_ARG(1)  978 JUMP_BACKWARD_NO_INTERRUPT(to 114)  980 CLEANUP_THROW
      982 EXTENDED_ARG(1)  984 JUMP_BACKWARD_NO_INTERRUPT(to 148)
 17   _, slow = await asyncio.open_connection(*address)
      986 CLEANUP_THROW  988 EXTENDED_ARG(1)  990 JUMP_BACKWARD_NO_INTERRUPT(to 270)
 23   reader, writer = await asyncio.open_connection(*address)
      992 CLEANUP_THROW  994 JUMP_BACKWARD_NO_INTERRUPT(to 508)
 25   reply = await asyncio.wait_for(reader.read(), 2)
      996 CLEANUP_THROW  998 JUMP_BACKWARD_NO_INTERRUPT(to 636)
  -   (compiler-generated)
      1000 PUSH_EXC_INFO
 32   slow.close()
      1002 LOAD_FAST(slow)  1004 LOAD_ATTR(close + NULL|self)  1024 CALL(0)  1032 POP_TOP
      1034 RERAISE(0)
  -   (compiler-generated)
      1036 COPY(3)  1038 POP_EXCEPT  1040 RERAISE(1)
 15   async with await listen(choose, timeout=10) as server:
      1042 CLEANUP_THROW  1044 JUMP_BACKWARD_NO_INTERRUPT(to 966)  1046 PUSH_EXC_INFO
      1048 WITH_EXCEPT_START  1050 GET_AWAITABLE(2)  1052 LOAD_CONST(None)
 15   async with await listen(choose, timeout=10) as server:
      1054 SEND(to 1066)  1058 YIELD_VALUE(1)  1060 RESUME(3)  1062 JUMP_BACKWARD_NO_INTERRUPT(to 1054)
      1064 CLEANUP_THROW
 15   async with await listen(choose, timeout=10) as server:
      1066 END_SEND  1068 TO_BOOL  1076 POP_JUMP_IF_TRUE(to 1084)  1080 NOT_TAKEN  1082 RERAISE(2)
 15   async with await listen(choose, timeout=10) as server:
      1084 POP_TOP  1086 POP_EXCEPT  1088 POP_TOP  1090 POP_TOP  1092 POP_TOP  1094 LOAD_CONST(None)
      1096 RETURN_VALUE
  -   (compiler-generated)
      1098 COPY(3)  1100 POP_EXCEPT  1102 RERAISE(1)  1104 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      1106 RERAISE(1)
```

#### `main`

```text
 35   def main():
      0 RESUME(0)
 36   workers = {}
      2 BUILD_MAP(0)  4 STORE_FAST(workers)
 37   with ExitStack() as stack:
      6 LOAD_GLOBAL(ExitStack + NULL)  16 CALL(0)  24 COPY(1)  26 LOAD_SPECIAL(__exit__)
      28 SWAP(2)  30 SWAP(3)  32 LOAD_SPECIAL(__enter__)  34 CALL(0)  42 STORE_FAST(stack)
 38   for _ in range(2):
      44 LOAD_GLOBAL(range + NULL)  54 LOAD_SMALL_INT(2)  56 CALL(1)  64 GET_ITER
 38   for _ in range(2):
      66 FOR_ITER(to 372)  70 STORE_FAST(_)
 39   pid, output = spawn([sys.executable, "-m", "minikube_py.demo_svc.worker"])
      72 LOAD_GLOBAL(spawn + NULL)  82 LOAD_GLOBAL(sys)  92 LOAD_ATTR(executable)
      112 LOAD_CONST('-m')  114 LOAD_CONST('minikube_py.demo_svc.worker')  116 BUILD_LIST(3)
      118 CALL(1)  126 UNPACK_SEQUENCE(2)  130 STORE_FAST_STORE_FAST(pid, output)
 40   stack.callback(stop, pid)
      132 LOAD_FAST_BORROW(stack)  134 LOAD_ATTR(callback + NULL|self)  154 LOAD_GLOBAL(stop)
      164 LOAD_FAST_BORROW(pid)  166 CALL(2)  174 POP_TOP
 41   with output:
      176 LOAD_FAST(output)  178 COPY(1)  180 LOAD_SPECIAL(__exit__)  182 SWAP(2)  184 SWAP(3)
      186 LOAD_SPECIAL(__enter__)  188 CALL(0)  196 POP_TOP
 42   if not select.select([output], [], [], 5)[0]:
      198 LOAD_GLOBAL(select)  208 LOAD_ATTR(select)  228 PUSH_NULL  230 LOAD_FAST_BORROW(output)
      232 BUILD_LIST(1)  234 BUILD_LIST(0)  236 BUILD_LIST(0)  238 LOAD_SMALL_INT(5)
      240 CALL(4)  248 LOAD_SMALL_INT(0)  250 BINARY_OP([])  262 TO_BOOL  270 POP_JUMP_IF_TRUE(to 298)
      274 NOT_TAKEN
 43   raise TimeoutError(pid)
      276 LOAD_GLOBAL(TimeoutError + NULL)  286 LOAD_FAST_BORROW(pid)  288 CALL(1)
      296 RAISE_VARARGS(1)
 44   workers[pid] = int(output.readline())
      298 LOAD_GLOBAL(int + NULL)  308 LOAD_FAST_BORROW(output)  310 LOAD_ATTR(readline + NULL|self)
      330 CALL(0)  338 CALL(1)  346 LOAD_FAST_BORROW_LOAD_FAST_BORROW(workers, pid)
      348 STORE_SUBSCR
 41   with output:
      352 LOAD_CONST(None)  354 LOAD_CONST(None)  356 LOAD_CONST(None)  358 CALL(3)
      366 POP_TOP  368 JUMP_BACKWARD(to 66)
 38   for _ in range(2):
      372 END_FOR  374 POP_ITER
 45   print(selectors.DefaultSelector.__name__, workers)
      376 LOAD_GLOBAL(print + NULL)  386 LOAD_GLOBAL(selectors)  396 LOAD_ATTR(DefaultSelector)
      416 LOAD_ATTR(__name__)  436 LOAD_FAST_BORROW(workers)  438 CALL(2)  446 POP_TOP
 46   asyncio.run(exercise(workers))
      448 LOAD_GLOBAL(asyncio)  458 LOAD_ATTR(run)  478 PUSH_NULL  480 LOAD_GLOBAL(exercise + NULL)
      490 LOAD_FAST_BORROW(workers)  492 CALL(1)  500 CALL(1)  508 POP_TOP
 37   with ExitStack() as stack:
      510 LOAD_CONST(None)  512 LOAD_CONST(None)  514 LOAD_CONST(None)  516 CALL(3)
      524 POP_TOP  526 LOAD_CONST(None)  528 RETURN_VALUE
 41   with output:
      530 PUSH_EXC_INFO  532 WITH_EXCEPT_START  534 TO_BOOL  542 POP_JUMP_IF_TRUE(to 550)
      546 NOT_TAKEN  548 RERAISE(2)
 41   with output:
      550 POP_TOP  552 POP_EXCEPT  554 POP_TOP  556 POP_TOP  558 POP_TOP  560 JUMP_BACKWARD(to 66)
  -   (compiler-generated)
      564 COPY(3)  566 POP_EXCEPT  568 RERAISE(1)
 37   with ExitStack() as stack:
      570 PUSH_EXC_INFO  572 WITH_EXCEPT_START  574 TO_BOOL  582 POP_JUMP_IF_TRUE(to 590)
      586 NOT_TAKEN  588 RERAISE(2)
 37   with ExitStack() as stack:
      590 POP_TOP  592 POP_EXCEPT  594 POP_TOP  596 POP_TOP  598 POP_TOP  600 LOAD_CONST(None)
      602 RETURN_VALUE
  -   (compiler-generated)
      604 COPY(3)  606 POP_EXCEPT  608 RERAISE(1)
```
