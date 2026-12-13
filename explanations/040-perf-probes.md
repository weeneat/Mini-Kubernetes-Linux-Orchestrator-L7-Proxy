# 040 — Bound readiness checks with concurrent deadlines

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `b3e3517`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/040-perf-probes.md`.

- `minikube_py/agent/health.py` at blob `3bb954e5c9bca78637893022b97f3851e564791e`
- `minikube_py/agent/node.py` at blob `110b544d21cbfa7f5f91b3eca1642f5440bdb16e`
- `test_health.py` at blob `e3efa98fb734b6e9eff8be294e18d77a8d41f859`

`python3 -m unittest -v test_cluster test_health test_drain` passed nine checks. A simulated batch with nine stalls and one ready replica averaged 251.05 ms.

The deliberately stalled peers impose a 250 ms deadline floor.
Mean 251.0455 ms minus 250 ms gives 1.0455 ms overhead, or 0.418%.
The best observed batch below is a second empirical comparison. Waiting
overlaps, whereas setup work, coroutine memory and sockets scale with slot
count. The test includes loop creation, cancellation and cleanup. It
excludes actual TCP waits and sequential process termination.

[Step-by-step explanation](040-explain-probes.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 1 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 1 -s 'from test_health import HealthTest; test=HealthTest()' 'test.test_concurrent_deadlines()'
```

Batch times in ns were 251240775, 251132898, 250999513, 250924802, 250947483, 251034547, 251031059, 251025018, 251073536.

- Mean = 2,259,409,631 / 9 = **251,045,514.56 ns/op**.
- Idealized local target = fastest batch / 1 = **250,924,802.00 ns/op**.
  Gap = 120,712.56 ns/op or 0.05%.
- Practical target = third fastest batch / 1 = **250,999,513.00 ns/op**.
  Gap = 46,001.56 ns/op or 0.02%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/agent/health.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import asyncio
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(asyncio)  8 STORE_NAME(asyncio)
  2   import time
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(time)  16 STORE_NAME(time)
  5   async def probe(replica):
      18 LOAD_CONST(probe)  20 MAKE_FUNCTION  22 STORE_NAME(probe)
 22   async def unhealthy(workers, records):
      24 LOAD_CONST(unhealthy)  26 MAKE_FUNCTION  28 STORE_NAME(unhealthy)
 27   class Health:
      30 LOAD_BUILD_CLASS  32 PUSH_NULL  34 LOAD_CONST(Health)  36 MAKE_FUNCTION  38 LOAD_CONST('Health')
      40 CALL(2)  48 STORE_NAME(Health)  50 LOAD_CONST(None)  52 RETURN_VALUE
```

#### `probe`

```text
  5   async def probe(replica):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
  6   if replica.port is None:
      6 LOAD_FAST_BORROW(replica)  8 LOAD_ATTR(port)  28 POP_JUMP_IF_NOT_NONE(to 38)
      32 NOT_TAKEN
  7   return False, False
      34 LOAD_CONST((False, False))  36 RETURN_VALUE
  8   reader, writer = await asyncio.open_connection("127.0.0.1", replica.port, limit=16384)
      38 LOAD_GLOBAL(asyncio)  48 LOAD_ATTR(open_connection)  68 PUSH_NULL  70 LOAD_CONST('127.0.0.1')
      72 LOAD_FAST_BORROW(replica)  74 LOAD_ATTR(port)  94 LOAD_CONST(16384)  96 LOAD_CONST(('limit',))
      98 CALL_KW(3)  106 GET_AWAITABLE(0)  108 LOAD_CONST(None)
  8   reader, writer = await asyncio.open_connection("127.0.0.1", replica.port, limit=16384)
      110 SEND(to 120)  114 YIELD_VALUE(1)  116 RESUME(3)  118 JUMP_BACKWARD_NO_INTERRUPT(to 110)
  8   reader, writer = await asyncio.open_connection("127.0.0.1", replica.port, limit=16384)
      120 END_SEND  122 UNPACK_SEQUENCE(2)  126 STORE_FAST_STORE_FAST(reader, writer)
  9   try:
      128 NOP
 10   path = replica.spec["readiness"]
      130 LOAD_FAST_BORROW(replica)  132 LOAD_ATTR(spec)  152 LOAD_CONST('readiness')
      154 BINARY_OP([])  166 STORE_FAST(path)
 11   writer.write(f"GET {path} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n".encode())
      168 LOAD_FAST_BORROW(writer)  170 LOAD_ATTR(write + NULL|self)  190 LOAD_CONST('GET ')
      192 LOAD_FAST_BORROW(path)  194 FORMAT_SIMPLE  196 LOAD_CONST(' HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n')
      198 BUILD_STRING(3)  200 LOAD_ATTR(encode + NULL|self)  220 CALL(0)  228 CALL(1)
      236 POP_TOP
 12   await writer.drain()
      238 LOAD_FAST_BORROW(writer)  240 LOAD_ATTR(drain + NULL|self)  260 CALL(0)
      268 GET_AWAITABLE(0)  270 LOAD_CONST(None)
 12   await writer.drain()
      272 SEND(to 282)  276 YIELD_VALUE(1)  278 RESUME(3)  280 JUMP_BACKWARD_NO_INTERRUPT(to 272)
 12   await writer.drain()
      282 END_SEND  284 POP_TOP
 13   header = await reader.readuntil(b"\r\n\r\n")
      286 LOAD_FAST_BORROW(reader)  288 LOAD_ATTR(readuntil + NULL|self)  308 LOAD_CONST(b'\r\n\r\n')
      310 CALL(1)  318 GET_AWAITABLE(0)  320 LOAD_CONST(None)
 13   header = await reader.readuntil(b"\r\n\r\n")
      322 SEND(to 332)  326 YIELD_VALUE(1)  328 RESUME(3)  330 JUMP_BACKWARD_NO_INTERRUPT(to 322)
 13   header = await reader.readuntil(b"\r\n\r\n")
      332 END_SEND  334 STORE_FAST(header)
 14   protocol, code, *_ = header.partition(b"\r\n")[0].split()
      336 LOAD_FAST_BORROW(header)  338 LOAD_ATTR(partition + NULL|self)  358 LOAD_CONST(b'\r\n')
      360 CALL(1)  368 LOAD_SMALL_INT(0)  370 BINARY_OP([])  382 LOAD_ATTR(split + NULL|self)
      402 CALL(0)  410 UNPACK_EX(2)  412 STORE_FAST_STORE_FAST(protocol, code)  414 STORE_FAST(_)
 15   if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit():
      416 LOAD_FAST_BORROW(protocol)  418 LOAD_CONST((b'HTTP/1.0', b'HTTP/1.1'))
      420 CONTAINS_OP(not in)  424 POP_JUMP_IF_TRUE(to 474)  428 NOT_TAKEN  430 LOAD_FAST_BORROW(code)
      432 LOAD_ATTR(isdigit + NULL|self)  452 CALL(0)  460 TO_BOOL  468 POP_JUMP_IF_TRUE(to 510)
      472 NOT_TAKEN
 16   return False, False
      474 LOAD_CONST((False, False))
 19   writer.close()
      476 LOAD_FAST_BORROW(writer)  478 LOAD_ATTR(close + NULL|self)  498 CALL(0)
      506 POP_TOP  508 RETURN_VALUE
 17   return 200 <= int(code) < 600, 200 <= int(code) < 400
      510 LOAD_SMALL_INT(200)  512 LOAD_GLOBAL(int + NULL)  522 LOAD_FAST_BORROW(code)
      524 CALL(1)  532 SWAP(2)  534 COPY(2)  536 COMPARE_OP(<=)  540 COPY(1)  542 TO_BOOL
      550 POP_JUMP_IF_FALSE(to 566)  554 NOT_TAKEN  556 POP_TOP  558 LOAD_CONST(600)
      560 COMPARE_OP(<)  564 JUMP_FORWARD(to 570)
 17   return 200 <= int(code) < 600, 200 <= int(code) < 400
      566 SWAP(2)  568 POP_TOP
 17   return 200 <= int(code) < 600, 200 <= int(code) < 400
      570 LOAD_SMALL_INT(200)  572 LOAD_GLOBAL(int + NULL)  582 LOAD_FAST_BORROW(code)
      584 CALL(1)  592 SWAP(2)  594 COPY(2)  596 COMPARE_OP(<=)  600 COPY(1)  602 TO_BOOL
      610 POP_JUMP_IF_FALSE(to 626)  614 NOT_TAKEN  616 POP_TOP  618 LOAD_CONST(400)
      620 COMPARE_OP(<)  624 JUMP_FORWARD(to 630)
 17   return 200 <= int(code) < 600, 200 <= int(code) < 400
      626 SWAP(2)  628 POP_TOP
 17   return 200 <= int(code) < 600, 200 <= int(code) < 400
      630 BUILD_TUPLE(2)
 19   writer.close()
      632 LOAD_FAST_BORROW(writer)  634 LOAD_ATTR(close + NULL|self)  654 CALL(0)
      662 POP_TOP  664 RETURN_VALUE
  8   reader, writer = await asyncio.open_connection("127.0.0.1", replica.port, limit=16384)
      666 CLEANUP_THROW  668 EXTENDED_ARG(1)  670 JUMP_BACKWARD_NO_INTERRUPT(to 120)
 12   await writer.drain()
      672 CLEANUP_THROW  674 JUMP_BACKWARD_NO_INTERRUPT(to 282)
 13   header = await reader.readuntil(b"\r\n\r\n")
      676 CLEANUP_THROW  678 JUMP_BACKWARD_NO_INTERRUPT(to 332)
  -   (compiler-generated)
      680 PUSH_EXC_INFO
 19   writer.close()
      682 LOAD_FAST(writer)  684 LOAD_ATTR(close + NULL|self)  704 CALL(0)  712 POP_TOP
      714 RERAISE(0)
  -   (compiler-generated)
      716 COPY(3)  718 POP_EXCEPT  720 RERAISE(1)  722 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      724 RERAISE(1)
