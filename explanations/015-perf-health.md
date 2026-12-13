# 015 — Separate readiness from restart decisions

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `0a35947`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/015-perf-health.md`.

- `minikube_py/agent/health.py` at blob `8a7105fa0fe063100d84f8a4154cf44242645bf3`
- `test_health.py` at blob `e69b59d3be50b224e30a0410d0ff3a2868fd343d`

`python3 -m unittest -v test_health` passed all seven delay checks. Simulated HTTP 200, 503 and three timeouts produced ready, unready and replace respectively. Computing a capped retry averaged 390 ns.

The timing repeats crashed on a single Health record. Nearly every call
is at the cap. Clock reads, bounded exponentiation and assignments require
constant space and work. A deadline calculation never sleeps. End-to-end
recovery includes detection, backoff, process startup and the next probe.
The simulated replies used a patched HTTPConnection on a slot older than
two seconds. Actual network delays were excluded.

[Step-by-step explanation](015-explain-health.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 100,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 100000 -s 'from minikube_py.agent.health import Health; h=Health()' 'h.crashed()'
```

Batch times in ns were 49112579, 33997547, 33057487, 32612234, 32823897, 32987878, 36646320, 56805885, 42820570.

- Mean = 350,864,397 / 900,000 = **389.85 ns/op**.
- Idealized local target = fastest batch / 100,000 = **326.12 ns/op**.
  Gap = 63.73 ns/op or 19.54%.
- Practical target = third fastest batch / 100,000 = **329.88 ns/op**.
  Gap = 59.97 ns/op or 18.18%.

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
  1   import time
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(time)  8 STORE_NAME(time)
  2   from http.client import HTTPConnection, HTTPException
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(('HTTPConnection', 'HTTPException'))  14 IMPORT_NAME(http.client)
      16 IMPORT_FROM(HTTPConnection)  18 STORE_NAME(HTTPConnection)  20 IMPORT_FROM(HTTPException)
      22 STORE_NAME(HTTPException)  24 POP_TOP
  5   def probe(replica):
      26 LOAD_CONST(probe)  28 MAKE_FUNCTION  30 STORE_NAME(probe)
 19   class Health:
      32 LOAD_BUILD_CLASS  34 PUSH_NULL  36 LOAD_CONST(Health)  38 MAKE_FUNCTION  40 LOAD_CONST('Health')
      42 CALL(2)  50 STORE_NAME(Health)  52 LOAD_CONST(None)  54 RETURN_VALUE
```

#### `probe`

```text
  5   def probe(replica):
      0 RESUME(0)
  6   if replica.port is None:
      2 LOAD_FAST_BORROW(replica)  4 LOAD_ATTR(port)  24 POP_JUMP_IF_NOT_NONE(to 34)
      28 NOT_TAKEN
  7   return False, False
      30 LOAD_CONST((False, False))  32 RETURN_VALUE
  8   client = HTTPConnection("127.0.0.1", replica.port, timeout=0.25)
      34 LOAD_GLOBAL(HTTPConnection + NULL)  44 LOAD_CONST('127.0.0.1')  46 LOAD_FAST_BORROW(replica)
      48 LOAD_ATTR(port)  68 LOAD_CONST(0.25)  70 LOAD_CONST(('timeout',))  72 CALL_KW(3)
      80 STORE_FAST(client)
  9   try:
      82 NOP
 10   client.request("GET", replica.spec["readiness"])
      84 LOAD_FAST_BORROW(client)  86 LOAD_ATTR(request + NULL|self)  106 LOAD_CONST('GET')
      108 LOAD_FAST_BORROW(replica)  110 LOAD_ATTR(spec)  130 LOAD_CONST('readiness')
      132 BINARY_OP([])  144 CALL(2)  152 POP_TOP
 11   with client.getresponse() as reply:
      154 LOAD_FAST_BORROW(client)  156 LOAD_ATTR(getresponse + NULL|self)  176 CALL(0)
      184 COPY(1)  186 LOAD_SPECIAL(__exit__)  188 SWAP(2)  190 SWAP(3)  192 LOAD_SPECIAL(__enter__)
      194 CALL(0)  202 STORE_FAST(reply)
 12   return True, 200 <= reply.status < 400
      204 LOAD_CONST(True)  206 LOAD_SMALL_INT(200)  208 LOAD_FAST_BORROW(reply)  210 LOAD_ATTR(status)
      230 SWAP(2)  232 COPY(2)  234 COMPARE_OP(<=)  238 COPY(1)  240 TO_BOOL  248 POP_JUMP_IF_FALSE(to 264)
      252 NOT_TAKEN  254 POP_TOP  256 LOAD_CONST(400)  258 COMPARE_OP(<)  262 JUMP_FORWARD(to 268)
 12   return True, 200 <= reply.status < 400
      264 SWAP(2)  266 POP_TOP
 12   return True, 200 <= reply.status < 400
      268 BUILD_TUPLE(2)
 11   with client.getresponse() as reply:
      270 SWAP(3)  272 SWAP(2)  274 LOAD_CONST(None)  276 LOAD_CONST(None)  278 LOAD_CONST(None)
      280 CALL(3)  288 POP_TOP
 16   client.close()
      290 LOAD_FAST_BORROW(client)  292 LOAD_ATTR(close + NULL|self)  312 CALL(0)
      320 POP_TOP  322 RETURN_VALUE
 11   with client.getresponse() as reply:
      324 PUSH_EXC_INFO  326 WITH_EXCEPT_START  328 TO_BOOL  336 POP_JUMP_IF_TRUE(to 344)
      340 NOT_TAKEN  342 RERAISE(2)
 11   with client.getresponse() as reply:
      344 POP_TOP  346 POP_EXCEPT  348 POP_TOP  350 POP_TOP  352 POP_TOP  354 JUMP_FORWARD(to 444)
  -   (compiler-generated)
      356 COPY(3)  358 POP_EXCEPT  360 RERAISE(1)  362 PUSH_EXC_INFO
 13   except (OSError, HTTPException):
      364 LOAD_GLOBAL(OSError)  374 LOAD_GLOBAL(HTTPException)  384 BUILD_TUPLE(2)
      386 CHECK_EXC_MATCH  388 POP_JUMP_IF_FALSE(to 436)  392 NOT_TAKEN  394 POP_TOP
 14   return False, False
      396 LOAD_CONST((False, False))  398 SWAP(2)  400 POP_EXCEPT
 16   client.close()
      402 LOAD_FAST(client)  404 LOAD_ATTR(close + NULL|self)  424 CALL(0)  432 POP_TOP
      434 RETURN_VALUE
 13   except (OSError, HTTPException):
      436 RERAISE(0)
  -   (compiler-generated)
      438 COPY(3)  440 POP_EXCEPT  442 RERAISE(1)
 11   with client.getresponse() as reply:
      444 NOP
 16   client.close()
      446 LOAD_FAST(client)  448 LOAD_ATTR(close + NULL|self)  468 CALL(0)  476 POP_TOP
      478 LOAD_CONST(None)  480 RETURN_VALUE
  -   (compiler-generated)
      482 PUSH_EXC_INFO
 16   client.close()
      484 LOAD_FAST(client)  486 LOAD_ATTR(close + NULL|self)  506 CALL(0)  514 POP_TOP
      516 RERAISE(0)
  -   (compiler-generated)
      518 COPY(3)  520 POP_EXCEPT  522 RERAISE(1)
```

#### `Health`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 19   class Health:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Health')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(19)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 20   def __init__(self):
      20 LOAD_CONST(__init__)  22 MAKE_FUNCTION  24 STORE_NAME(__init__)
 25   def check(self, replica):
      26 LOAD_CONST(check)  28 MAKE_FUNCTION  30 STORE_NAME(check)
 32   def crashed(self):
      32 LOAD_CONST(crashed)  34 MAKE_FUNCTION  36 STORE_NAME(crashed)  38 LOAD_CONST(('attempts', 'failures', 'retry_at'))
      40 STORE_NAME(__static_attributes__)  42 LOAD_FAST_BORROW(__classdict__)  44 STORE_NAME(__classdictcell__)
      46 LOAD_CONST(None)  48 RETURN_VALUE
```

#### `Health.__init__`

```text
 20   def __init__(self):
      0 RESUME(0)
 21   self.failures = 0
      2 LOAD_SMALL_INT(0)  4 LOAD_FAST_BORROW(self)  6 STORE_ATTR(failures)
 22   self.attempts = 0
      16 LOAD_SMALL_INT(0)  18 LOAD_FAST_BORROW(self)  20 STORE_ATTR(attempts)
 23   self.retry_at = 0
      30 LOAD_SMALL_INT(0)  32 LOAD_FAST_BORROW(self)  34 STORE_ATTR(retry_at)  44 LOAD_CONST(None)
      46 RETURN_VALUE
```

#### `Health.check`