```

#### `unhealthy`

```text
  -   (compiler-generated)
      0 MAKE_CELL(records)
 22   async def unhealthy(workers, records):
      2 RETURN_GENERATOR  4 POP_TOP  6 RESUME(0)
 23   results = await asyncio.gather(*(records[k].check(w) for k, w in workers.items()))
      8 LOAD_GLOBAL(asyncio)  18 LOAD_ATTR(gather)  38 PUSH_NULL  40 LOAD_FAST_BORROW(records)
      42 BUILD_TUPLE(1)  44 LOAD_CONST(<genexpr>)  46 MAKE_FUNCTION  48 SET_FUNCTION_ATTRIBUTE(closure)
      50 LOAD_FAST_BORROW(workers)  52 LOAD_ATTR(items + NULL|self)  72 CALL(0)  80 GET_ITER
      82 CALL(0)  90 PUSH_NULL  92 CALL_FUNCTION_EX  94 GET_AWAITABLE(0)  96 LOAD_CONST(None)
 23   results = await asyncio.gather(*(records[k].check(w) for k, w in workers.items()))
      98 SEND(to 108)  102 YIELD_VALUE(1)  104 RESUME(3)  106 JUMP_BACKWARD_NO_INTERRUPT(to 98)
 23   results = await asyncio.gather(*(records[k].check(w) for k, w in workers.items()))
      108 END_SEND  110 STORE_FAST(results)
 24   return [k for k, failed in zip(workers, results) if failed]
      112 LOAD_GLOBAL(zip + NULL)  122 LOAD_FAST_BORROW_LOAD_FAST_BORROW(workers, results)
      124 CALL(2)  132 GET_ITER  134 LOAD_FAST_AND_CLEAR(k)  136 LOAD_FAST_AND_CLEAR(failed)
      138 SWAP(3)  140 BUILD_LIST(0)  142 SWAP(2)
 24   return [k for k, failed in zip(workers, results) if failed]
      144 FOR_ITER(to 182)  148 UNPACK_SEQUENCE(2)  152 STORE_FAST_STORE_FAST(k, failed)
      154 LOAD_FAST_BORROW(failed)  156 TO_BOOL  164 POP_JUMP_IF_TRUE(to 174)  168 NOT_TAKEN
      170 JUMP_BACKWARD(to 144)
 24   return [k for k, failed in zip(workers, results) if failed]
      174 LOAD_FAST_BORROW(k)  176 LIST_APPEND(2)  178 JUMP_BACKWARD(to 144)
 24   return [k for k, failed in zip(workers, results) if failed]
      182 END_FOR  184 POP_ITER  186 SWAP(3)  188 STORE_FAST(failed)  190 STORE_FAST(k)
      192 RETURN_VALUE
 23   results = await asyncio.gather(*(records[k].check(w) for k, w in workers.items()))
      194 CLEANUP_THROW  196 JUMP_BACKWARD_NO_INTERRUPT(to 108)
  -   (compiler-generated)
      198 SWAP(2)  200 POP_TOP
 24   return [k for k, failed in zip(workers, results) if failed]
      202 SWAP(3)  204 STORE_FAST(failed)  206 STORE_FAST(k)  208 RERAISE(0)
  -   (compiler-generated)
      210 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  212 RERAISE(1)
```

#### `unhealthy.<locals>.<genexpr>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 23   results = await asyncio.gather(*(records[k].check(w) for k, w in workers.items()))
      2 RETURN_GENERATOR  4 POP_TOP  6 RESUME(0)  8 LOAD_FAST(.0)
 23   results = await asyncio.gather(*(records[k].check(w) for k, w in workers.items()))
      10 FOR_ITER(to 76)  14 UNPACK_SEQUENCE(2)  18 STORE_FAST_STORE_FAST(k, w)  20 LOAD_DEREF(records)
      22 LOAD_FAST_BORROW(k)  24 BINARY_OP([])  36 LOAD_ATTR(check + NULL|self)  56 LOAD_FAST_BORROW(w)
      58 CALL(1)  66 YIELD_VALUE(0)  68 RESUME(5)  70 POP_TOP  72 JUMP_BACKWARD(to 10)
 23   results = await asyncio.gather(*(records[k].check(w) for k, w in workers.items()))
      76 END_FOR  78 POP_ITER  80 LOAD_CONST(None)  82 RETURN_VALUE
  -   (compiler-generated)
      84 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  86 RERAISE(1)
```

#### `Health`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 27   class Health:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Health')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(27)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 28   def __init__(self):
      20 LOAD_CONST(__init__)  22 MAKE_FUNCTION  24 STORE_NAME(__init__)
 33   async def check(self, replica):
      26 LOAD_CONST(check)  28 MAKE_FUNCTION  30 STORE_NAME(check)
 43   def crashed(self):
      32 LOAD_CONST(crashed)  34 MAKE_FUNCTION  36 STORE_NAME(crashed)  38 LOAD_CONST(('attempts', 'failures', 'retry_at'))
      40 STORE_NAME(__static_attributes__)  42 LOAD_FAST_BORROW(__classdict__)  44 STORE_NAME(__classdictcell__)
      46 LOAD_CONST(None)  48 RETURN_VALUE
```

#### `Health.__init__`

```text
 28   def __init__(self):
      0 RESUME(0)
 29   self.failures = 0
      2 LOAD_SMALL_INT(0)  4 LOAD_FAST_BORROW(self)  6 STORE_ATTR(failures)
 30   self.attempts = 0
      16 LOAD_SMALL_INT(0)  18 LOAD_FAST_BORROW(self)  20 STORE_ATTR(attempts)
 31   self.retry_at = 0
      30 LOAD_SMALL_INT(0)  32 LOAD_FAST_BORROW(self)  34 STORE_ATTR(retry_at)  44 LOAD_CONST(None)
      46 RETURN_VALUE
```

#### `Health.check`

```text
 33   async def check(self, replica):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 34   try:
      6 NOP
 35   live, replica.ready = await asyncio.wait_for(probe(replica), 0.25)
      8 LOAD_GLOBAL(asyncio)  18 LOAD_ATTR(wait_for)  38 PUSH_NULL  40 LOAD_GLOBAL(probe + NULL)
      50 LOAD_FAST_BORROW(replica)  52 CALL(1)  60 LOAD_CONST(0.25)  62 CALL(2)  70 GET_AWAITABLE(0)
      72 LOAD_CONST(None)
 35   live, replica.ready = await asyncio.wait_for(probe(replica), 0.25)
      74 SEND(to 84)  78 YIELD_VALUE(1)  80 RESUME(3)  82 JUMP_BACKWARD_NO_INTERRUPT(to 74)
 35   live, replica.ready = await asyncio.wait_for(probe(replica), 0.25)
      84 END_SEND  86 UNPACK_SEQUENCE(2)  90 STORE_FAST_LOAD_FAST(live, replica)  92 STORE_ATTR(ready)
 38   self.failures = 0 if live else self.failures + 1
      102 LOAD_FAST_BORROW(live)  104 TO_BOOL  112 POP_JUMP_IF_FALSE(to 122)  116 NOT_TAKEN
      118 LOAD_SMALL_INT(0)  120 JUMP_FORWARD(to 158)
 38   self.failures = 0 if live else self.failures + 1
      122 LOAD_FAST_BORROW(self)  124 LOAD_ATTR(failures)  144 LOAD_SMALL_INT(1)  146 BINARY_OP(+)
 38   self.failures = 0 if live else self.failures + 1
      158 LOAD_FAST_BORROW(self)  160 STORE_ATTR(failures)
 39   if live and time.monotonic() - replica.started >= 60:
      170 LOAD_FAST_BORROW(live)  172 TO_BOOL  180 POP_JUMP_IF_FALSE(to 286)  184 NOT_TAKEN
      186 LOAD_GLOBAL(time)  196 LOAD_ATTR(monotonic)  216 PUSH_NULL  218 CALL(0)  226 LOAD_FAST_BORROW(replica)
      228 LOAD_ATTR(started)  248 BINARY_OP(-)  260 LOAD_SMALL_INT(60)  262 COMPARE_OP(bool(>=))
      266 POP_JUMP_IF_FALSE(to 286)  270 NOT_TAKEN
 40   self.attempts = 0
      272 LOAD_SMALL_INT(0)  274 LOAD_FAST_BORROW(self)  276 STORE_ATTR(attempts)
 41   return self.failures >= 3 and time.monotonic() - replica.started >= 2
      286 LOAD_FAST_BORROW(self)  288 LOAD_ATTR(failures)  308 LOAD_SMALL_INT(3)  310 COMPARE_OP(>=)
      314 COPY(1)  316 TO_BOOL  324 POP_JUMP_IF_FALSE(to 412)  328 NOT_TAKEN  330 POP_TOP
      332 LOAD_GLOBAL(time)  342 LOAD_ATTR(monotonic)  362 PUSH_NULL  364 CALL(0)  372 LOAD_FAST_BORROW(replica)
      374 LOAD_ATTR(started)  394 BINARY_OP(-)  406 LOAD_SMALL_INT(2)  408 COMPARE_OP(>=)
 41   return self.failures >= 3 and time.monotonic() - replica.started >= 2
      412 RETURN_VALUE
 35   live, replica.ready = await asyncio.wait_for(probe(replica), 0.25)
      414 CLEANUP_THROW  416 JUMP_BACKWARD_NO_INTERRUPT(to 84)
  -   (compiler-generated)
      418 PUSH_EXC_INFO
 36   except (OSError, EOFError, ValueError, asyncio.TimeoutError, asyncio.LimitOverrunError):
      420 LOAD_GLOBAL(OSError)  430 LOAD_GLOBAL(EOFError)  440 LOAD_GLOBAL(ValueError)
      450 LOAD_GLOBAL(asyncio)  460 LOAD_ATTR(TimeoutError)  480 LOAD_GLOBAL(asyncio)
      490 LOAD_ATTR(LimitOverrunError)  510 BUILD_TUPLE(5)  512 CHECK_EXC_MATCH  514 POP_JUMP_IF_FALSE(to 542)
      518 NOT_TAKEN  520 POP_TOP
 37   live = replica.ready = False
      522 LOAD_CONST(False)  524 COPY(1)  526 STORE_FAST_LOAD_FAST(live, replica)
      528 STORE_ATTR(ready)  538 POP_EXCEPT  540 JUMP_BACKWARD_NO_INTERRUPT(to 102)
 36   except (OSError, EOFError, ValueError, asyncio.TimeoutError, asyncio.LimitOverrunError):
      542 RERAISE(0)
  -   (compiler-generated)
      544 COPY(3)  546 POP_EXCEPT  548 RERAISE(1)  550 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      552 RERAISE(1)
```

#### `Health.crashed`

```text
 43   def crashed(self):
      0 RESUME(0)
 44   self.failures = 0
      2 LOAD_SMALL_INT(0)  4 LOAD_FAST_BORROW(self)  6 STORE_ATTR(failures)
 45   self.retry_at = time.monotonic() + min(30, 2 ** self.attempts)
      16 LOAD_GLOBAL(time)  26 LOAD_ATTR(monotonic)  46 PUSH_NULL  48 CALL(0)  56 LOAD_GLOBAL(min + NULL)
      66 LOAD_SMALL_INT(30)  68 LOAD_SMALL_INT(2)  70 LOAD_FAST_BORROW(self)  72 LOAD_ATTR(attempts)
      92 BINARY_OP(**)  104 CALL(2)  112 BINARY_OP(+)  124 LOAD_FAST_BORROW(self)  126 STORE_ATTR(retry_at)
 46   self.attempts = min(self.attempts + 1, 5)
      136 LOAD_GLOBAL(min + NULL)  146 LOAD_FAST_BORROW(self)  148 LOAD_ATTR(attempts)
      168 LOAD_SMALL_INT(1)  170 BINARY_OP(+)  182 LOAD_SMALL_INT(5)  184 CALL(2)  192 LOAD_FAST_BORROW(self)
      194 STORE_ATTR(attempts)  204 LOAD_CONST(None)  206 RETURN_VALUE
```

### `minikube_py/agent/node.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import asyncio
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(asyncio)  8 STORE_NAME(asyncio)
  2   import time
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(time)  16 STORE_NAME(time)
  4   from minikube_py.agent.health import Health, unhealthy
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(('Health', 'unhealthy'))  22 IMPORT_NAME(minikube_py.agent.health)
      24 IMPORT_FROM(Health)  26 STORE_NAME(Health)  28 IMPORT_FROM(unhealthy)  30 STORE_NAME(unhealthy)
      32 POP_TOP
  5   from minikube_py.agent.replica import Replica
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(('Replica',))  38 IMPORT_NAME(minikube_py.agent.replica)
      40 IMPORT_FROM(Replica)  42 STORE_NAME(Replica)  44 POP_TOP
  6   from minikube_py.isolation.cgroup import create
      46 LOAD_SMALL_INT(0)  48 LOAD_CONST(('create',))  50 IMPORT_NAME(minikube_py.isolation.cgroup)
      52 IMPORT_FROM(create)  54 STORE_NAME(create)  56 POP_TOP
  9   class Agent:
      58 LOAD_BUILD_CLASS  60 PUSH_NULL  62 LOAD_CONST(Agent)  64 MAKE_FUNCTION  66 LOAD_CONST('Agent')
      68 CALL(2)  76 STORE_NAME(Agent)  78 LOAD_CONST(None)  80 RETURN_VALUE