```text
 25   def check(self, replica):
      0 RESUME(0)
 26   live, replica.ready = probe(replica)
      2 LOAD_GLOBAL(probe + NULL)  12 LOAD_FAST_BORROW(replica)  14 CALL(1)  22 UNPACK_SEQUENCE(2)
      26 STORE_FAST_LOAD_FAST(live, replica)  28 STORE_ATTR(ready)
 27   self.failures = 0 if live else self.failures + 1
      38 LOAD_FAST_BORROW(live)  40 TO_BOOL  48 POP_JUMP_IF_FALSE(to 58)  52 NOT_TAKEN
      54 LOAD_SMALL_INT(0)  56 JUMP_FORWARD(to 94)
 27   self.failures = 0 if live else self.failures + 1
      58 LOAD_FAST_BORROW(self)  60 LOAD_ATTR(failures)  80 LOAD_SMALL_INT(1)  82 BINARY_OP(+)
 27   self.failures = 0 if live else self.failures + 1
      94 LOAD_FAST_BORROW(self)  96 STORE_ATTR(failures)
 28   if live and time.monotonic() - replica.started >= 60:
      106 LOAD_FAST_BORROW(live)  108 TO_BOOL  116 POP_JUMP_IF_FALSE(to 222)  120 NOT_TAKEN
      122 LOAD_GLOBAL(time)  132 LOAD_ATTR(monotonic)  152 PUSH_NULL  154 CALL(0)  162 LOAD_FAST_BORROW(replica)
      164 LOAD_ATTR(started)  184 BINARY_OP(-)  196 LOAD_SMALL_INT(60)  198 COMPARE_OP(bool(>=))
      202 POP_JUMP_IF_FALSE(to 222)  206 NOT_TAKEN
 29   self.attempts = 0
      208 LOAD_SMALL_INT(0)  210 LOAD_FAST_BORROW(self)  212 STORE_ATTR(attempts)
 30   return self.failures >= 3 and time.monotonic() - replica.started >= 2
      222 LOAD_FAST_BORROW(self)  224 LOAD_ATTR(failures)  244 LOAD_SMALL_INT(3)  246 COMPARE_OP(>=)
      250 COPY(1)  252 TO_BOOL  260 POP_JUMP_IF_FALSE(to 348)  264 NOT_TAKEN  266 POP_TOP
      268 LOAD_GLOBAL(time)  278 LOAD_ATTR(monotonic)  298 PUSH_NULL  300 CALL(0)  308 LOAD_FAST_BORROW(replica)
      310 LOAD_ATTR(started)  330 BINARY_OP(-)  342 LOAD_SMALL_INT(2)  344 COMPARE_OP(>=)
 30   return self.failures >= 3 and time.monotonic() - replica.started >= 2
      348 RETURN_VALUE
```

#### `Health.crashed`

```text
 32   def crashed(self):
      0 RESUME(0)
 33   self.failures = 0
      2 LOAD_SMALL_INT(0)  4 LOAD_FAST_BORROW(self)  6 STORE_ATTR(failures)
 34   self.retry_at = time.monotonic() + min(30, 2 ** self.attempts)
      16 LOAD_GLOBAL(time)  26 LOAD_ATTR(monotonic)  46 PUSH_NULL  48 CALL(0)  56 LOAD_GLOBAL(min + NULL)
      66 LOAD_SMALL_INT(30)  68 LOAD_SMALL_INT(2)  70 LOAD_FAST_BORROW(self)  72 LOAD_ATTR(attempts)
      92 BINARY_OP(**)  104 CALL(2)  112 BINARY_OP(+)  124 LOAD_FAST_BORROW(self)  126 STORE_ATTR(retry_at)
 35   self.attempts = min(self.attempts + 1, 5)
      136 LOAD_GLOBAL(min + NULL)  146 LOAD_FAST_BORROW(self)  148 LOAD_ATTR(attempts)
      168 LOAD_SMALL_INT(1)  170 BINARY_OP(+)  182 LOAD_SMALL_INT(5)  184 CALL(2)  192 LOAD_FAST_BORROW(self)
      194 STORE_ATTR(attempts)  204 LOAD_CONST(None)  206 RETURN_VALUE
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
      50 STORE_NAME(test_delays)  52 LOAD_CONST(())  54 STORE_NAME(__static_attributes__)
      56 LOAD_FAST_BORROW(__classdict__)  58 STORE_NAME(__classdictcell__)  60 LOAD_CONST(None)
      62 RETURN_VALUE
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