```

#### `Agent`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  9   class Agent:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Agent')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(9)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 10   def __init__(self, root=None, namespaces=False):
      20 LOAD_CONST((None, False))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION  26 SET_FUNCTION_ATTRIBUTE(defaults)
      28 STORE_NAME(__init__)
 19   def launch(self, spec, bucket):
      30 LOAD_CONST(launch)  32 MAKE_FUNCTION  34 STORE_NAME(launch)
 30   def reconcile(self, services, plan):
      36 LOAD_CONST(reconcile)  38 MAKE_FUNCTION  40 STORE_NAME(reconcile)
 54   def roll(self, services, plan):
      42 LOAD_CONST(roll)  44 MAKE_FUNCTION  46 STORE_NAME(roll)
 81   def retire(self, name, worker):
      48 LOAD_CONST(retire)  50 MAKE_FUNCTION  52 STORE_NAME(retire)
 84   def drain(self, traffic):
      54 LOAD_CONST(drain)  56 MAKE_FUNCTION  58 STORE_NAME(drain)
 94   def close(self):
      60 LOAD_CONST(close)  62 MAKE_FUNCTION  64 STORE_NAME(close)  66 LOAD_CONST(('candidate', 'health', 'namespaces', 'retiring', 'roll_health', 'root', 'workers'))
      68 STORE_NAME(__static_attributes__)  70 LOAD_FAST_BORROW(__classdict__)  72 STORE_NAME(__classdictcell__)
      74 LOAD_CONST(None)  76 RETURN_VALUE
```

#### `Agent.__init__`

```text
 10   def __init__(self, root=None, namespaces=False):
      0 RESUME(0)
 11   self.namespaces = namespaces
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(namespaces, self)  4 STORE_ATTR(namespaces)
 12   self.root = root
      14 LOAD_FAST_BORROW_LOAD_FAST_BORROW(root, self)  16 STORE_ATTR(root)
 13   self.workers = {}
      26 BUILD_MAP(0)  28 LOAD_FAST_BORROW(self)  30 STORE_ATTR(workers)
 14   self.health = {}
      40 BUILD_MAP(0)  42 LOAD_FAST_BORROW(self)  44 STORE_ATTR(health)
 15   self.retiring = {}
      54 BUILD_MAP(0)  56 LOAD_FAST_BORROW(self)  58 STORE_ATTR(retiring)
 16   self.candidate = None
      68 LOAD_CONST(None)  70 LOAD_FAST_BORROW(self)  72 STORE_ATTR(candidate)
 17   self.roll_health = Health()
      82 LOAD_GLOBAL(Health + NULL)  92 CALL(0)  100 LOAD_FAST_BORROW(self)  102 STORE_ATTR(roll_health)
      112 LOAD_CONST(None)  114 RETURN_VALUE
```

#### `Agent.launch`

```text
 19   def launch(self, spec, bucket):
      0 RESUME(0)
 20   group = None
      2 LOAD_CONST(None)  4 STORE_FAST(group)
 21   if self.root:
      6 LOAD_FAST_BORROW(self)  8 LOAD_ATTR(root)  28 TO_BOOL  36 POP_JUMP_IF_FALSE(to 118)
      40 NOT_TAKEN
 22   group = create(self.root, spec["cpu_pct"], spec["mem_mb"], 32)
      42 LOAD_GLOBAL(create + NULL)  52 LOAD_FAST_BORROW(self)  54 LOAD_ATTR(root)
      74 LOAD_FAST_BORROW(spec)  76 LOAD_CONST('cpu_pct')  78 BINARY_OP([])  90 LOAD_FAST_BORROW(spec)
      92 LOAD_CONST('mem_mb')  94 BINARY_OP([])  106 LOAD_SMALL_INT(32)  108 CALL(4)
      116 STORE_FAST(group)
 23   try:
      118 NOP
 24   return Replica(spec, bucket, group, self.namespaces)
      120 LOAD_GLOBAL(Replica + NULL)  130 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, bucket)
      132 LOAD_FAST_BORROW_LOAD_FAST_BORROW(group, self)  134 LOAD_ATTR(namespaces)
      154 CALL(4)  162 RETURN_VALUE
  -   (compiler-generated)
      164 PUSH_EXC_INFO
 25   except OSError:
      166 LOAD_GLOBAL(OSError)  176 CHECK_EXC_MATCH  178 POP_JUMP_IF_FALSE(to 236)
      182 NOT_TAKEN  184 POP_TOP
 26   if group:
      186 LOAD_FAST(group)  188 TO_BOOL  196 POP_JUMP_IF_FALSE(to 234)  200 NOT_TAKEN
 27   group.rmdir()
      202 LOAD_FAST(group)  204 LOAD_ATTR(rmdir + NULL|self)  224 CALL(0)  232 POP_TOP
 28   raise
      234 RAISE_VARARGS(0)
 25   except OSError:
      236 RERAISE(0)
  -   (compiler-generated)
      238 COPY(3)  240 POP_EXCEPT  242 RERAISE(1)
```

#### `Agent.reconcile`

```text
 30   def reconcile(self, services, plan):
      0 RESUME(0)
 31   desired = {key for key, bucket in plan.items() if bucket is not None}
      2 LOAD_FAST_BORROW(plan)  4 LOAD_ATTR(items + NULL|self)  24 CALL(0)  32 GET_ITER
      34 LOAD_FAST_AND_CLEAR(key)  36 LOAD_FAST_AND_CLEAR(bucket)  38 SWAP(3)  40 BUILD_SET(0)
      42 SWAP(2)
 31   desired = {key for key, bucket in plan.items() if bucket is not None}
      44 FOR_ITER(to 74)  48 UNPACK_SEQUENCE(2)  52 STORE_FAST_STORE_FAST(key, bucket)
      54 LOAD_FAST_BORROW(bucket)  56 POP_JUMP_IF_NOT_NONE(to 66)  60 NOT_TAKEN  62 JUMP_BACKWARD(to 44)
 31   desired = {key for key, bucket in plan.items() if bucket is not None}
      66 LOAD_FAST_BORROW(key)  68 SET_ADD(2)  70 JUMP_BACKWARD(to 44)
 31   desired = {key for key, bucket in plan.items() if bucket is not None}
      74 END_FOR  76 POP_ITER  78 STORE_FAST(desired)  80 STORE_FAST(key)  82 STORE_FAST(bucket)
 32   for key, worker in list(self.workers.items()):
      84 LOAD_GLOBAL(list + NULL)  94 LOAD_FAST_BORROW(self)  96 LOAD_ATTR(workers)
      116 LOAD_ATTR(items + NULL|self)  136 CALL(0)  144 CALL(1)  152 GET_ITER
 32   for key, worker in list(self.workers.items()):
      154 FOR_ITER(to 370)  158 UNPACK_SEQUENCE(2)  162 STORE_FAST_STORE_FAST(key, worker)
 33   record = self.health[key]
      164 LOAD_FAST_BORROW(self)  166 LOAD_ATTR(health)  186 LOAD_FAST_BORROW(key)
      188 BINARY_OP([])  200 STORE_FAST(record)
 34   if worker.poll() is not None:
      202 LOAD_FAST_BORROW(worker)  204 LOAD_ATTR(poll + NULL|self)  224 CALL(0)  232 POP_JUMP_IF_NONE(to 272)
      236 NOT_TAKEN
 35   record.crashed()
      238 LOAD_FAST_BORROW(record)  240 LOAD_ATTR(crashed + NULL|self)  260 CALL(0)
      268 POP_TOP  270 JUMP_FORWARD(to 340)
 36   elif key not in desired:
      272 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, desired)  274 CONTAINS_OP(not in)
      278 POP_JUMP_IF_FALSE(to 336)  282 NOT_TAKEN
 37   self.retire(key[0], worker)
      284 LOAD_FAST_BORROW(self)  286 LOAD_ATTR(retire + NULL|self)  306 LOAD_FAST_BORROW(key)
      308 LOAD_SMALL_INT(0)  310 BINARY_OP([])  322 LOAD_FAST_BORROW(worker)  324 CALL(2)
      332 POP_TOP  334 JUMP_FORWARD(to 340)
 39   continue
      336 JUMP_BACKWARD(to 154)
 40   del self.workers[key]
      340 LOAD_FAST_BORROW(self)  342 LOAD_ATTR(workers)  362 LOAD_FAST_BORROW(key)
      364 DELETE_SUBSCR  366 JUMP_BACKWARD(to 154)
 32   for key, worker in list(self.workers.items()):
      370 END_FOR  372 POP_ITER
 41   if self.workers:
      374 LOAD_FAST_BORROW(self)  376 LOAD_ATTR(workers)  396 TO_BOOL  404 POP_JUMP_IF_FALSE(to 676)
      408 NOT_TAKEN
 42   for key in asyncio.run(unhealthy(self.workers, self.health)):
      410 LOAD_GLOBAL(asyncio)  420 LOAD_ATTR(run)  440 PUSH_NULL  442 LOAD_GLOBAL(unhealthy + NULL)
      452 LOAD_FAST_BORROW(self)  454 LOAD_ATTR(workers)  474 LOAD_FAST_BORROW(self)
      476 LOAD_ATTR(health)  496 CALL(2)  504 CALL(1)  512 GET_ITER
 42   for key in asyncio.run(unhealthy(self.workers, self.health)):
      514 FOR_ITER(to 672)  518 STORE_FAST(key)
 43   self.workers.pop(key).terminate()
      520 LOAD_FAST_BORROW(self)  522 LOAD_ATTR(workers)  542 LOAD_ATTR(pop + NULL|self)
      562 LOAD_FAST_BORROW(key)  564 CALL(1)  572 LOAD_ATTR(terminate + NULL|self)
      592 CALL(0)  600 POP_TOP
 44   self.health[key].crashed()
      602 LOAD_FAST_BORROW(self)  604 LOAD_ATTR(health)  624 LOAD_FAST_BORROW(key)
      626 BINARY_OP([])  638 LOAD_ATTR(crashed + NULL|self)  658 CALL(0)  666 POP_TOP
      668 JUMP_BACKWARD(to 514)
 42   for key in asyncio.run(unhealthy(self.workers, self.health)):
      672 END_FOR  674 POP_ITER
 45   for key in self.health.keys() - desired:
      676 LOAD_FAST_BORROW(self)  678 LOAD_ATTR(health)  698 LOAD_ATTR(keys + NULL|self)
      718 CALL(0)  726 LOAD_FAST_BORROW(desired)  728 BINARY_OP(-)  740 GET_ITER
 45   for key in self.health.keys() - desired:
      742 FOR_ITER(to 778)  746 STORE_FAST(key)
 46   del self.health[key]
      748 LOAD_FAST_BORROW(self)  750 LOAD_ATTR(health)  770 LOAD_FAST_BORROW(key)
      772 DELETE_SUBSCR  774 JUMP_BACKWARD(to 742)
 45   for key in self.health.keys() - desired:
      778 END_FOR  780 POP_ITER
 47   for key in sorted(desired - self.workers.keys()):
      782 LOAD_GLOBAL(sorted + NULL)  792 LOAD_FAST_BORROW_LOAD_FAST_BORROW(desired, self)
      794 LOAD_ATTR(workers)  814 LOAD_ATTR(keys + NULL|self)  834 CALL(0)  842 BINARY_OP(-)
      854 CALL(1)  862 GET_ITER
 47   for key in sorted(desired - self.workers.keys()):
      864 FOR_ITER(to 1122)  868 STORE_FAST(key)
 48   record = self.health.setdefault(key, Health())
      870 LOAD_FAST_BORROW(self)  872 LOAD_ATTR(health)  892 LOAD_ATTR(setdefault + NULL|self)
      912 LOAD_FAST_BORROW(key)  914 LOAD_GLOBAL(Health + NULL)  924 CALL(0)  932 CALL(2)
      940 STORE_FAST(record)
 49   if time.monotonic() >= record.retry_at:
      942 LOAD_GLOBAL(time)  952 LOAD_ATTR(monotonic)  972 PUSH_NULL  974 CALL(0)  982 LOAD_FAST_BORROW(record)
      984 LOAD_ATTR(retry_at)  1004 COMPARE_OP(bool(>=))  1008 POP_JUMP_IF_TRUE(to 1018)
      1012 NOT_TAKEN  1014 JUMP_BACKWARD(to 864)
 50   self.workers[key] = self.launch(services[key[0]], plan[key])
      1018 LOAD_FAST_BORROW(self)  1020 LOAD_ATTR(launch + NULL|self)  1040 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)
      1042 LOAD_SMALL_INT(0)  1044 BINARY_OP([])  1056 BINARY_OP([])  1068 LOAD_FAST_BORROW_LOAD_FAST_BORROW(plan, key)
      1070 BINARY_OP([])  1082 CALL(2)  1090 LOAD_FAST_BORROW(self)  1092 LOAD_ATTR(workers)
      1112 LOAD_FAST_BORROW(key)  1114 STORE_SUBSCR  1118 JUMP_BACKWARD(to 864)
 47   for key in sorted(desired - self.workers.keys()):
      1122 END_FOR  1124 POP_ITER
 52   self.roll(services, plan)
      1126 LOAD_FAST_BORROW(self)  1128 LOAD_ATTR(roll + NULL|self)  1148 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      1150 CALL(2)  1158 POP_TOP  1160 LOAD_CONST(None)  1162 RETURN_VALUE
  -   (compiler-generated)
      1164 SWAP(2)  1166 POP_TOP
 31   desired = {key for key, bucket in plan.items() if bucket is not None}
      1168 SWAP(3)  1170 STORE_FAST(bucket)  1172 STORE_FAST(key)  1174 RERAISE(0)
```

#### `Agent.roll`

```text
 54   def roll(self, services, plan):
      0 RESUME(0)
 55   if self.candidate:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(candidate)  24 TO_BOOL  32 EXTENDED_ARG(1)
      34 POP_JUMP_IF_FALSE(to 808)  38 NOT_TAKEN
 56   key, new = self.candidate
      40 LOAD_FAST_BORROW(self)  42 LOAD_ATTR(candidate)  62 UNPACK_SEQUENCE(2)  66 STORE_FAST_STORE_FAST(key, new)
 57   if new.poll() is not None:
      68 LOAD_FAST_BORROW(new)  70 LOAD_ATTR(poll + NULL|self)  90 CALL(0)  98 POP_JUMP_IF_NONE(to 160)
      102 NOT_TAKEN
 58   self.roll_health.crashed()
      104 LOAD_FAST_BORROW(self)  106 LOAD_ATTR(roll_health)  126 LOAD_ATTR(crashed + NULL|self)
      146 CALL(0)  154 POP_TOP  156 EXTENDED_ARG(1)  158 JUMP_FORWARD(to 794)
 59   elif key not in self.workers or new.spec != services[key[0]]:
      160 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, self)  162 LOAD_ATTR(workers)  182 CONTAINS_OP(not in)
      186 POP_JUMP_IF_TRUE(to 252)  190 NOT_TAKEN  192 LOAD_FAST_BORROW(new)  194 LOAD_ATTR(spec)
      214 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)  216 LOAD_SMALL_INT(0)
      218 BINARY_OP([])  230 BINARY_OP([])  242 COMPARE_OP(bool(!=))  246 POP_JUMP_IF_FALSE(to 286)
      250 NOT_TAKEN
 60   new.terminate()
      252 LOAD_FAST_BORROW(new)  254 LOAD_ATTR(terminate + NULL|self)  274 CALL(0)
      282 POP_TOP  284 JUMP_FORWARD(to 794)
 61   elif asyncio.run(self.roll_health.check(new)) or time.monotonic() - new.started > 15:
      286 LOAD_GLOBAL(asyncio)  296 LOAD_ATTR(run)  316 PUSH_NULL  318 LOAD_FAST_BORROW(self)
      320 LOAD_ATTR(roll_health)  340 LOAD_ATTR(check + NULL|self)  360 LOAD_FAST_BORROW(new)
      362 CALL(1)  370 CALL(1)  378 TO_BOOL  386 POP_JUMP_IF_TRUE(to 478)  390 NOT_TAKEN
      392 LOAD_GLOBAL(time)  402 LOAD_ATTR(monotonic)  422 PUSH_NULL  424 CALL(0)  432 LOAD_FAST_BORROW(new)
      434 LOAD_ATTR(started)  454 BINARY_OP(-)  466 LOAD_SMALL_INT(15)  468 COMPARE_OP(bool(>))
      472 POP_JUMP_IF_FALSE(to 564)  476 NOT_TAKEN
 62   new.terminate()
      478 LOAD_FAST_BORROW(new)  480 LOAD_ATTR(terminate + NULL|self)  500 CALL(0)
      508 POP_TOP
 63   self.roll_health.crashed()
      510 LOAD_FAST_BORROW(self)  512 LOAD_ATTR(roll_health)  532 LOAD_ATTR(crashed + NULL|self)
      552 CALL(0)  560 POP_TOP  562 JUMP_FORWARD(to 794)
 64   elif new.ready:
      564 LOAD_FAST_BORROW(new)  566 LOAD_ATTR(ready)  586 TO_BOOL  594 POP_JUMP_IF_FALSE(to 790)
      598 NOT_TAKEN
 65   self.retire(key[0], self.workers[key])
      600 LOAD_FAST_BORROW(self)  602 LOAD_ATTR(retire + NULL|self)  622 LOAD_FAST_BORROW(key)
      624 LOAD_SMALL_INT(0)  626 BINARY_OP([])  638 LOAD_FAST_BORROW(self)  640 LOAD_ATTR(workers)
      660 LOAD_FAST_BORROW(key)  662 BINARY_OP([])  674 CALL(2)  682 POP_TOP
 66   self.workers[key] = new
      684 LOAD_FAST_BORROW_LOAD_FAST_BORROW(new, self)  686 LOAD_ATTR(workers)  706 LOAD_FAST_BORROW(key)
      708 STORE_SUBSCR
 67   self.health[key] = Health()
      712 LOAD_GLOBAL(Health + NULL)  722 CALL(0)  730 LOAD_FAST_BORROW(self)  732 LOAD_ATTR(health)
      752 LOAD_FAST_BORROW(key)  754 STORE_SUBSCR
 68   self.roll_health = Health()
      758 LOAD_GLOBAL(Health + NULL)  768 CALL(0)  776 LOAD_FAST_BORROW(self)  778 STORE_ATTR(roll_health)
      788 JUMP_FORWARD(to 794)
 70   return
      790 LOAD_CONST(None)  792 RETURN_VALUE
 71   self.candidate = None
      794 LOAD_CONST(None)  796 LOAD_FAST_BORROW(self)  798 STORE_ATTR(candidate)
 72   if self.retiring or time.monotonic() < self.roll_health.retry_at:
      808 LOAD_FAST_BORROW(self)  810 LOAD_ATTR(retiring)  830 TO_BOOL  838 POP_JUMP_IF_TRUE(to 936)
      842 NOT_TAKEN  844 LOAD_GLOBAL(time)  854 LOAD_ATTR(monotonic)  874 PUSH_NULL
      876 CALL(0)  884 LOAD_FAST_BORROW(self)  886 LOAD_ATTR(roll_health)  906 LOAD_ATTR(retry_at)
      926 COMPARE_OP(bool(<))  930 POP_JUMP_IF_FALSE(to 940)  934 NOT_TAKEN
 73   return
      936 LOAD_CONST(None)  938 RETURN_VALUE
 74   for key, current in self.workers.items():
      940 LOAD_FAST_BORROW(self)  942 LOAD_ATTR(workers)  962 LOAD_ATTR(items + NULL|self)
      982 CALL(0)  990 GET_ITER
 74   for key, current in self.workers.items():
      992 FOR_ITER(to 1216)  996 UNPACK_SEQUENCE(2)  1000 STORE_FAST_STORE_FAST(key, current)
 75   spec = services[key[0]]
      1002 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)  1004 LOAD_SMALL_INT(0)
      1006 BINARY_OP([])  1018 BINARY_OP([])  1030 STORE_FAST(spec)
 76   current.bucket = plan[key]
      1032 LOAD_FAST_BORROW_LOAD_FAST_BORROW(plan, key)  1034 BINARY_OP([])  1046 LOAD_FAST_BORROW(current)
      1048 STORE_ATTR(bucket)
 77   if current.spec != dict(spec, replicas=current.spec["replicas"]):
      1058 LOAD_FAST_BORROW(current)  1060 LOAD_ATTR(spec)  1080 LOAD_GLOBAL(dict + NULL)
      1090 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, current)  1092 LOAD_ATTR(spec)
      1112 LOAD_CONST('replicas')  1114 BINARY_OP([])  1126 LOAD_CONST(('replicas',))
      1128 CALL_KW(2)  1136 COMPARE_OP(bool(!=))  1140 POP_JUMP_IF_TRUE(to 1150)  1144 NOT_TAKEN
      1146 JUMP_BACKWARD(to 992)
 78   self.candidate = key, self.launch(spec, plan[key])
      1150 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, self)  1152 LOAD_ATTR(launch + NULL|self)
      1172 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, plan)  1174 LOAD_FAST_BORROW(key)
      1176 BINARY_OP([])  1188 CALL(2)  1196 BUILD_TUPLE(2)  1198 LOAD_FAST_BORROW(self)
      1200 STORE_ATTR(candidate)
 79   return
      1210 POP_TOP  1212 LOAD_CONST(None)  1214 RETURN_VALUE
 74   for key, current in self.workers.items():
      1216 END_FOR  1218 POP_ITER  1220 LOAD_CONST(None)  1222 RETURN_VALUE
```

#### `Agent.retire`

```text
 81   def retire(self, name, worker):
      0 RESUME(0)
 82   self.retiring[worker.pid] = (name, worker, time.monotonic())
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(name, worker)  4 LOAD_GLOBAL(time)  14 LOAD_ATTR(monotonic)
      34 PUSH_NULL  36 CALL(0)  44 BUILD_TUPLE(3)  46 LOAD_FAST_BORROW(self)  48 LOAD_ATTR(retiring)
      68 LOAD_FAST_BORROW(worker)  70 LOAD_ATTR(pid)  90 STORE_SUBSCR  94 LOAD_CONST(None)
      96 RETURN_VALUE
```

#### `Agent.drain`

```text
 84   def drain(self, traffic):
      0 RESUME(0)
 85   for pid, (name, worker, since) in list(self.retiring.items()):
      2 LOAD_GLOBAL(list + NULL)  12 LOAD_FAST_BORROW(self)  14 LOAD_ATTR(retiring)
      34 LOAD_ATTR(items + NULL|self)  54 CALL(0)  62 CALL(1)  70 GET_ITER
 85   for pid, (name, worker, since) in list(self.retiring.items()):
      72 FOR_ITER(to 444)  76 UNPACK_SEQUENCE(2)  80 STORE_FAST(pid)  82 UNPACK_SEQUENCE(3)
      86 STORE_FAST_STORE_FAST(name, worker)  88 STORE_FAST(since)
 86   seen, held = traffic.get(name, (0, []))
      90 LOAD_FAST_BORROW(traffic)  92 LOAD_ATTR(get + NULL|self)  112 LOAD_FAST_BORROW(name)
      114 LOAD_SMALL_INT(0)  116 BUILD_LIST(0)  118 BUILD_TUPLE(2)  120 CALL(2)  128 UNPACK_SEQUENCE(2)
      132 STORE_FAST_STORE_FAST(seen, held)
 87   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      134 LOAD_FAST_LOAD_FAST(since, seen)  136 SWAP(2)  138 COPY(2)  140 COMPARE_OP(<=)
      144 COPY(1)  146 TO_BOOL  154 POP_JUMP_IF_FALSE(to 208)  158 NOT_TAKEN  160 POP_TOP
      162 LOAD_GLOBAL(time)  172 LOAD_ATTR(monotonic)  192 PUSH_NULL  194 CALL(0)  202 COMPARE_OP(<=)
      206 JUMP_FORWARD(to 212)
 87   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      208 SWAP(2)  210 POP_TOP
 87   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      212 COPY(1)  214 TO_BOOL  222 POP_JUMP_IF_FALSE(to 258)  226 NOT_TAKEN  228 POP_TOP
      230 LOAD_FAST_BORROW(worker)  232 LOAD_ATTR(port)  252 LOAD_FAST_BORROW(held)
      254 CONTAINS_OP(not in)
 87   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      258 STORE_FAST(acknowledged)
 88   if worker.poll() is None:
      260 LOAD_FAST_BORROW(worker)  262 LOAD_ATTR(poll + NULL|self)  282 CALL(0)  290 POP_JUMP_IF_NOT_NONE(to 414)
      294 NOT_TAKEN
 89   if not acknowledged and time.monotonic() - since < 9:
      296 LOAD_FAST_BORROW(acknowledged)  298 TO_BOOL  306 POP_JUMP_IF_TRUE(to 382)
      310 NOT_TAKEN  312 LOAD_GLOBAL(time)  322 LOAD_ATTR(monotonic)  342 PUSH_NULL
      344 CALL(0)  352 LOAD_FAST_BORROW(since)  354 BINARY_OP(-)  366 LOAD_SMALL_INT(9)
      368 COMPARE_OP(bool(<))  372 POP_JUMP_IF_FALSE(to 382)  376 NOT_TAKEN
 90   continue
      378 JUMP_BACKWARD(to 72)
 91   worker.terminate()
      382 LOAD_FAST_BORROW(worker)  384 LOAD_ATTR(terminate + NULL|self)  404 CALL(0)
      412 POP_TOP
 92   del self.retiring[pid]
      414 LOAD_FAST_BORROW(self)  416 LOAD_ATTR(retiring)  436 LOAD_FAST_BORROW(pid)
      438 DELETE_SUBSCR  440 JUMP_BACKWARD(to 72)
 85   for pid, (name, worker, since) in list(self.retiring.items()):
      444 END_FOR  446 POP_ITER  448 LOAD_CONST(None)  450 RETURN_VALUE
```

#### `Agent.close`

```text
 94   def close(self):
      0 RESUME(0)
 95   self.reconcile({}, {})
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(reconcile + NULL|self)  24 BUILD_MAP(0)
      26 BUILD_MAP(0)  28 CALL(2)  36 POP_TOP
 96   for _, worker, _ in self.retiring.values():
      38 LOAD_FAST_BORROW(self)  40 LOAD_ATTR(retiring)  60 LOAD_ATTR(values + NULL|self)
      80 CALL(0)  88 GET_ITER
 96   for _, worker, _ in self.retiring.values():
      90 FOR_ITER(to 138)  94 UNPACK_SEQUENCE(3)  98 STORE_FAST_STORE_FAST(_, worker)
      100 STORE_FAST(_)
 97   worker.terminate()
      102 LOAD_FAST_BORROW(worker)  104 LOAD_ATTR(terminate + NULL|self)  124 CALL(0)
      132 POP_TOP  134 JUMP_BACKWARD(to 90)
 96   for _, worker, _ in self.retiring.values():
      138 END_FOR  140 POP_ITER
 98   self.retiring.clear()
      142 LOAD_FAST_BORROW(self)  144 LOAD_ATTR(retiring)  164 LOAD_ATTR(clear + NULL|self)
      184 CALL(0)  192 POP_TOP  194 LOAD_CONST(None)  196 RETURN_VALUE
```

### `test_health.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import unittest
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(unittest)  8 STORE_NAME(unittest)
  2   from unittest.mock import patch
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(('patch',))  14 IMPORT_NAME(unittest.mock)
      16 IMPORT_FROM(patch)  18 STORE_NAME(patch)  20 POP_TOP
  3   from minikube_py.agent.health import Health
      22 LOAD_SMALL_INT(0)  24 LOAD_CONST(('Health',))  26 IMPORT_NAME(minikube_py.agent.health)
      28 IMPORT_FROM(Health)  30 STORE_NAME(Health)  32 POP_TOP
  6   class HealthTest(unittest.TestCase):
      34 LOAD_BUILD_CLASS  36 PUSH_NULL  38 LOAD_CONST(HealthTest)  40 MAKE_FUNCTION
      42 LOAD_CONST('HealthTest')  44 LOAD_NAME(unittest)  46 LOAD_ATTR(TestCase)
      66 CALL(3)  74 STORE_NAME(HealthTest)  76 LOAD_CONST(None)  78 RETURN_VALUE
```

#### `HealthTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  6   class HealthTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('HealthTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(6)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  7   @patch("minikube_py.agent.health.time.monotonic", return_value=100)
      20 LOAD_NAME(patch)  22 PUSH_NULL  24 LOAD_CONST('minikube_py.agent.health.time.monotonic')
      26 LOAD_SMALL_INT(100)  28 LOAD_CONST(('return_value',))  30 CALL_KW(2)
  8   def test_delays(self, clock):
      38 LOAD_CONST(test_delays)  40 MAKE_FUNCTION
  7   @patch("minikube_py.agent.health.time.monotonic", return_value=100)
      42 CALL(0)
  8   def test_delays(self, clock):
      50 STORE_NAME(test_delays)
 14   def test_concurrent_deadlines(self):
      52 LOAD_CONST(test_concurrent_deadlines)  54 MAKE_FUNCTION  56 STORE_NAME(test_concurrent_deadlines)
      58 LOAD_CONST(())  60 STORE_NAME(__static_attributes__)  62 LOAD_FAST_BORROW(__classdict__)
      64 STORE_NAME(__classdictcell__)  66 LOAD_CONST(None)  68 RETURN_VALUE
```

#### `HealthTest.test_delays`

```text
  7   @patch("minikube_py.agent.health.time.monotonic", return_value=100)
      0 RESUME(0)
  9   health = Health()
      2 LOAD_GLOBAL(Health + NULL)  12 CALL(0)  20 STORE_FAST(health)
 10   for delay in (1, 2, 4, 8, 16, 30, 30):
      22 LOAD_CONST((1, 2, 4, 8, 16, 30, 30))  24 GET_ITER
 10   for delay in (1, 2, 4, 8, 16, 30, 30):
      26 FOR_ITER(to 138)  30 STORE_FAST(delay)
 11   health.crashed()
      32 LOAD_FAST_BORROW(health)  34 LOAD_ATTR(crashed + NULL|self)  54 CALL(0)  62 POP_TOP
 12   self.assertEqual(health.retry_at, 100 + delay)
      64 LOAD_FAST_BORROW(self)  66 LOAD_ATTR(assertEqual + NULL|self)  86 LOAD_FAST_BORROW(health)
      88 LOAD_ATTR(retry_at)  108 LOAD_SMALL_INT(100)  110 LOAD_FAST_BORROW(delay)
      112 BINARY_OP(+)  124 CALL(2)  132 POP_TOP  134 JUMP_BACKWARD(to 26)
 10   for delay in (1, 2, 4, 8, 16, 30, 30):
      138 END_FOR  140 POP_ITER  142 LOAD_CONST(None)  144 RETURN_VALUE
```

#### `HealthTest.test_concurrent_deadlines`

```text
  -   (compiler-generated)
      0 MAKE_CELL(asyncio)
 14   def test_concurrent_deadlines(self):
      2 RESUME(0)
 15   import asyncio
      4 LOAD_SMALL_INT(0)  6 LOAD_CONST(None)  8 IMPORT_NAME(asyncio)  10 STORE_DEREF(asyncio)
 16   import time
      12 LOAD_SMALL_INT(0)  14 LOAD_CONST(None)  16 IMPORT_NAME(time)  18 STORE_FAST(time)
 17   from types import SimpleNamespace
      20 LOAD_SMALL_INT(0)  22 LOAD_CONST(('SimpleNamespace',))  24 IMPORT_NAME(types)
      26 IMPORT_FROM(SimpleNamespace)  28 STORE_FAST(SimpleNamespace)  30 POP_TOP
 18   from minikube_py.agent.health import unhealthy
      32 LOAD_SMALL_INT(0)  34 LOAD_CONST(('unhealthy',))  36 IMPORT_NAME(minikube_py.agent.health)
      38 IMPORT_FROM(unhealthy)  40 STORE_FAST(unhealthy)  42 POP_TOP
 20   async def stalled(replica):
      44 LOAD_FAST_BORROW(asyncio)  46 BUILD_TUPLE(1)  48 LOAD_CONST(stalled)  50 MAKE_FUNCTION
      52 SET_FUNCTION_ATTRIBUTE(closure)  54 STORE_FAST(stalled)
 25   workers = {i: SimpleNamespace(port=i, started=0) for i in range(10)}
      56 LOAD_GLOBAL(range + NULL)  66 LOAD_SMALL_INT(10)  68 CALL(1)  76 GET_ITER  78 LOAD_FAST_AND_CLEAR(i)
      80 SWAP(2)  82 BUILD_MAP(0)  84 SWAP(2)
 25   workers = {i: SimpleNamespace(port=i, started=0) for i in range(10)}
      86 FOR_ITER(to 116)  90 STORE_FAST_LOAD_FAST(i, i)  92 LOAD_FAST_BORROW(SimpleNamespace)
      94 PUSH_NULL  96 LOAD_FAST_BORROW(i)  98 LOAD_SMALL_INT(0)  100 LOAD_CONST(('port', 'started'))
      102 CALL_KW(2)  110 MAP_ADD(2)  112 JUMP_BACKWARD(to 86)
 25   workers = {i: SimpleNamespace(port=i, started=0) for i in range(10)}
      116 END_FOR  118 POP_ITER  120 STORE_FAST(workers)  122 STORE_FAST(i)
 26   records = {i: Health() for i in workers}
      124 LOAD_FAST_BORROW(workers)  126 GET_ITER  128 LOAD_FAST_AND_CLEAR(i)  130 SWAP(2)
      132 BUILD_MAP(0)  134 SWAP(2)
 26   records = {i: Health() for i in workers}
      136 FOR_ITER(to 166)  140 STORE_FAST_LOAD_FAST(i, i)  142 LOAD_GLOBAL(Health + NULL)
      152 CALL(0)  160 MAP_ADD(2)  162 JUMP_BACKWARD(to 136)
 26   records = {i: Health() for i in workers}
      166 END_FOR  168 POP_ITER  170 STORE_FAST(records)  172 STORE_FAST(i)
 27   with patch("minikube_py.agent.health.probe", stalled):
      174 LOAD_GLOBAL(patch + NULL)  184 LOAD_CONST('minikube_py.agent.health.probe')
      186 LOAD_FAST_BORROW(stalled)  188 CALL(2)  196 COPY(1)  198 LOAD_SPECIAL(__exit__)
      200 SWAP(2)  202 SWAP(3)  204 LOAD_SPECIAL(__enter__)  206 CALL(0)  214 POP_TOP
 28   start = time.monotonic()
      216 LOAD_FAST_BORROW(time)  218 LOAD_ATTR(monotonic + NULL|self)  238 CALL(0)
      246 STORE_FAST(start)
 29   asyncio.run(unhealthy(workers, records))
      248 LOAD_DEREF(asyncio)  250 LOAD_ATTR(run + NULL|self)  270 LOAD_FAST_BORROW(unhealthy)
      272 PUSH_NULL  274 LOAD_FAST_BORROW_LOAD_FAST_BORROW(workers, records)  276 CALL(2)
      284 CALL(1)  292 POP_TOP
 30   self.assertLess(time.monotonic() - start, 1.5)
      294 LOAD_FAST_BORROW(self)  296 LOAD_ATTR(assertLess + NULL|self)  316 LOAD_FAST_BORROW(time)
      318 LOAD_ATTR(monotonic + NULL|self)  338 CALL(0)  346 LOAD_FAST_BORROW(start)
      348 BINARY_OP(-)  360 LOAD_CONST(1.5)  362 CALL(2)  370 POP_TOP
 27   with patch("minikube_py.agent.health.probe", stalled):
      372 LOAD_CONST(None)  374 LOAD_CONST(None)  376 LOAD_CONST(None)  378 CALL(3)
      386 POP_TOP
 31   self.assertEqual([i for i, w in workers.items() if w.ready], [1])
      388 LOAD_FAST(self)  390 LOAD_ATTR(assertEqual + NULL|self)  410 LOAD_FAST_BORROW(workers)
      412 LOAD_ATTR(items + NULL|self)  432 CALL(0)  440 GET_ITER  442 LOAD_FAST_AND_CLEAR(i)
      444 LOAD_FAST_AND_CLEAR(w)  446 SWAP(3)  448 BUILD_LIST(0)  450 SWAP(2)
 31   self.assertEqual([i for i, w in workers.items() if w.ready], [1])
      452 FOR_ITER(to 510)  456 UNPACK_SEQUENCE(2)  460 STORE_FAST_STORE_FAST(i, w)
      462 LOAD_FAST_BORROW(w)  464 LOAD_ATTR(ready)  484 TO_BOOL  492 POP_JUMP_IF_TRUE(to 502)
      496 NOT_TAKEN  498 JUMP_BACKWARD(to 452)
 31   self.assertEqual([i for i, w in workers.items() if w.ready], [1])
      502 LOAD_FAST_BORROW(i)  504 LIST_APPEND(2)  506 JUMP_BACKWARD(to 452)
 31   self.assertEqual([i for i, w in workers.items() if w.ready], [1])
      510 END_FOR  512 POP_ITER  514 SWAP(3)  516 STORE_FAST(w)  518 STORE_FAST(i)  520 LOAD_SMALL_INT(1)
      522 BUILD_LIST(1)  524 CALL(2)  532 POP_TOP  534 LOAD_CONST(None)  536 RETURN_VALUE
  -   (compiler-generated)
      538 SWAP(2)  540 POP_TOP
 25   workers = {i: SimpleNamespace(port=i, started=0) for i in range(10)}
      542 SWAP(2)  544 STORE_FAST(i)  546 RERAISE(0)
  -   (compiler-generated)
      548 SWAP(2)  550 POP_TOP
 26   records = {i: Health() for i in workers}
      552 SWAP(2)  554 STORE_FAST(i)  556 RERAISE(0)
 27   with patch("minikube_py.agent.health.probe", stalled):
      558 PUSH_EXC_INFO  560 WITH_EXCEPT_START  562 TO_BOOL  570 POP_JUMP_IF_TRUE(to 578)
      574 NOT_TAKEN  576 RERAISE(2)
 27   with patch("minikube_py.agent.health.probe", stalled):
      578 POP_TOP  580 POP_EXCEPT  582 POP_TOP  584 POP_TOP  586 POP_TOP  588 JUMP_BACKWARD_NO_INTERRUPT(to 388)
  -   (compiler-generated)
      590 COPY(3)  592 POP_EXCEPT  594 RERAISE(1)  596 SWAP(2)  598 POP_TOP
 31   self.assertEqual([i for i, w in workers.items() if w.ready], [1])
      600 SWAP(3)  602 STORE_FAST(w)  604 STORE_FAST(i)  606 RERAISE(0)
```

#### `HealthTest.test_concurrent_deadlines.<locals>.stalled`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 20   async def stalled(replica):
      2 RETURN_GENERATOR  4 POP_TOP  6 RESUME(0)
 21   if replica.port == 1:
      8 LOAD_FAST_BORROW(replica)  10 LOAD_ATTR(port)  30 LOAD_SMALL_INT(1)  32 COMPARE_OP(bool(==))
      36 POP_JUMP_IF_FALSE(to 46)  40 NOT_TAKEN
 22   return True, True
      42 LOAD_CONST((True, True))  44 RETURN_VALUE
 23   await asyncio.sleep(10)
      46 LOAD_DEREF(asyncio)  48 LOAD_ATTR(sleep + NULL|self)  68 LOAD_SMALL_INT(10)
      70 CALL(1)  78 GET_AWAITABLE(0)  80 LOAD_CONST(None)
 23   await asyncio.sleep(10)
      82 SEND(to 92)  86 YIELD_VALUE(1)  88 RESUME(3)  90 JUMP_BACKWARD_NO_INTERRUPT(to 82)
 23   await asyncio.sleep(10)
      92 END_SEND  94 POP_TOP  96 LOAD_CONST(None)  98 RETURN_VALUE  100 CLEANUP_THROW
      102 JUMP_BACKWARD_NO_INTERRUPT(to 92)
  -   (compiler-generated)
      104 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  106 RERAISE(1)
```
