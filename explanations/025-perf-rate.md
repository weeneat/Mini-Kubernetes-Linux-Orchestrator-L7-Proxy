# 025 — Apply a bounded token bucket per client IP

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `84f4cf4`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/025-perf-rate.md`.

- `minikube_py/proxy/limits.py` at blob `421b4e52d72dbd4055d7a4a70604e1fa721365b8`
- `minikube_py/proxy/routing.py` at blob `33b4cf28778751bafb00b14944196f14631f5221`
- `minikube_py/proxy/run.py` at blob `84af307bc9fa462a8e01b3a59ae7e680af8d3d61`
- `minikube_py/proxy/server.py` at blob `5240bfcb1dc1f8a264958b6e49512637b3ae3856`
- `test_proxy.py` at blob `1b09c24dc7dfcd0995622d978e6cf6aca18dbdc3`

`python3 -m unittest -v test_cluster test_proxy` passed five tests. At two requests/s the next token arrived at 500 ms. A repeated bucket lookup and admission decision averaged 618 ns.

The loop repeatedly checks one IP at a rate of 100. Most decisions reject
because simulated arrivals outrun refill. Expected dictionary work is
constant and storage is capped. The monotonic clock read is included.
The benchmark excludes request parsing and network delivery of a 429.

[Step-by-step explanation](025-explain-rate.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 100,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 100000 -s 'from minikube_py.proxy.limits import Buckets; b=Buckets(100)' 'b.allow("127.0.0.1")'
```

Batch times in ns were 65269893, 61860814, 61099275, 60439760, 60828327, 61648896, 60575747, 61432982, 62649532.

- Mean = 555,805,226 / 900,000 = **617.56 ns/op**.
- Idealized local target = fastest batch / 100,000 = **604.40 ns/op**.
  Gap = 13.16 ns/op or 2.18%.
- Practical target = third fastest batch / 100,000 = **608.28 ns/op**.
  Gap = 9.28 ns/op or 1.53%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/proxy/limits.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   from collections import OrderedDict
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(('OrderedDict',))  6 IMPORT_NAME(collections)
      8 IMPORT_FROM(OrderedDict)  10 STORE_NAME(OrderedDict)  12 POP_TOP
  2   from time import monotonic
      14 LOAD_SMALL_INT(0)  16 LOAD_CONST(('monotonic',))  18 IMPORT_NAME(time)  20 IMPORT_FROM(monotonic)
      22 STORE_NAME(monotonic)  24 POP_TOP
  5   class Buckets:
      26 LOAD_BUILD_CLASS  28 PUSH_NULL  30 LOAD_CONST(Buckets)  32 MAKE_FUNCTION  34 LOAD_CONST('Buckets')
      36 CALL(2)  44 STORE_NAME(Buckets)  46 LOAD_CONST(None)  48 RETURN_VALUE
```

#### `Buckets`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  5   class Buckets:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Buckets')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(5)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  6   def __init__(self, rate):
      20 LOAD_CONST(__init__)  22 MAKE_FUNCTION  24 STORE_NAME(__init__)
 10   def allow(self, client):
      26 LOAD_CONST(allow)  28 MAKE_FUNCTION  30 STORE_NAME(allow)  32 LOAD_CONST(('clients', 'rate'))
      34 STORE_NAME(__static_attributes__)  36 LOAD_FAST_BORROW(__classdict__)  38 STORE_NAME(__classdictcell__)
      40 LOAD_CONST(None)  42 RETURN_VALUE
```

#### `Buckets.__init__`

```text
  6   def __init__(self, rate):
      0 RESUME(0)
  7   self.rate = rate
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(rate, self)  4 STORE_ATTR(rate)
  8   self.clients = OrderedDict()
      14 LOAD_GLOBAL(OrderedDict + NULL)  24 CALL(0)  32 LOAD_FAST_BORROW(self)  34 STORE_ATTR(clients)
      44 LOAD_CONST(None)  46 RETURN_VALUE
```

#### `Buckets.allow`

```text
 10   def allow(self, client):
      0 RESUME(0)
 11   if not self.rate:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(rate)  24 TO_BOOL  32 POP_JUMP_IF_TRUE(to 42)
      36 NOT_TAKEN
 12   return True
      38 LOAD_CONST(True)  40 RETURN_VALUE
 13   now = monotonic()
      42 LOAD_GLOBAL(monotonic + NULL)  52 CALL(0)  60 STORE_FAST(now)
 14   tokens, last = self.clients.pop(client, (self.rate, now))
      62 LOAD_FAST_BORROW(self)  64 LOAD_ATTR(clients)  84 LOAD_ATTR(pop + NULL|self)
      104 LOAD_FAST_BORROW_LOAD_FAST_BORROW(client, self)  106 LOAD_ATTR(rate)  126 LOAD_FAST_BORROW(now)
      128 BUILD_TUPLE(2)  130 CALL(2)  138 UNPACK_SEQUENCE(2)  142 STORE_FAST_STORE_FAST(tokens, last)
 15   tokens = min(self.rate, tokens + (now - last) * self.rate)
      144 LOAD_GLOBAL(min + NULL)  154 LOAD_FAST_BORROW(self)  156 LOAD_ATTR(rate)
      176 LOAD_FAST_BORROW_LOAD_FAST_BORROW(tokens, now)  178 LOAD_FAST_BORROW(last)
      180 BINARY_OP(-)  192 LOAD_FAST_BORROW(self)  194 LOAD_ATTR(rate)  214 BINARY_OP(*)
      226 BINARY_OP(+)  238 CALL(2)  246 STORE_FAST(tokens)
 16   accepted = tokens >= 1
      248 LOAD_FAST_BORROW(tokens)  250 LOAD_SMALL_INT(1)  252 COMPARE_OP(>=)  256 STORE_FAST(accepted)
 17   if accepted:
      258 LOAD_FAST_BORROW(accepted)  260 TO_BOOL  268 POP_JUMP_IF_FALSE(to 292)  272 NOT_TAKEN
 18   tokens -= 1
      274 LOAD_FAST_BORROW(tokens)  276 LOAD_SMALL_INT(1)  278 BINARY_OP(-=)  290 STORE_FAST(tokens)
 19   self.clients[client] = tokens, now
      292 LOAD_FAST_BORROW_LOAD_FAST_BORROW(tokens, now)  294 BUILD_TUPLE(2)  296 LOAD_FAST_BORROW(self)
      298 LOAD_ATTR(clients)  318 LOAD_FAST_BORROW(client)  320 STORE_SUBSCR
 20   if len(self.clients) > 1024:
      324 LOAD_GLOBAL(len + NULL)  334 LOAD_FAST_BORROW(self)  336 LOAD_ATTR(clients)
      356 CALL(1)  364 LOAD_CONST(1024)  366 COMPARE_OP(bool(>))  370 POP_JUMP_IF_FALSE(to 432)
      374 NOT_TAKEN
 21   self.clients.popitem(last=False)
      376 LOAD_FAST_BORROW(self)  378 LOAD_ATTR(clients)  398 LOAD_ATTR(popitem + NULL|self)
      418 LOAD_CONST(False)  420 LOAD_CONST(('last',))  422 CALL_KW(1)  430 POP_TOP
 22   return accepted
      432 LOAD_FAST_BORROW(accepted)  434 RETURN_VALUE
```

### `minikube_py/proxy/routing.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   from bisect import bisect_left
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(('bisect_left',))  6 IMPORT_NAME(bisect)  8 IMPORT_FROM(bisect_left)
      10 STORE_NAME(bisect_left)  12 POP_TOP
  2   from collections import Counter
      14 LOAD_SMALL_INT(0)  16 LOAD_CONST(('Counter',))  18 IMPORT_NAME(collections)
      20 IMPORT_FROM(Counter)  22 STORE_NAME(Counter)  24 POP_TOP
  3   from hashlib import blake2b
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('blake2b',))  30 IMPORT_NAME(hashlib)  32 IMPORT_FROM(blake2b)
      34 STORE_NAME(blake2b)  36 POP_TOP
  4   from minikube_py.proxy.limits import Buckets
      38 LOAD_SMALL_INT(0)  40 LOAD_CONST(('Buckets',))  42 IMPORT_NAME(minikube_py.proxy.limits)
      44 IMPORT_FROM(Buckets)  46 STORE_NAME(Buckets)  48 POP_TOP
  7   def digest(data):
      50 LOAD_CONST(digest)  52 MAKE_FUNCTION  54 STORE_NAME(digest)
 11   class Routes:
      56 LOAD_BUILD_CLASS  58 PUSH_NULL  60 LOAD_CONST(Routes)  62 MAKE_FUNCTION  64 LOAD_CONST('Routes')
      66 CALL(2)  74 STORE_NAME(Routes)  76 LOAD_CONST(None)  78 RETURN_VALUE
```

#### `digest`

```text
  7   def digest(data):
      0 RESUME(0)
  8   return blake2b(data, digest_size=8).digest()
      2 LOAD_GLOBAL(blake2b + NULL)  12 LOAD_FAST_BORROW(data)  14 LOAD_SMALL_INT(8)
      16 LOAD_CONST(('digest_size',))  18 CALL_KW(2)  26 LOAD_ATTR(digest + NULL|self)
      46 CALL(0)  54 RETURN_VALUE
```

#### `Routes`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 11   class Routes:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Routes')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(11)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 12   def __init__(self, policy="round", rate=0):
      20 LOAD_CONST(('round', 0))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION  26 SET_FUNCTION_ATTRIBUTE(defaults)
      28 STORE_NAME(__init__)
 19   def update(self, ports):
      30 LOAD_CONST(update)  32 MAKE_FUNCTION  34 STORE_NAME(update)
 27   def choose(self, headers):
      36 LOAD_CONST(choose)  38 MAKE_FUNCTION  40 STORE_NAME(choose)
 42   def finish(self, port):
      42 LOAD_CONST(finish)  44 MAKE_FUNCTION  46 STORE_NAME(finish)  48 LOAD_CONST(('active', 'buckets', 'policy', 'ports', 'ring', 'turn'))
      50 STORE_NAME(__static_attributes__)  52 LOAD_FAST_BORROW(__classdict__)  54 STORE_NAME(__classdictcell__)
      56 LOAD_CONST(None)  58 RETURN_VALUE
```

#### `Routes.__init__`

```text
 12   def __init__(self, policy="round", rate=0):
      0 RESUME(0)
 13   self.buckets = Buckets(rate)
      2 LOAD_GLOBAL(Buckets + NULL)  12 LOAD_FAST_BORROW(rate)  14 CALL(1)  22 LOAD_FAST_BORROW(self)
      24 STORE_ATTR(buckets)
 14   self.policy = policy
      34 LOAD_FAST_BORROW_LOAD_FAST_BORROW(policy, self)  36 STORE_ATTR(policy)
 15   self.ports = []
      46 BUILD_LIST(0)  48 LOAD_FAST_BORROW(self)  50 STORE_ATTR(ports)
 16   self.active = Counter()
      60 LOAD_GLOBAL(Counter + NULL)  70 CALL(0)  78 LOAD_FAST_BORROW(self)  80 STORE_ATTR(active)
 17   self.turn = 0
      90 LOAD_SMALL_INT(0)  92 LOAD_FAST_BORROW(self)  94 STORE_ATTR(turn)  104 LOAD_CONST(None)
      106 RETURN_VALUE
```

#### `Routes.update`

```text
 19   def update(self, ports):
      0 RESUME(0)
 20   if self.ports == ports:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(ports)  24 LOAD_FAST_BORROW(ports)  26 COMPARE_OP(bool(==))
      30 POP_JUMP_IF_FALSE(to 40)  34 NOT_TAKEN
 21   return
      36 LOAD_CONST(None)  38 RETURN_VALUE
 22   self.ports = list(ports)
      40 LOAD_GLOBAL(list + NULL)  50 LOAD_FAST_BORROW(ports)  52 CALL(1)  60 LOAD_FAST_BORROW(self)
      62 STORE_ATTR(ports)
 23   if self.policy == "sticky":
      72 LOAD_FAST_BORROW(self)  74 LOAD_ATTR(policy)  94 LOAD_CONST('sticky')  96 COMPARE_OP(bool(==))
      100 POP_JUMP_IF_FALSE(to 156)  104 NOT_TAKEN
 24   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      106 LOAD_GLOBAL(sorted + NULL)  116 LOAD_CONST(<genexpr>)  118 MAKE_FUNCTION
 25   for port in ports for i in range(100))
      120 LOAD_FAST_BORROW(ports)  122 GET_ITER
 24   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      124 CALL(0)  132 CALL(1)  140 LOAD_FAST_BORROW(self)  142 STORE_ATTR(ring)  152 LOAD_CONST(None)
      154 RETURN_VALUE
 23   if self.policy == "sticky":
      156 LOAD_CONST(None)  158 RETURN_VALUE
```

#### `Routes.update.<locals>.<genexpr>`

```text
 24   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 25   for port in ports for i in range(100))
      8 FOR_ITER(to 122)  12 STORE_FAST(port)  14 LOAD_GLOBAL(range + NULL)  24 LOAD_SMALL_INT(100)
      26 CALL(1)  34 GET_ITER
 25   for port in ports for i in range(100))
      36 FOR_ITER(to 114)  40 STORE_FAST(i)
 24   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      42 LOAD_GLOBAL(digest + NULL)  52 LOAD_FAST_BORROW(port)  54 FORMAT_SIMPLE  56 LOAD_CONST('/')
      58 LOAD_FAST_BORROW(i)  60 FORMAT_SIMPLE  62 BUILD_STRING(3)  64 LOAD_ATTR(encode + NULL|self)
      84 CALL(0)  92 CALL(1)  100 LOAD_FAST_BORROW(port)  102 BUILD_TUPLE(2)  104 YIELD_VALUE(0)
      106 RESUME(5)  108 POP_TOP  110 JUMP_BACKWARD(to 36)
 25   for port in ports for i in range(100))
      114 END_FOR  116 POP_ITER
 24   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      118 JUMP_BACKWARD(to 8)
 25   for port in ports for i in range(100))
      122 END_FOR  124 POP_ITER  126 LOAD_CONST(None)  128 RETURN_VALUE
  -   (compiler-generated)
      130 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  132 RERAISE(1)
```

#### `Routes.choose`

```text
 27   def choose(self, headers):
      0 RESUME(0)
 28   if not self.ports:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(ports)  24 TO_BOOL  32 POP_JUMP_IF_TRUE(to 42)
      36 NOT_TAKEN
 29   return None
      38 LOAD_CONST(None)  40 RETURN_VALUE
 30   start = self.turn % len(self.ports)
      42 LOAD_FAST_BORROW(self)  44 LOAD_ATTR(turn)  64 LOAD_GLOBAL(len + NULL)  74 LOAD_FAST_BORROW(self)
      76 LOAD_ATTR(ports)  96 CALL(1)  104 BINARY_OP(%)  116 STORE_FAST(start)
 31   self.turn += 1
      118 LOAD_FAST_BORROW(self)  120 COPY(1)  122 LOAD_ATTR(turn)  142 LOAD_SMALL_INT(1)
      144 BINARY_OP(+=)  156 SWAP(2)  158 STORE_ATTR(turn)
 32   port = self.ports[start]
      168 LOAD_FAST_BORROW(self)  170 LOAD_ATTR(ports)  190 LOAD_FAST_BORROW(start)
      192 BINARY_OP([])  204 STORE_FAST(port)
 33   if self.policy == "least":
      206 LOAD_FAST_BORROW(self)  208 LOAD_ATTR(policy)  228 LOAD_CONST('least')  230 COMPARE_OP(bool(==))
      234 POP_JUMP_IF_FALSE(to 374)  238 NOT_TAKEN
 34   order = self.ports[start:] + self.ports[:start]
      240 LOAD_FAST_BORROW(self)  242 LOAD_ATTR(ports)  262 LOAD_FAST_BORROW(start)
      264 LOAD_CONST(None)  266 BINARY_SLICE  268 LOAD_FAST_BORROW(self)  270 LOAD_ATTR(ports)
      290 LOAD_CONST(None)  292 LOAD_FAST_BORROW(start)  294 BINARY_SLICE  296 BINARY_OP(+)
      308 STORE_FAST(order)
 35   port = min(order, key=self.active.__getitem__)
      310 LOAD_GLOBAL(min + NULL)  320 LOAD_FAST_BORROW_LOAD_FAST_BORROW(order, self)
      322 LOAD_ATTR(active)  342 LOAD_ATTR(__getitem__)  362 LOAD_CONST(('key',))
      364 CALL_KW(2)  372 STORE_FAST(port)
 36   if self.policy == "sticky" and b"x-session" in headers:
      374 LOAD_FAST_BORROW(self)  376 LOAD_ATTR(policy)  396 LOAD_CONST('sticky')
      398 COMPARE_OP(bool(==))  402 POP_JUMP_IF_FALSE(to 604)  406 NOT_TAKEN  408 LOAD_CONST(b'x-session')
      410 LOAD_FAST_BORROW(headers)  412 CONTAINS_OP(in)  416 POP_JUMP_IF_FALSE(to 604)
      420 NOT_TAKEN
 37   index = bisect_left(self.ring, (digest(headers[b"x-session"]),))
      422 LOAD_GLOBAL(bisect_left + NULL)  432 LOAD_FAST_BORROW(self)  434 LOAD_ATTR(ring)
      454 LOAD_GLOBAL(digest + NULL)  464 LOAD_FAST_BORROW(headers)  466 LOAD_CONST(b'x-session')
      468 BINARY_OP([])  480 CALL(1)  488 BUILD_TUPLE(1)  490 CALL(2)  498 STORE_FAST(index)
 38   port = self.ring[index % len(self.ring)][1]
      500 LOAD_FAST_BORROW(self)  502 LOAD_ATTR(ring)  522 LOAD_FAST_BORROW(index)
      524 LOAD_GLOBAL(len + NULL)  534 LOAD_FAST_BORROW(self)  536 LOAD_ATTR(ring)
      556 CALL(1)  564 BINARY_OP(%)  576 BINARY_OP([])  588 LOAD_SMALL_INT(1)  590 BINARY_OP([])
      602 STORE_FAST(port)
 39   self.active[port] += 1
      604 LOAD_FAST_BORROW(self)  606 LOAD_ATTR(active)  626 LOAD_FAST_BORROW(port)
      628 COPY(2)  630 COPY(2)  632 BINARY_OP([])  644 LOAD_SMALL_INT(1)  646 BINARY_OP(+=)
      658 SWAP(3)  660 SWAP(2)  662 STORE_SUBSCR
 40   return port
      666 LOAD_FAST_BORROW(port)  668 RETURN_VALUE
```

#### `Routes.finish`

```text
 42   def finish(self, port):
      0 RESUME(0)
 43   self.active[port] -= 1
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(active)  24 LOAD_FAST_BORROW(port)  26 COPY(2)
      28 COPY(2)  30 BINARY_OP([])  42 LOAD_SMALL_INT(1)  44 BINARY_OP(-=)  56 SWAP(3)
      58 SWAP(2)  60 STORE_SUBSCR
 44   if not self.active[port]:
      64 LOAD_FAST_BORROW(self)  66 LOAD_ATTR(active)  86 LOAD_FAST_BORROW(port)  88 BINARY_OP([])
      100 TO_BOOL  108 POP_JUMP_IF_TRUE(to 144)  112 NOT_TAKEN
 45   del self.active[port]
      114 LOAD_FAST_BORROW(self)  116 LOAD_ATTR(active)  136 LOAD_FAST_BORROW(port)
      138 DELETE_SUBSCR  140 LOAD_CONST(None)  142 RETURN_VALUE
 44   if not self.active[port]:
      144 LOAD_CONST(None)  146 RETURN_VALUE
```

### `minikube_py/proxy/run.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import argparse
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(argparse)  8 STORE_NAME(argparse)
  2   import asyncio
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(asyncio)  16 STORE_NAME(asyncio)
  3   import json
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(json)  24 STORE_NAME(json)
  4   import sqlite3
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(sqlite3)  32 STORE_NAME(sqlite3)
  5   import time
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(time)  40 STORE_NAME(time)
  6   from contextlib import closing
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(('closing',))  46 IMPORT_NAME(contextlib)
      48 IMPORT_FROM(closing)  50 STORE_NAME(closing)  52 POP_TOP
  7   from minikube_py.proxy.routing import Routes
      54 LOAD_SMALL_INT(0)  56 LOAD_CONST(('Routes',))  58 IMPORT_NAME(minikube_py.proxy.routing)
      60 IMPORT_FROM(Routes)  62 STORE_NAME(Routes)  64 POP_TOP
  9   from minikube_py.proxy.server import listen
      66 LOAD_SMALL_INT(0)  68 LOAD_CONST(('listen',))  70 IMPORT_NAME(minikube_py.proxy.server)
      72 IMPORT_FROM(listen)  74 STORE_NAME(listen)  76 POP_TOP
 12   def ready(path, name):
      78 LOAD_CONST(ready)  80 MAKE_FUNCTION  82 STORE_NAME(ready)
 23   async def serve(args):
      84 LOAD_CONST(serve)  86 MAKE_FUNCTION  88 STORE_NAME(serve)
 32   if __name__ == "__main__":
      90 LOAD_NAME(__name__)  92 LOAD_CONST('__main__')  94 COMPARE_OP(bool(==))  98 POP_JUMP_IF_FALSE(to 490)
      102 NOT_TAKEN
 33   parser = argparse.ArgumentParser()
      104 LOAD_NAME(argparse)  106 LOAD_ATTR(ArgumentParser)  126 PUSH_NULL  128 CALL(0)
      136 STORE_NAME(parser)
 34   parser.add_argument("service")
      138 LOAD_NAME(parser)  140 LOAD_ATTR(add_argument + NULL|self)  160 LOAD_CONST('service')
      162 CALL(1)  170 POP_TOP
 35   parser.add_argument("--db", default="cluster.db")
      172 LOAD_NAME(parser)  174 LOAD_ATTR(add_argument + NULL|self)  194 LOAD_CONST('--db')
      196 LOAD_CONST('cluster.db')  198 LOAD_CONST(('default',))  200 CALL_KW(2)  208 POP_TOP
 36   parser.add_argument("--rate", type=int, default=0, help="requests per second per IP")
      210 LOAD_NAME(parser)  212 LOAD_ATTR(add_argument + NULL|self)  232 LOAD_CONST('--rate')
      234 LOAD_NAME(int)  236 LOAD_SMALL_INT(0)  238 LOAD_CONST('requests per second per IP')
      240 LOAD_CONST(('type', 'default', 'help'))  242 CALL_KW(4)  250 POP_TOP
 37   parser.add_argument("--policy", choices=["round", "sticky", "least"], default="round")
      252 LOAD_NAME(parser)  254 LOAD_ATTR(add_argument + NULL|self)  274 LOAD_CONST('--policy')
      276 BUILD_LIST(0)  278 LOAD_CONST(('round', 'sticky', 'least'))  280 LIST_EXTEND(1)
      282 LOAD_CONST('round')  284 LOAD_CONST(('choices', 'default'))  286 CALL_KW(3)
      294 POP_TOP
 38   parser.add_argument("--port", type=int, default=8080)
      296 LOAD_NAME(parser)  298 LOAD_ATTR(add_argument + NULL|self)  318 LOAD_CONST('--port')
      320 LOAD_NAME(int)  322 LOAD_CONST(8080)  324 LOAD_CONST(('type', 'default'))
      326 CALL_KW(3)  334 POP_TOP
 39   args = parser.parse_args()
      336 LOAD_NAME(parser)  338 LOAD_ATTR(parse_args + NULL|self)  358 CALL(0)  366 STORE_NAME(args)
 40   if args.rate < 0:
      368 LOAD_NAME(args)  370 LOAD_ATTR(rate)  390 LOAD_SMALL_INT(0)  392 COMPARE_OP(bool(<))
      396 POP_JUMP_IF_FALSE(to 436)  400 NOT_TAKEN
 41   parser.error("negative rate")
      402 LOAD_NAME(parser)  404 LOAD_ATTR(error + NULL|self)  424 LOAD_CONST('negative rate')
      426 CALL(1)  434 POP_TOP
 42   try:
      436 NOP
 43   asyncio.run(serve(args))
      438 LOAD_NAME(asyncio)  440 LOAD_ATTR(run)  460 PUSH_NULL  462 LOAD_NAME(serve)
      464 PUSH_NULL  466 LOAD_NAME(args)  468 CALL(1)  476 CALL(1)  484 POP_TOP  486 LOAD_CONST(None)
      488 RETURN_VALUE
 32   if __name__ == "__main__":
      490 LOAD_CONST(None)  492 RETURN_VALUE
  -   (compiler-generated)
      494 PUSH_EXC_INFO
 44   except KeyboardInterrupt:
      496 LOAD_NAME(KeyboardInterrupt)  498 CHECK_EXC_MATCH  500 POP_JUMP_IF_FALSE(to 514)
      504 NOT_TAKEN  506 POP_TOP
 45   pass
      508 POP_EXCEPT  510 LOAD_CONST(None)  512 RETURN_VALUE
 44   except KeyboardInterrupt:
      514 RERAISE(0)
  -   (compiler-generated)
      516 COPY(3)  518 POP_EXCEPT  520 RERAISE(1)
```

#### `ready`

```text
 12   def ready(path, name):
      0 RESUME(0)
 13   try:
      2 NOP
 14   with closing(sqlite3.connect(path, timeout=0.2)) as db:
      4 LOAD_GLOBAL(closing + NULL)  14 LOAD_GLOBAL(sqlite3)  24 LOAD_ATTR(connect)
      44 PUSH_NULL  46 LOAD_FAST_BORROW(path)  48 LOAD_CONST(0.2)  50 LOAD_CONST(('timeout',))
      52 CALL_KW(2)  60 CALL(1)  68 COPY(1)  70 LOAD_SPECIAL(__exit__)  72 SWAP(2)  74 SWAP(3)
      76 LOAD_SPECIAL(__enter__)  78 CALL(0)  86 STORE_FAST(db)
 15   row = db.execute("SELECT updated,data FROM inventory WHERE id=1").fetchone()
      88 LOAD_FAST_BORROW(db)  90 LOAD_ATTR(execute + NULL|self)  110 LOAD_CONST('SELECT updated,data FROM inventory WHERE id=1')
      112 CALL(1)  120 LOAD_ATTR(fetchone + NULL|self)  140 CALL(0)  148 STORE_FAST(row)
 14   with closing(sqlite3.connect(path, timeout=0.2)) as db:
      150 LOAD_CONST(None)  152 LOAD_CONST(None)  154 LOAD_CONST(None)  156 CALL(3)
      164 POP_TOP
 18   if not row or not 0 <= time.time() - row[0] < 3:
      166 LOAD_FAST_CHECK(row)  168 TO_BOOL  176 POP_JUMP_IF_FALSE(to 286)  180 NOT_TAKEN
      182 LOAD_SMALL_INT(0)  184 LOAD_GLOBAL(time)  194 LOAD_ATTR(time)  214 PUSH_NULL
      216 CALL(0)  224 LOAD_FAST(row)  226 LOAD_SMALL_INT(0)  228 BINARY_OP([])  240 BINARY_OP(-)
      252 SWAP(2)  254 COPY(2)  256 COMPARE_OP(bool(<=))  260 POP_JUMP_IF_FALSE(to 284)
      264 NOT_TAKEN  266 LOAD_SMALL_INT(3)  268 COMPARE_OP(bool(<))  272 POP_JUMP_IF_TRUE(to 290)
      276 NOT_TAKEN  278 NOP
 19   return []
      280 BUILD_LIST(0)  282 RETURN_VALUE
 18   if not row or not 0 <= time.time() - row[0] < 3:
      284 POP_TOP
 19   return []
      286 BUILD_LIST(0)  288 RETURN_VALUE
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      290 LOAD_GLOBAL(json)  300 LOAD_ATTR(loads)  320 PUSH_NULL  322 LOAD_FAST(row)
      324 LOAD_SMALL_INT(1)  326 BINARY_OP([])  338 CALL(1)  346 GET_ITER  348 LOAD_FAST_AND_CLEAR(r)
      350 SWAP(2)  352 BUILD_LIST(0)  354 SWAP(2)
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      356 FOR_ITER(to 448)  360 STORE_FAST_LOAD_FAST(r, r)  362 LOAD_CONST('name')
      364 BINARY_OP([])  376 LOAD_FAST(name)  378 COMPARE_OP(bool(==))  382 POP_JUMP_IF_TRUE(to 392)
      386 NOT_TAKEN  388 JUMP_BACKWARD(to 356)
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      392 LOAD_FAST(r)  394 LOAD_CONST('ready')  396 BINARY_OP([])  408 TO_BOOL  416 POP_JUMP_IF_TRUE(to 426)
      420 NOT_TAKEN  422 JUMP_BACKWARD(to 356)
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      426 LOAD_FAST(r)  428 LOAD_CONST('port')  430 BINARY_OP([])  442 LIST_APPEND(2)
      444 JUMP_BACKWARD(to 356)
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      448 END_FOR  450 POP_ITER  452 SWAP(2)  454 STORE_FAST(r)  456 RETURN_VALUE
 14   with closing(sqlite3.connect(path, timeout=0.2)) as db:
      458 PUSH_EXC_INFO  460 WITH_EXCEPT_START  462 TO_BOOL  470 POP_JUMP_IF_TRUE(to 478)
      474 NOT_TAKEN  476 RERAISE(2)
 14   with closing(sqlite3.connect(path, timeout=0.2)) as db:
      478 POP_TOP  480 POP_EXCEPT  482 POP_TOP  484 POP_TOP  486 POP_TOP  488 JUMP_BACKWARD_NO_INTERRUPT(to 166)
  -   (compiler-generated)
      490 COPY(3)  492 POP_EXCEPT  494 RERAISE(1)  496 PUSH_EXC_INFO
 16   except sqlite3.OperationalError:
      498 LOAD_GLOBAL(sqlite3)  508 LOAD_ATTR(OperationalError)  528 CHECK_EXC_MATCH
      530 POP_JUMP_IF_FALSE(to 546)  534 NOT_TAKEN  536 POP_TOP
 17   return []
      538 BUILD_LIST(0)  540 SWAP(2)  542 POP_EXCEPT  544 RETURN_VALUE
 16   except sqlite3.OperationalError:
      546 RERAISE(0)
  -   (compiler-generated)
      548 COPY(3)  550 POP_EXCEPT  552 RERAISE(1)  554 SWAP(2)  556 POP_TOP
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      558 SWAP(2)  560 STORE_FAST(r)  562 RERAISE(0)
```

#### `serve`

```text
 23   async def serve(args):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 24   routes = Routes(args.policy, args.rate)
      6 LOAD_GLOBAL(Routes + NULL)  16 LOAD_FAST_BORROW(args)  18 LOAD_ATTR(policy)
      38 LOAD_FAST_BORROW(args)  40 LOAD_ATTR(rate)  60 CALL(2)  68 STORE_FAST(routes)
 25   async with await listen(routes, args.port) as server:
      70 LOAD_GLOBAL(listen + NULL)  80 LOAD_FAST_BORROW_LOAD_FAST_BORROW(routes, args)
      82 LOAD_ATTR(port)  102 CALL(2)  110 GET_AWAITABLE(0)  112 LOAD_CONST(None)
 25   async with await listen(routes, args.port) as server:
      114 SEND(to 124)  118 YIELD_VALUE(1)  120 RESUME(3)  122 JUMP_BACKWARD_NO_INTERRUPT(to 114)
 25   async with await listen(routes, args.port) as server:
      124 END_SEND  126 COPY(1)  128 LOAD_SPECIAL(__aexit__)  130 SWAP(2)  132 SWAP(3)
      134 LOAD_SPECIAL(__aenter__)  136 CALL(0)  144 GET_AWAITABLE(1)  146 LOAD_CONST(None)
 25   async with await listen(routes, args.port) as server:
      148 SEND(to 158)  152 YIELD_VALUE(1)  154 RESUME(3)  156 JUMP_BACKWARD_NO_INTERRUPT(to 148)
 25   async with await listen(routes, args.port) as server:
      158 END_SEND  160 STORE_FAST(server)
 26   print(server.sockets[0].getsockname()[1], flush=True)
      162 LOAD_GLOBAL(print + NULL)  172 LOAD_FAST_BORROW(server)  174 LOAD_ATTR(sockets)
      194 LOAD_SMALL_INT(0)  196 BINARY_OP([])  208 LOAD_ATTR(getsockname + NULL|self)
      228 CALL(0)  236 LOAD_SMALL_INT(1)  238 BINARY_OP([])  250 LOAD_CONST(True)  252 LOAD_CONST(('flush',))
      254 CALL_KW(2)  262 POP_TOP
 27   while True:
      264 NOP
 28   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      266 LOAD_FAST(routes)  268 LOAD_ATTR(update + NULL|self)  288 LOAD_GLOBAL(asyncio)
      298 LOAD_ATTR(to_thread)  318 PUSH_NULL  320 LOAD_GLOBAL(ready)  330 LOAD_FAST_BORROW(args)
      332 LOAD_ATTR(db)  352 LOAD_FAST_BORROW(args)  354 LOAD_ATTR(service)  374 CALL(3)
      382 GET_AWAITABLE(0)  384 LOAD_CONST(None)
 28   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      386 SEND(to 396)  390 YIELD_VALUE(1)  392 RESUME(3)  394 JUMP_BACKWARD_NO_INTERRUPT(to 386)
 28   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      396 END_SEND  398 CALL(1)  406 POP_TOP
 29   await asyncio.sleep(0.1)
      408 LOAD_GLOBAL(asyncio)  418 LOAD_ATTR(sleep)  438 PUSH_NULL  440 LOAD_CONST(0.1)
      442 CALL(1)  450 GET_AWAITABLE(0)  452 LOAD_CONST(None)
 29   await asyncio.sleep(0.1)
      454 SEND(to 464)  458 YIELD_VALUE(1)  460 RESUME(3)  462 JUMP_BACKWARD_NO_INTERRUPT(to 454)
 29   await asyncio.sleep(0.1)
      464 END_SEND  466 POP_TOP  468 JUMP_BACKWARD(to 264)
 25   async with await listen(routes, args.port) as server:
      472 CLEANUP_THROW  474 JUMP_BACKWARD_NO_INTERRUPT(to 124)  476 CLEANUP_THROW
      478 JUMP_BACKWARD_NO_INTERRUPT(to 158)
 28   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      480 CLEANUP_THROW  482 JUMP_BACKWARD_NO_INTERRUPT(to 396)
 29   await asyncio.sleep(0.1)
      484 CLEANUP_THROW  486 JUMP_BACKWARD_NO_INTERRUPT(to 464)
 25   async with await listen(routes, args.port) as server:
      488 PUSH_EXC_INFO  490 WITH_EXCEPT_START  492 GET_AWAITABLE(2)  494 LOAD_CONST(None)
 25   async with await listen(routes, args.port) as server:
      496 SEND(to 508)  500 YIELD_VALUE(1)  502 RESUME(3)  504 JUMP_BACKWARD_NO_INTERRUPT(to 496)
      506 CLEANUP_THROW
 25   async with await listen(routes, args.port) as server:
      508 END_SEND  510 TO_BOOL  518 POP_JUMP_IF_TRUE(to 526)  522 NOT_TAKEN  524 RERAISE(2)
 25   async with await listen(routes, args.port) as server:
      526 POP_TOP  528 POP_EXCEPT  530 POP_TOP  532 POP_TOP  534 POP_TOP  536 LOAD_CONST(None)
      538 RETURN_VALUE
  -   (compiler-generated)
      540 COPY(3)  542 POP_EXCEPT  544 RERAISE(1)  546 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      548 RERAISE(1)
```

### `minikube_py/proxy/server.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import asyncio
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(asyncio)  8 STORE_NAME(asyncio)
  2   from functools import partial
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(('partial',))  14 IMPORT_NAME(functools)
      16 IMPORT_FROM(partial)  18 STORE_NAME(partial)  20 POP_TOP
  3   from types import SimpleNamespace
      22 LOAD_SMALL_INT(0)  24 LOAD_CONST(('SimpleNamespace',))  26 IMPORT_NAME(types)
      28 IMPORT_FROM(SimpleNamespace)  30 STORE_NAME(SimpleNamespace)  32 POP_TOP
  5   from minikube_py.proxy.framing import copy_body, parse
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(('copy_body', 'parse'))  38 IMPORT_NAME(minikube_py.proxy.framing)
      40 IMPORT_FROM(copy_body)  42 STORE_NAME(copy_body)  44 IMPORT_FROM(parse)  46 STORE_NAME(parse)
      48 POP_TOP
  7   HOST = "127.0.0.1"
      50 LOAD_CONST('127.0.0.1')  52 STORE_NAME(HOST)
 10   def head(line, headers):
      54 LOAD_CONST(head)  56 MAKE_FUNCTION  58 STORE_NAME(head)
 15   async def exchange(client, reply, routes, state):
      60 LOAD_CONST(exchange)  62 MAKE_FUNCTION  64 STORE_NAME(exchange)
 52   async def handle(client, reply, routes, timeout):
      66 LOAD_CONST(handle)  68 MAKE_FUNCTION  70 STORE_NAME(handle)
 66   async def listen(routes, port=0, timeout=5):
      72 LOAD_CONST((0, 5))  74 LOAD_CONST(listen)  76 MAKE_FUNCTION  78 SET_FUNCTION_ATTRIBUTE(defaults)
      80 STORE_NAME(listen)  82 LOAD_CONST(None)  84 RETURN_VALUE
```

#### `head`

```text
 10   def head(line, headers):
      0 RESUME(0)
 11   fields = [k + b": " + v for k, v in headers]
      2 LOAD_FAST_BORROW(headers)  4 GET_ITER  6 LOAD_FAST_AND_CLEAR(k)  8 LOAD_FAST_AND_CLEAR(v)
      10 SWAP(3)  12 BUILD_LIST(0)  14 SWAP(2)
 11   fields = [k + b": " + v for k, v in headers]
      16 FOR_ITER(to 62)  20 UNPACK_SEQUENCE(2)  24 STORE_FAST_STORE_FAST(k, v)  26 LOAD_FAST_BORROW(k)
      28 LOAD_CONST(b': ')  30 BINARY_OP(+)  42 LOAD_FAST_BORROW(v)  44 BINARY_OP(+)
      56 LIST_APPEND(2)  58 JUMP_BACKWARD(to 16)
 11   fields = [k + b": " + v for k, v in headers]
      62 END_FOR  64 POP_ITER  66 STORE_FAST(fields)  68 STORE_FAST(k)  70 STORE_FAST(v)
 12   return b"\r\n".join([line, *fields, b"Connection: close", b"", b""])
      72 LOAD_CONST(b'\r\n')  74 LOAD_ATTR(join + NULL|self)  94 LOAD_FAST_BORROW(line)
      96 BUILD_LIST(1)  98 LOAD_FAST_BORROW(fields)  100 LIST_EXTEND(1)  102 LOAD_CONST(b'Connection: close')
      104 LIST_APPEND(1)  106 LOAD_CONST(b'')  108 LIST_APPEND(1)  110 LOAD_CONST(b'')
      112 LIST_APPEND(1)  114 CALL(1)  122 RETURN_VALUE
  -   (compiler-generated)
      124 SWAP(2)  126 POP_TOP
 11   fields = [k + b": " + v for k, v in headers]
      128 SWAP(3)  130 STORE_FAST(v)  132 STORE_FAST(k)  134 RERAISE(0)
```

#### `exchange`

```text
 15   async def exchange(client, reply, routes, state):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 16   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      6 LOAD_GLOBAL(parse + NULL)  16 LOAD_FAST_BORROW(client)  18 LOAD_ATTR(readuntil + NULL|self)
      38 LOAD_CONST(b'\r\n\r\n')  40 CALL(1)  48 GET_AWAITABLE(0)  50 LOAD_CONST(None)
 16   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      52 SEND(to 62)  56 YIELD_VALUE(1)  58 RESUME(3)  60 JUMP_BACKWARD_NO_INTERRUPT(to 52)
 16   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      62 END_SEND  64 CALL(1)  72 UNPACK_SEQUENCE(4)  76 STORE_FAST_STORE_FAST(line, headers)
      78 STORE_FAST_STORE_FAST(length, _)
 17   method, target, version = line.split(b" ")
      80 LOAD_FAST_BORROW(line)  82 LOAD_ATTR(split + NULL|self)  102 LOAD_CONST(b' ')
      104 CALL(1)  112 UNPACK_SEQUENCE(3)  116 STORE_FAST_STORE_FAST(method, target)
      118 STORE_FAST(version)
 18   if method not in (b"GET", b"POST") or not target.startswith(b"/") or version != b"HTTP/1.1":
      120 LOAD_FAST_BORROW(method)  122 LOAD_CONST((b'GET', b'POST'))  124 CONTAINS_OP(not in)
      128 POP_JUMP_IF_TRUE(to 194)  132 NOT_TAKEN  134 LOAD_FAST_BORROW(target)  136 LOAD_ATTR(startswith + NULL|self)
      156 LOAD_CONST(b'/')  158 CALL(1)  166 TO_BOOL  174 POP_JUMP_IF_FALSE(to 194)
      178 NOT_TAKEN  180 LOAD_FAST_BORROW(version)  182 LOAD_CONST(b'HTTP/1.1')  184 COMPARE_OP(bool(!=))
      188 POP_JUMP_IF_FALSE(to 216)  192 NOT_TAKEN
 19   raise ValueError("expected HTTP/1.1 GET or POST")
      194 LOAD_GLOBAL(ValueError + NULL)  204 LOAD_CONST('expected HTTP/1.1 GET or POST')
      206 CALL(1)  214 RAISE_VARARGS(1)
 20   hosts = [v for k, v in headers if k == b"host"]
      216 LOAD_FAST_BORROW(headers)  218 GET_ITER  220 LOAD_FAST_AND_CLEAR(k)  222 LOAD_FAST_AND_CLEAR(v)
      224 SWAP(3)  226 BUILD_LIST(0)  228 SWAP(2)
 20   hosts = [v for k, v in headers if k == b"host"]
      230 FOR_ITER(to 266)  234 UNPACK_SEQUENCE(2)  238 STORE_FAST_STORE_FAST(k, v)
      240 LOAD_FAST_BORROW(k)  242 LOAD_CONST(b'host')  244 COMPARE_OP(bool(==))  248 POP_JUMP_IF_TRUE(to 258)
      252 NOT_TAKEN  254 JUMP_BACKWARD(to 230)
 20   hosts = [v for k, v in headers if k == b"host"]
      258 LOAD_FAST_BORROW(v)  260 LIST_APPEND(2)  262 JUMP_BACKWARD(to 230)
 20   hosts = [v for k, v in headers if k == b"host"]
      266 END_FOR  268 POP_ITER  270 STORE_FAST(hosts)  272 STORE_FAST(k)  274 STORE_FAST(v)
 21   if len(hosts) != 1 or not hosts[0]:
      276 LOAD_GLOBAL(len + NULL)  286 LOAD_FAST_BORROW(hosts)  288 CALL(1)  296 LOAD_SMALL_INT(1)
      298 COMPARE_OP(bool(!=))  302 POP_JUMP_IF_TRUE(to 338)  306 NOT_TAKEN  308 LOAD_FAST_BORROW(hosts)
      310 LOAD_SMALL_INT(0)  312 BINARY_OP([])  324 TO_BOOL  332 POP_JUMP_IF_TRUE(to 360)
      336 NOT_TAKEN
 22   raise ValueError("expected one Host")
      338 LOAD_GLOBAL(ValueError + NULL)  348 LOAD_CONST('expected one Host')  350 CALL(1)
      358 RAISE_VARARGS(1)
 23   if not routes.buckets.allow(reply.get_extra_info("peername")[0]):
      360 LOAD_FAST_BORROW(routes)  362 LOAD_ATTR(buckets)  382 LOAD_ATTR(allow + NULL|self)
      402 LOAD_FAST_BORROW(reply)  404 LOAD_ATTR(get_extra_info + NULL|self)  424 LOAD_CONST('peername')
      426 CALL(1)  434 LOAD_SMALL_INT(0)  436 BINARY_OP([])  448 CALL(1)  456 TO_BOOL
      464 POP_JUMP_IF_TRUE(to 528)  468 NOT_TAKEN
 24   reply.write(head(b"HTTP/1.1 429 Too Many Requests", []))
      470 LOAD_FAST_BORROW(reply)  472 LOAD_ATTR(write + NULL|self)  492 LOAD_GLOBAL(head + NULL)
      502 LOAD_CONST(b'HTTP/1.1 429 Too Many Requests')  504 BUILD_LIST(0)  506 CALL(2)
      514 CALL(1)  522 POP_TOP
 25   return
      524 LOAD_CONST(None)  526 RETURN_VALUE
 26   port = routes.choose(dict(headers))
      528 LOAD_FAST_BORROW(routes)  530 LOAD_ATTR(choose + NULL|self)  550 LOAD_GLOBAL(dict + NULL)
      560 LOAD_FAST_BORROW(headers)  562 CALL(1)  570 CALL(1)  578 STORE_FAST(port)
 27   state.port = port
      580 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, state)  582 STORE_ATTR(port)
 28   if port is None:
      592 LOAD_FAST_BORROW(port)  594 POP_JUMP_IF_NOT_NONE(to 638)  598 NOT_TAKEN
 29   reply.write(b"HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n")
      600 LOAD_FAST_BORROW(reply)  602 LOAD_ATTR(write + NULL|self)  622 LOAD_CONST(b'HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n')
      624 CALL(1)  632 POP_TOP
 30   return
      634 LOAD_CONST(None)  636 RETURN_VALUE
 31   state.error = 502
      638 LOAD_CONST(502)  640 LOAD_FAST_BORROW(state)  642 STORE_ATTR(error)
 32   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      652 LOAD_GLOBAL(asyncio)  662 LOAD_ATTR(open_connection)  682 PUSH_NULL  684 LOAD_GLOBAL(HOST)
      694 LOAD_FAST_BORROW(port)  696 LOAD_CONST(16384)  698 LOAD_CONST(('limit',))
      700 CALL_KW(3)  708 GET_AWAITABLE(0)  710 LOAD_CONST(None)
 32   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      712 SEND(to 722)  716 YIELD_VALUE(1)  718 RESUME(3)  720 JUMP_BACKWARD_NO_INTERRUPT(to 712)
 32   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      722 END_SEND  724 UNPACK_SEQUENCE(2)  728 STORE_FAST(source)  730 STORE_FAST(upstream)
 33   try:
      732 NOP
 34   upstream.write(head(line, headers))
      734 LOAD_FAST_BORROW(upstream)  736 LOAD_ATTR(write + NULL|self)  756 LOAD_GLOBAL(head + NULL)
      766 LOAD_FAST_BORROW_LOAD_FAST_BORROW(line, headers)  768 CALL(2)  776 CALL(1)
      784 POP_TOP
 35   await upstream.drain()
      786 LOAD_FAST_BORROW(upstream)  788 LOAD_ATTR(drain + NULL|self)  808 CALL(0)
      816 GET_AWAITABLE(0)  818 LOAD_CONST(None)
 35   await upstream.drain()
      820 SEND(to 830)  824 YIELD_VALUE(1)  826 RESUME(3)  828 JUMP_BACKWARD_NO_INTERRUPT(to 820)
 35   await upstream.drain()
      830 END_SEND  832 POP_TOP
 36   state.error = 400
      834 LOAD_CONST(400)  836 LOAD_FAST_BORROW(state)  838 STORE_ATTR(error)
 37   await copy_body(client, upstream, length or 0)
      848 LOAD_GLOBAL(copy_body + NULL)  858 LOAD_FAST(client)  860 LOAD_FAST(upstream)
      862 LOAD_FAST(length)  864 COPY(1)  866 TO_BOOL  874 POP_JUMP_IF_TRUE(to 884)
      878 NOT_TAKEN  880 POP_TOP  882 LOAD_SMALL_INT(0)
 37   await copy_body(client, upstream, length or 0)
      884 CALL(3)  892 GET_AWAITABLE(0)  894 LOAD_CONST(None)
 37   await copy_body(client, upstream, length or 0)
      896 SEND(to 906)  900 YIELD_VALUE(1)  902 RESUME(3)  904 JUMP_BACKWARD_NO_INTERRUPT(to 896)
 37   await copy_body(client, upstream, length or 0)
      906 END_SEND  908 POP_TOP
 38   state.error = 502
      910 LOAD_CONST(502)  912 LOAD_FAST_BORROW(state)  914 STORE_ATTR(error)
 39   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      924 LOAD_GLOBAL(parse + NULL)  934 LOAD_FAST_BORROW(source)  936 LOAD_ATTR(readuntil + NULL|self)
      956 LOAD_CONST(b'\r\n\r\n')  958 CALL(1)  966 GET_AWAITABLE(0)  968 LOAD_CONST(None)
 39   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      970 SEND(to 980)  974 YIELD_VALUE(1)  976 RESUME(3)  978 JUMP_BACKWARD_NO_INTERRUPT(to 970)
 39   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      980 END_SEND  982 CALL(1)  990 UNPACK_SEQUENCE(4)  994 STORE_FAST(status)  996 STORE_FAST(fields)
      998 STORE_FAST(size)  1000 STORE_FAST(close)
 40   protocol, code, *_ = status.split(b" ")
      1002 LOAD_FAST_BORROW(status)  1004 LOAD_ATTR(split + NULL|self)  1024 LOAD_CONST(b' ')
      1026 CALL(1)  1034 UNPACK_EX(2)  1036 STORE_FAST(protocol)  1038 STORE_FAST(code)
      1040 STORE_FAST(_)
 41   if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit() or len(code) != 3 or not 200 <= int(code) <= 599:
      1042 LOAD_FAST_BORROW(protocol)  1044 LOAD_CONST((b'HTTP/1.0', b'HTTP/1.1'))
      1046 CONTAINS_OP(not in)  1050 POP_JUMP_IF_TRUE(to 1184)  1054 NOT_TAKEN  1056 LOAD_FAST_BORROW(code)
      1058 LOAD_ATTR(isdigit + NULL|self)  1078 CALL(0)  1086 TO_BOOL  1094 POP_JUMP_IF_FALSE(to 1184)
      1098 NOT_TAKEN  1100 LOAD_GLOBAL(len + NULL)  1110 LOAD_FAST_BORROW(code)  1112 CALL(1)
      1120 LOAD_SMALL_INT(3)  1122 COMPARE_OP(bool(!=))  1126 POP_JUMP_IF_TRUE(to 1184)
      1130 NOT_TAKEN  1132 LOAD_SMALL_INT(200)  1134 LOAD_GLOBAL(int + NULL)  1144 LOAD_FAST_BORROW(code)
      1146 CALL(1)  1154 SWAP(2)  1156 COPY(2)  1158 COMPARE_OP(bool(<=))  1162 POP_JUMP_IF_FALSE(to 1182)
      1166 NOT_TAKEN  1168 LOAD_CONST(599)  1170 COMPARE_OP(bool(<=))  1174 POP_JUMP_IF_TRUE(to 1206)
      1178 NOT_TAKEN  1180 JUMP_FORWARD(to 1184)
 41   if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit() or len(code) != 3 or not 200 <= int(code) <= 599:
      1182 POP_TOP
 42   raise ValueError("unsupported upstream status")
      1184 LOAD_GLOBAL(ValueError + NULL)  1194 LOAD_CONST('unsupported upstream status')
      1196 CALL(1)  1204 RAISE_VARARGS(1)
 43   state.error = None
      1206 LOAD_CONST(None)  1208 LOAD_FAST_BORROW(state)  1210 STORE_ATTR(error)
 44   reply.write(head(status, fields))
      1220 LOAD_FAST_BORROW(reply)  1222 LOAD_ATTR(write + NULL|self)  1242 LOAD_GLOBAL(head + NULL)
      1252 LOAD_FAST_BORROW(status)  1254 LOAD_FAST_BORROW(fields)  1256 CALL(2)  1264 CALL(1)
      1272 POP_TOP
 45   await reply.drain()
      1274 LOAD_FAST_BORROW(reply)  1276 LOAD_ATTR(drain + NULL|self)  1296 CALL(0)
      1304 GET_AWAITABLE(0)  1306 LOAD_CONST(None)
 45   await reply.drain()
      1308 SEND(to 1318)  1312 YIELD_VALUE(1)  1314 RESUME(3)  1316 JUMP_BACKWARD_NO_INTERRUPT(to 1308)
 45   await reply.drain()
      1318 END_SEND  1320 POP_TOP
 46   if int(code) not in (204, 304):
      1322 LOAD_GLOBAL(int + NULL)  1332 LOAD_FAST_BORROW(code)  1334 CALL(1)  1342 LOAD_CONST((204, 304))
      1344 CONTAINS_OP(not in)  1348 POP_JUMP_IF_FALSE(to 1394)  1352 NOT_TAKEN
 47   await copy_body(source, reply, size)
      1354 LOAD_GLOBAL(copy_body + NULL)  1364 LOAD_FAST_BORROW_LOAD_FAST_BORROW(source, reply)
      1366 LOAD_FAST_BORROW(size)  1368 CALL(3)  1376 GET_AWAITABLE(0)  1378 LOAD_CONST(None)
 47   await copy_body(source, reply, size)
      1380 SEND(to 1390)  1384 YIELD_VALUE(1)  1386 RESUME(3)  1388 JUMP_BACKWARD_NO_INTERRUPT(to 1380)
 47   await copy_body(source, reply, size)
      1390 END_SEND  1392 POP_TOP
 49   upstream.close()
      1394 LOAD_FAST_BORROW(upstream)  1396 LOAD_ATTR(close + NULL|self)  1416 CALL(0)
      1424 POP_TOP  1426 LOAD_CONST(None)  1428 RETURN_VALUE
 16   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      1430 CLEANUP_THROW  1432 EXTENDED_ARG(2)  1434 JUMP_BACKWARD_NO_INTERRUPT(to 62)
  -   (compiler-generated)
      1436 SWAP(2)  1438 POP_TOP
 20   hosts = [v for k, v in headers if k == b"host"]
      1440 SWAP(3)  1442 STORE_FAST(v)  1444 STORE_FAST(k)  1446 RERAISE(0)
 32   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      1448 CLEANUP_THROW  1450 EXTENDED_ARG(1)  1452 JUMP_BACKWARD_NO_INTERRUPT(to 722)
 35   await upstream.drain()
      1454 CLEANUP_THROW  1456 EXTENDED_ARG(1)  1458 JUMP_BACKWARD_NO_INTERRUPT(to 830)
 37   await copy_body(client, upstream, length or 0)
      1460 CLEANUP_THROW  1462 EXTENDED_ARG(1)  1464 JUMP_BACKWARD_NO_INTERRUPT(to 906)
 39   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      1466 CLEANUP_THROW  1468 JUMP_BACKWARD_NO_INTERRUPT(to 980)
 45   await reply.drain()
      1470 CLEANUP_THROW  1472 JUMP_BACKWARD_NO_INTERRUPT(to 1318)
 47   await copy_body(source, reply, size)
      1474 CLEANUP_THROW  1476 JUMP_BACKWARD_NO_INTERRUPT(to 1390)
  -   (compiler-generated)
      1478 PUSH_EXC_INFO
 49   upstream.close()
      1480 LOAD_FAST(upstream)  1482 LOAD_ATTR(close + NULL|self)  1502 CALL(0)  1510 POP_TOP
      1512 RERAISE(0)
  -   (compiler-generated)
      1514 COPY(3)  1516 POP_EXCEPT  1518 RERAISE(1)  1520 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      1522 RERAISE(1)
```

#### `handle`

```text
 52   async def handle(client, reply, routes, timeout):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 53   state = SimpleNamespace(error=400, port=None)
      6 LOAD_GLOBAL(SimpleNamespace + NULL)  16 LOAD_CONST(400)  18 LOAD_CONST(None)
      20 LOAD_CONST(('error', 'port'))  22 CALL_KW(2)  30 STORE_FAST(state)
 54   try:
      32 NOP
 55   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      34 LOAD_GLOBAL(asyncio)  44 LOAD_ATTR(wait_for)  64 PUSH_NULL  66 LOAD_GLOBAL(exchange + NULL)
      76 LOAD_FAST_BORROW_LOAD_FAST_BORROW(client, reply)  78 LOAD_FAST_BORROW_LOAD_FAST_BORROW(routes, state)
      80 CALL(4)  88 LOAD_FAST_BORROW(timeout)  90 CALL(2)  98 GET_AWAITABLE(0)  100 LOAD_CONST(None)
 55   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      102 SEND(to 112)  106 YIELD_VALUE(1)  108 RESUME(3)  110 JUMP_BACKWARD_NO_INTERRUPT(to 102)
 55   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      112 END_SEND  114 POP_TOP
 61   if state.port is not None:
      116 LOAD_FAST_BORROW(state)  118 LOAD_ATTR(port)  138 POP_JUMP_IF_NONE(to 198)
      142 NOT_TAKEN
 62   routes.finish(state.port)
      144 LOAD_FAST_BORROW(routes)  146 LOAD_ATTR(finish + NULL|self)  166 LOAD_FAST_BORROW(state)
      168 LOAD_ATTR(port)  188 CALL(1)  196 POP_TOP
 63   reply.close()
      198 LOAD_FAST_BORROW(reply)  200 LOAD_ATTR(close + NULL|self)  220 CALL(0)  228 POP_TOP
      230 LOAD_CONST(None)  232 RETURN_VALUE
 55   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      234 CLEANUP_THROW  236 JUMP_BACKWARD_NO_INTERRUPT(to 112)
  -   (compiler-generated)
      238 PUSH_EXC_INFO
 56   except (OSError, EOFError, ValueError, asyncio.LimitOverrunError, asyncio.TimeoutError) as error:
      240 LOAD_GLOBAL(OSError)  250 LOAD_GLOBAL(EOFError)  260 LOAD_GLOBAL(ValueError)
      270 LOAD_GLOBAL(asyncio)  280 LOAD_ATTR(LimitOverrunError)  300 LOAD_GLOBAL(asyncio)
      310 LOAD_ATTR(TimeoutError)  330 BUILD_TUPLE(5)  332 CHECK_EXC_MATCH  334 POP_JUMP_IF_FALSE(to 622)
      338 NOT_TAKEN  340 STORE_FAST(error)
 57   if state.error and not reply.is_closing():
      342 LOAD_FAST(state)  344 LOAD_ATTR(error)  364 TO_BOOL  372 POP_JUMP_IF_FALSE(to 604)
      376 NOT_TAKEN  378 LOAD_FAST(reply)  380 LOAD_ATTR(is_closing + NULL|self)  400 CALL(0)
      408 TO_BOOL  416 POP_JUMP_IF_TRUE(to 604)  420 NOT_TAKEN
 58   code = 504 if isinstance(error, asyncio.TimeoutError) else state.error
      422 LOAD_GLOBAL(isinstance + NULL)  432 LOAD_FAST(error)  434 LOAD_GLOBAL(asyncio)
      444 LOAD_ATTR(TimeoutError)  464 CALL(2)  472 TO_BOOL  480 POP_JUMP_IF_FALSE(to 490)
      484 NOT_TAKEN  486 LOAD_CONST(504)  488 JUMP_FORWARD(to 512)
 58   code = 504 if isinstance(error, asyncio.TimeoutError) else state.error
      490 LOAD_FAST(state)  492 LOAD_ATTR(error)
 58   code = 504 if isinstance(error, asyncio.TimeoutError) else state.error
      512 STORE_FAST(code)
 59   reply.write(head(f"HTTP/1.1 {code} Error".encode(), []))
      514 LOAD_FAST(reply)  516 LOAD_ATTR(write + NULL|self)  536 LOAD_GLOBAL(head + NULL)
      546 LOAD_CONST('HTTP/1.1 ')  548 LOAD_FAST(code)  550 FORMAT_SIMPLE  552 LOAD_CONST(' Error')
      554 BUILD_STRING(3)  556 LOAD_ATTR(encode + NULL|self)  576 CALL(0)  584 BUILD_LIST(0)
      586 CALL(2)  594 CALL(1)  602 POP_TOP
  -   (compiler-generated)
      604 POP_EXCEPT  606 LOAD_CONST(None)  608 STORE_FAST(error)  610 DELETE_FAST(error)
      612 JUMP_BACKWARD_NO_INTERRUPT(to 116)  614 LOAD_CONST(None)  616 STORE_FAST(error)
      618 DELETE_FAST(error)  620 RERAISE(1)
 56   except (OSError, EOFError, ValueError, asyncio.LimitOverrunError, asyncio.TimeoutError) as error:
      622 RERAISE(0)
  -   (compiler-generated)
      624 COPY(3)  626 POP_EXCEPT  628 RERAISE(1)  630 PUSH_EXC_INFO
 61   if state.port is not None:
      632 LOAD_FAST(state)  634 LOAD_ATTR(port)  654 POP_JUMP_IF_NONE(to 714)  658 NOT_TAKEN
 62   routes.finish(state.port)
      660 LOAD_FAST(routes)  662 LOAD_ATTR(finish + NULL|self)  682 LOAD_FAST(state)
      684 LOAD_ATTR(port)  704 CALL(1)  712 POP_TOP
 63   reply.close()
      714 LOAD_FAST(reply)  716 LOAD_ATTR(close + NULL|self)  736 CALL(0)  744 POP_TOP
      746 RERAISE(0)
  -   (compiler-generated)
      748 COPY(3)  750 POP_EXCEPT  752 RERAISE(1)  754 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      756 RERAISE(1)
```

#### `listen`

```text
 66   async def listen(routes, port=0, timeout=5):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 67   handler = partial(handle, routes=routes, timeout=timeout)
      6 LOAD_GLOBAL(partial + NULL)  16 LOAD_GLOBAL(handle)  26 LOAD_FAST_BORROW_LOAD_FAST_BORROW(routes, timeout)
      28 LOAD_CONST(('routes', 'timeout'))  30 CALL_KW(3)  38 STORE_FAST(handler)
 68   return await asyncio.start_server(handler, HOST, port, limit=16384)
      40 LOAD_GLOBAL(asyncio)  50 LOAD_ATTR(start_server)  70 PUSH_NULL  72 LOAD_FAST_BORROW(handler)
      74 LOAD_GLOBAL(HOST)  84 LOAD_FAST_BORROW(port)  86 LOAD_CONST(16384)  88 LOAD_CONST(('limit',))
      90 CALL_KW(4)  98 GET_AWAITABLE(0)  100 LOAD_CONST(None)
 68   return await asyncio.start_server(handler, HOST, port, limit=16384)
      102 SEND(to 112)  106 YIELD_VALUE(1)  108 RESUME(3)  110 JUMP_BACKWARD_NO_INTERRUPT(to 102)
 68   return await asyncio.start_server(handler, HOST, port, limit=16384)
      112 END_SEND  114 RETURN_VALUE  116 CLEANUP_THROW  118 JUMP_BACKWARD_NO_INTERRUPT(to 112)
  -   (compiler-generated)
      120 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  122 RERAISE(1)
```

### `test_proxy.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import asyncio
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(asyncio)  8 STORE_NAME(asyncio)
  2   import unittest
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(unittest)  16 STORE_NAME(unittest)
  3   from minikube_py.proxy.server import listen
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(('listen',))  22 IMPORT_NAME(minikube_py.proxy.server)
      24 IMPORT_FROM(listen)  26 STORE_NAME(listen)  28 POP_TOP
  4   from minikube_py.proxy.routing import Routes
      30 LOAD_SMALL_INT(0)  32 LOAD_CONST(('Routes',))  34 IMPORT_NAME(minikube_py.proxy.routing)
      36 IMPORT_FROM(Routes)  38 STORE_NAME(Routes)  40 POP_TOP
  6   class ProxyTest(unittest.IsolatedAsyncioTestCase):
      42 LOAD_BUILD_CLASS  44 PUSH_NULL  46 LOAD_CONST(ProxyTest)  48 MAKE_FUNCTION
      50 LOAD_CONST('ProxyTest')  52 LOAD_NAME(unittest)  54 LOAD_ATTR(IsolatedAsyncioTestCase)
      74 CALL(3)  82 STORE_NAME(ProxyTest)  84 LOAD_CONST(None)  86 RETURN_VALUE
```

#### `ProxyTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  6   class ProxyTest(unittest.IsolatedAsyncioTestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('ProxyTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(6)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  7   async def test_unavailable(self):
      20 LOAD_CONST(test_unavailable)  22 MAKE_FUNCTION  24 STORE_NAME(test_unavailable)
 14   async def test_post(self):
      26 LOAD_CONST(test_post)  28 MAKE_FUNCTION  30 STORE_NAME(test_post)
 30   def test_sticky_removal(self):
      32 LOAD_CONST(test_sticky_removal)  34 MAKE_FUNCTION  36 STORE_NAME(test_sticky_removal)
 45   def test_refill(self):
      38 LOAD_CONST(test_refill)  40 MAKE_FUNCTION  42 STORE_NAME(test_refill)  44 LOAD_CONST(())
      46 STORE_NAME(__static_attributes__)  48 LOAD_FAST_BORROW(__classdict__)  50 STORE_NAME(__classdictcell__)
      52 LOAD_CONST(None)  54 RETURN_VALUE
```

#### `ProxyTest.test_unavailable`

```text
  7   async def test_unavailable(self):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
  8   async with await listen(Routes()) as server:
      6 LOAD_GLOBAL(listen + NULL)  16 LOAD_GLOBAL(Routes + NULL)  26 CALL(0)  34 CALL(1)
      42 GET_AWAITABLE(0)  44 LOAD_CONST(None)
  8   async with await listen(Routes()) as server:
      46 SEND(to 56)  50 YIELD_VALUE(1)  52 RESUME(3)  54 JUMP_BACKWARD_NO_INTERRUPT(to 46)
  8   async with await listen(Routes()) as server:
      56 END_SEND  58 COPY(1)  60 LOAD_SPECIAL(__aexit__)  62 SWAP(2)  64 SWAP(3)  66 LOAD_SPECIAL(__aenter__)
      68 CALL(0)  76 GET_AWAITABLE(1)  78 LOAD_CONST(None)
  8   async with await listen(Routes()) as server:
      80 SEND(to 90)  84 YIELD_VALUE(1)  86 RESUME(3)  88 JUMP_BACKWARD_NO_INTERRUPT(to 80)
  8   async with await listen(Routes()) as server:
      90 END_SEND  92 STORE_FAST(server)
  9   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      94 LOAD_GLOBAL(asyncio)  104 LOAD_ATTR(open_connection)  124 PUSH_NULL  126 LOAD_FAST_BORROW(server)
      128 LOAD_ATTR(sockets)  148 LOAD_SMALL_INT(0)  150 BINARY_OP([])  162 LOAD_ATTR(getsockname + NULL|self)
      182 CALL(0)  190 PUSH_NULL  192 CALL_FUNCTION_EX  194 GET_AWAITABLE(0)  196 LOAD_CONST(None)
  9   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      198 SEND(to 208)  202 YIELD_VALUE(1)  204 RESUME(3)  206 JUMP_BACKWARD_NO_INTERRUPT(to 198)
  9   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      208 END_SEND  210 UNPACK_SEQUENCE(2)  214 STORE_FAST_STORE_FAST(reader, writer)
 10   writer.write(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
      216 LOAD_FAST_BORROW(writer)  218 LOAD_ATTR(write + NULL|self)  238 LOAD_CONST(b'GET / HTTP/1.1\r\nHost: localhost\r\n\r\n')
      240 CALL(1)  248 POP_TOP
 11   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      250 LOAD_FAST(self)  252 LOAD_ATTR(assertTrue + NULL|self)  272 LOAD_GLOBAL(asyncio)
      282 LOAD_ATTR(wait_for)  302 PUSH_NULL  304 LOAD_FAST_BORROW(reader)  306 LOAD_ATTR(read + NULL|self)
      326 CALL(0)  334 LOAD_SMALL_INT(1)  336 CALL(2)  344 GET_AWAITABLE(0)  346 LOAD_CONST(None)
 11   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      348 SEND(to 358)  352 YIELD_VALUE(1)  354 RESUME(3)  356 JUMP_BACKWARD_NO_INTERRUPT(to 348)
 11   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      358 END_SEND  360 LOAD_ATTR(startswith + NULL|self)  380 LOAD_CONST(b'HTTP/1.1 503')
      382 CALL(1)  390 CALL(1)  398 POP_TOP
 12   writer.close()
      400 LOAD_FAST_BORROW(writer)  402 LOAD_ATTR(close + NULL|self)  422 CALL(0)
      430 POP_TOP
  8   async with await listen(Routes()) as server:
      432 LOAD_CONST(None)  434 LOAD_CONST(None)  436 LOAD_CONST(None)  438 CALL(3)
      446 GET_AWAITABLE(2)  448 LOAD_CONST(None)
  8   async with await listen(Routes()) as server:
      450 SEND(to 460)  454 YIELD_VALUE(1)  456 RESUME(3)  458 JUMP_BACKWARD_NO_INTERRUPT(to 450)
  8   async with await listen(Routes()) as server:
      460 END_SEND  462 POP_TOP  464 LOAD_CONST(None)  466 RETURN_VALUE  468 CLEANUP_THROW
      470 JUMP_BACKWARD_NO_INTERRUPT(to 56)  472 CLEANUP_THROW  474 JUMP_BACKWARD_NO_INTERRUPT(to 90)
  9   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      476 CLEANUP_THROW  478 JUMP_BACKWARD_NO_INTERRUPT(to 208)
 11   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      480 CLEANUP_THROW  482 JUMP_BACKWARD_NO_INTERRUPT(to 358)
  8   async with await listen(Routes()) as server:
      484 CLEANUP_THROW  486 JUMP_BACKWARD_NO_INTERRUPT(to 460)  488 PUSH_EXC_INFO
      490 WITH_EXCEPT_START  492 GET_AWAITABLE(2)  494 LOAD_CONST(None)
  8   async with await listen(Routes()) as server:
      496 SEND(to 508)  500 YIELD_VALUE(1)  502 RESUME(3)  504 JUMP_BACKWARD_NO_INTERRUPT(to 496)
      506 CLEANUP_THROW
  8   async with await listen(Routes()) as server:
      508 END_SEND  510 TO_BOOL  518 POP_JUMP_IF_TRUE(to 526)  522 NOT_TAKEN  524 RERAISE(2)
  8   async with await listen(Routes()) as server:
      526 POP_TOP  528 POP_EXCEPT  530 POP_TOP  532 POP_TOP  534 POP_TOP  536 LOAD_CONST(None)
      538 RETURN_VALUE
  -   (compiler-generated)
      540 COPY(3)  542 POP_EXCEPT  544 RERAISE(1)  546 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      548 RERAISE(1)
```

#### `ProxyTest.test_post`

```text
 14   async def test_post(self):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 15   async def echo(reader, writer):
      6 LOAD_CONST(echo)  8 MAKE_FUNCTION  10 STORE_FAST(echo)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      12 LOAD_GLOBAL(asyncio)  22 LOAD_ATTR(start_server)  42 PUSH_NULL  44 LOAD_FAST_BORROW(echo)
      46 LOAD_CONST('127.0.0.1')  48 LOAD_SMALL_INT(0)  50 CALL(3)  58 GET_AWAITABLE(0)
      60 LOAD_CONST(None)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      62 SEND(to 72)  66 YIELD_VALUE(1)  68 RESUME(3)  70 JUMP_BACKWARD_NO_INTERRUPT(to 62)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      72 END_SEND  74 COPY(1)  76 LOAD_SPECIAL(__aexit__)  78 SWAP(2)  80 SWAP(3)  82 LOAD_SPECIAL(__aenter__)
      84 CALL(0)  92 GET_AWAITABLE(1)  94 LOAD_CONST(None)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      96 SEND(to 106)  100 YIELD_VALUE(1)  102 RESUME(3)  104 JUMP_BACKWARD_NO_INTERRUPT(to 96)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      106 END_SEND  108 STORE_FAST(backend)
 21   routes = Routes("least")
      110 LOAD_GLOBAL(Routes + NULL)  120 LOAD_CONST('least')  122 CALL(1)  130 STORE_FAST(routes)
 22   routes.update([backend.sockets[0].getsockname()[1]])
      132 LOAD_FAST_BORROW(routes)  134 LOAD_ATTR(update + NULL|self)  154 LOAD_FAST_BORROW(backend)
      156 LOAD_ATTR(sockets)  176 LOAD_SMALL_INT(0)  178 BINARY_OP([])  190 LOAD_ATTR(getsockname + NULL|self)
      210 CALL(0)  218 LOAD_SMALL_INT(1)  220 BINARY_OP([])  232 BUILD_LIST(1)  234 CALL(1)
      242 POP_TOP
 23   async with await listen(routes) as proxy:
      244 LOAD_GLOBAL(listen + NULL)  254 LOAD_FAST_BORROW(routes)  256 CALL(1)  264 GET_AWAITABLE(0)
      266 LOAD_CONST(None)
 23   async with await listen(routes) as proxy:
      268 SEND(to 278)  272 YIELD_VALUE(1)  274 RESUME(3)  276 JUMP_BACKWARD_NO_INTERRUPT(to 268)
 23   async with await listen(routes) as proxy:
      278 END_SEND  280 COPY(1)  282 LOAD_SPECIAL(__aexit__)  284 SWAP(2)  286 SWAP(3)
      288 LOAD_SPECIAL(__aenter__)  290 CALL(0)  298 GET_AWAITABLE(1)  300 LOAD_CONST(None)
 23   async with await listen(routes) as proxy:
      302 SEND(to 312)  306 YIELD_VALUE(1)  308 RESUME(3)  310 JUMP_BACKWARD_NO_INTERRUPT(to 302)
 23   async with await listen(routes) as proxy:
      312 END_SEND  314 STORE_FAST(proxy)
 24   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      316 LOAD_GLOBAL(asyncio)  326 LOAD_ATTR(open_connection)  346 PUSH_NULL  348 LOAD_FAST_BORROW(proxy)
      350 LOAD_ATTR(sockets)  370 LOAD_SMALL_INT(0)  372 BINARY_OP([])  384 LOAD_ATTR(getsockname + NULL|self)
      404 CALL(0)  412 PUSH_NULL  414 CALL_FUNCTION_EX  416 GET_AWAITABLE(0)  418 LOAD_CONST(None)
 24   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      420 SEND(to 430)  424 YIELD_VALUE(1)  426 RESUME(3)  428 JUMP_BACKWARD_NO_INTERRUPT(to 420)
 24   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      430 END_SEND  432 UNPACK_SEQUENCE(2)  436 STORE_FAST_STORE_FAST(reader, writer)
 25   writer.write(b"POST / HTTP/1.1\r\nHost: local\r\nContent-Length: 3\r\n\r\nabc")
      438 LOAD_FAST_BORROW(writer)  440 LOAD_ATTR(write + NULL|self)  460 LOAD_CONST(b'POST / HTTP/1.1\r\nHost: local\r\nContent-Length: 3\r\n\r\nabc')
      462 CALL(1)  470 POP_TOP
 26   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      472 LOAD_FAST(self)  474 LOAD_ATTR(assertTrue + NULL|self)  494 LOAD_GLOBAL(asyncio)
      504 LOAD_ATTR(wait_for)  524 PUSH_NULL  526 LOAD_FAST_BORROW(reader)  528 LOAD_ATTR(read + NULL|self)
      548 CALL(0)  556 LOAD_SMALL_INT(2)  558 CALL(2)  566 GET_AWAITABLE(0)  568 LOAD_CONST(None)
 26   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      570 SEND(to 580)  574 YIELD_VALUE(1)  576 RESUME(3)  578 JUMP_BACKWARD_NO_INTERRUPT(to 570)
 26   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      580 END_SEND  582 LOAD_ATTR(endswith + NULL|self)  602 LOAD_CONST(b'3\r\nabc\r\n0\r\n\r\n')
      604 CALL(1)  612 CALL(1)  620 POP_TOP
 27   writer.close()
      622 LOAD_FAST_BORROW(writer)  624 LOAD_ATTR(close + NULL|self)  644 CALL(0)
      652 POP_TOP
 28   self.assertFalse(routes.active)
      654 LOAD_FAST_BORROW(self)  656 LOAD_ATTR(assertFalse + NULL|self)  676 LOAD_FAST_BORROW(routes)
      678 LOAD_ATTR(active)  698 CALL(1)  706 POP_TOP
 23   async with await listen(routes) as proxy:
      708 LOAD_CONST(None)  710 LOAD_CONST(None)  712 LOAD_CONST(None)  714 CALL(3)
      722 GET_AWAITABLE(2)  724 LOAD_CONST(None)
 23   async with await listen(routes) as proxy:
      726 SEND(to 736)  730 YIELD_VALUE(1)  732 RESUME(3)  734 JUMP_BACKWARD_NO_INTERRUPT(to 726)
 23   async with await listen(routes) as proxy:
      736 END_SEND  738 POP_TOP
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      740 LOAD_CONST(None)  742 LOAD_CONST(None)  744 LOAD_CONST(None)  746 CALL(3)
      754 GET_AWAITABLE(2)  756 LOAD_CONST(None)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      758 SEND(to 768)  762 YIELD_VALUE(1)  764 RESUME(3)  766 JUMP_BACKWARD_NO_INTERRUPT(to 758)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      768 END_SEND  770 POP_TOP  772 LOAD_CONST(None)  774 RETURN_VALUE  776 CLEANUP_THROW
      778 EXTENDED_ARG(1)  780 JUMP_BACKWARD_NO_INTERRUPT(to 72)  782 CLEANUP_THROW
      784 EXTENDED_ARG(1)  786 JUMP_BACKWARD_NO_INTERRUPT(to 106)
 23   async with await listen(routes) as proxy:
      788 CLEANUP_THROW  790 EXTENDED_ARG(1)  792 JUMP_BACKWARD_NO_INTERRUPT(to 278)
      794 CLEANUP_THROW  796 JUMP_BACKWARD_NO_INTERRUPT(to 312)
 24   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      798 CLEANUP_THROW  800 JUMP_BACKWARD_NO_INTERRUPT(to 430)
 26   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      802 CLEANUP_THROW  804 JUMP_BACKWARD_NO_INTERRUPT(to 580)
 23   async with await listen(routes) as proxy:
      806 CLEANUP_THROW  808 JUMP_BACKWARD_NO_INTERRUPT(to 736)  810 PUSH_EXC_INFO
      812 WITH_EXCEPT_START  814 GET_AWAITABLE(2)  816 LOAD_CONST(None)
 23   async with await listen(routes) as proxy:
      818 SEND(to 830)  822 YIELD_VALUE(1)  824 RESUME(3)  826 JUMP_BACKWARD_NO_INTERRUPT(to 818)
      828 CLEANUP_THROW
 23   async with await listen(routes) as proxy:
      830 END_SEND  832 TO_BOOL  840 POP_JUMP_IF_TRUE(to 848)  844 NOT_TAKEN  846 RERAISE(2)
 23   async with await listen(routes) as proxy:
      848 POP_TOP  850 POP_EXCEPT  852 POP_TOP  854 POP_TOP  856 POP_TOP  858 JUMP_BACKWARD_NO_INTERRUPT(to 740)
  -   (compiler-generated)
      860 COPY(3)  862 POP_EXCEPT  864 RERAISE(1)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      866 CLEANUP_THROW  868 JUMP_BACKWARD_NO_INTERRUPT(to 768)  870 PUSH_EXC_INFO
      872 WITH_EXCEPT_START  874 GET_AWAITABLE(2)  876 LOAD_CONST(None)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      878 SEND(to 890)  882 YIELD_VALUE(1)  884 RESUME(3)  886 JUMP_BACKWARD_NO_INTERRUPT(to 878)
      888 CLEANUP_THROW
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      890 END_SEND  892 TO_BOOL  900 POP_JUMP_IF_TRUE(to 908)  904 NOT_TAKEN  906 RERAISE(2)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      908 POP_TOP  910 POP_EXCEPT  912 POP_TOP  914 POP_TOP  916 POP_TOP  918 LOAD_CONST(None)
      920 RETURN_VALUE
  -   (compiler-generated)
      922 COPY(3)  924 POP_EXCEPT  926 RERAISE(1)  928 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      930 RERAISE(1)
```

#### `ProxyTest.test_post.<locals>.echo`

```text
 15   async def echo(reader, writer):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 16   await reader.readuntil(b"\r\n\r\n")
      6 LOAD_FAST_BORROW(reader)  8 LOAD_ATTR(readuntil + NULL|self)  28 LOAD_CONST(b'\r\n\r\n')
      30 CALL(1)  38 GET_AWAITABLE(0)  40 LOAD_CONST(None)
 16   await reader.readuntil(b"\r\n\r\n")
      42 SEND(to 52)  46 YIELD_VALUE(1)  48 RESUME(3)  50 JUMP_BACKWARD_NO_INTERRUPT(to 42)
 16   await reader.readuntil(b"\r\n\r\n")
      52 END_SEND  54 POP_TOP
 17   body = await reader.readexactly(3)
      56 LOAD_FAST_BORROW(reader)  58 LOAD_ATTR(readexactly + NULL|self)  78 LOAD_SMALL_INT(3)
      80 CALL(1)  88 GET_AWAITABLE(0)  90 LOAD_CONST(None)
 17   body = await reader.readexactly(3)
      92 SEND(to 102)  96 YIELD_VALUE(1)  98 RESUME(3)  100 JUMP_BACKWARD_NO_INTERRUPT(to 92)
 17   body = await reader.readexactly(3)
      102 END_SEND  104 STORE_FAST(body)
 18   writer.write(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n3\r\n" + body + b"\r\n0\r\n\r\n")
      106 LOAD_FAST_BORROW(writer)  108 LOAD_ATTR(write + NULL|self)  128 LOAD_CONST(b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n3\r\n')
      130 LOAD_FAST_BORROW(body)  132 BINARY_OP(+)  144 LOAD_CONST(b'\r\n0\r\n\r\n')
      146 BINARY_OP(+)  158 CALL(1)  166 POP_TOP
 19   writer.close()
      168 LOAD_FAST_BORROW(writer)  170 LOAD_ATTR(close + NULL|self)  190 CALL(0)
      198 POP_TOP  200 LOAD_CONST(None)  202 RETURN_VALUE
 16   await reader.readuntil(b"\r\n\r\n")
      204 CLEANUP_THROW  206 JUMP_BACKWARD_NO_INTERRUPT(to 52)
 17   body = await reader.readexactly(3)
      208 CLEANUP_THROW  210 JUMP_BACKWARD_NO_INTERRUPT(to 102)
  -   (compiler-generated)
      212 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  214 RERAISE(1)
```

#### `ProxyTest.test_sticky_removal`

```text
  -   (compiler-generated)
      0 MAKE_CELL(routes)
 30   def test_sticky_removal(self):
      2 RESUME(0)
 31   routes = Routes("sticky")
      4 LOAD_GLOBAL(Routes + NULL)  14 LOAD_CONST('sticky')  16 CALL(1)  24 STORE_DEREF(routes)
 32   def assignments(ports):
      26 LOAD_FAST_BORROW(routes)  28 BUILD_TUPLE(1)  30 LOAD_CONST(assignments)  32 MAKE_FUNCTION
      34 SET_FUNCTION_ATTRIBUTE(closure)  36 STORE_FAST(assignments)
 40   before = assignments([8001, 8002, 8003])
      38 LOAD_FAST_BORROW(assignments)  40 PUSH_NULL  42 BUILD_LIST(0)  44 LOAD_CONST((8001, 8002, 8003))
      46 LIST_EXTEND(1)  48 CALL(1)  56 STORE_FAST(before)
 41   after = assignments([8001, 8003])
      58 LOAD_FAST_BORROW(assignments)  60 PUSH_NULL  62 LOAD_CONST(8001)  64 LOAD_CONST(8003)
      66 BUILD_LIST(2)  68 CALL(1)  76 STORE_FAST(after)
 42   self.assertEqual(set(before), {8001, 8002, 8003})
      78 LOAD_FAST_BORROW(self)  80 LOAD_ATTR(assertEqual + NULL|self)  100 LOAD_GLOBAL(set + NULL)
      110 LOAD_FAST_BORROW(before)  112 CALL(1)  120 BUILD_SET(0)  122 LOAD_CONST(frozenset({8001, 8002, 8003}))
      124 SET_UPDATE(1)  126 CALL(2)  134 POP_TOP
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      136 LOAD_FAST(self)  138 LOAD_ATTR(assertTrue + NULL|self)  158 LOAD_GLOBAL(all)
      168 COPY(1)  170 LOAD_COMMON_CONSTANT(<built-in function all>)  172 IS_OP(is)
      174 POP_JUMP_IF_FALSE(to 276)  178 NOT_TAKEN  180 POP_TOP  182 LOAD_CONST(<genexpr>)
      184 MAKE_FUNCTION  186 LOAD_GLOBAL(zip + NULL)  196 LOAD_FAST_BORROW_LOAD_FAST_BORROW(before, after)
      198 CALL(2)  206 GET_ITER  208 CALL(0)
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      216 FOR_ITER(to 256)  220 TO_BOOL  228 POP_JUMP_IF_FALSE(to 238)  232 NOT_TAKEN
      234 JUMP_BACKWARD(to 216)
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      238 POP_ITER  240 LOAD_CONST(False)  242 CALL(1)  250 POP_TOP  252 LOAD_CONST(None)
      254 RETURN_VALUE
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      256 END_FOR  258 POP_ITER  260 LOAD_CONST(True)  262 CALL(1)  270 POP_TOP  272 LOAD_CONST(None)
      274 RETURN_VALUE
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      276 PUSH_NULL  278 LOAD_CONST(<genexpr>)  280 MAKE_FUNCTION  282 LOAD_GLOBAL(zip + NULL)
      292 LOAD_FAST_BORROW_LOAD_FAST_BORROW(before, after)  294 CALL(2)  302 GET_ITER
      304 CALL(0)  312 CALL(1)  320 CALL(1)  328 POP_TOP  330 LOAD_CONST(None)  332 RETURN_VALUE
```

#### `ProxyTest.test_sticky_removal.<locals>.assignments`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 32   def assignments(ports):
      2 RESUME(0)
 33   routes.update(ports)
      4 LOAD_DEREF(routes)  6 LOAD_ATTR(update + NULL|self)  26 LOAD_FAST_BORROW(ports)
      28 CALL(1)  36 POP_TOP
 34   chosen = []
      38 BUILD_LIST(0)  40 STORE_FAST(chosen)
 35   for i in range(1000):
      42 LOAD_GLOBAL(range + NULL)  52 LOAD_CONST(1000)  54 CALL(1)  62 GET_ITER
 35   for i in range(1000):
      64 FOR_ITER(to 226)  68 STORE_FAST(i)
 36   port = routes.choose({b"x-session": str(i).encode()})
      70 LOAD_DEREF(routes)  72 LOAD_ATTR(choose + NULL|self)  92 LOAD_CONST(b'x-session')
      94 LOAD_GLOBAL(str + NULL)  104 LOAD_FAST_BORROW(i)  106 CALL(1)  114 LOAD_ATTR(encode + NULL|self)
      134 CALL(0)  142 BUILD_MAP(1)  144 CALL(1)  152 STORE_FAST(port)
 37   chosen.append(port)
      154 LOAD_FAST_BORROW(chosen)  156 LOAD_ATTR(append + NULL|self)  176 LOAD_FAST_BORROW(port)
      178 CALL(1)  186 POP_TOP
 38   routes.finish(port)
      188 LOAD_DEREF(routes)  190 LOAD_ATTR(finish + NULL|self)  210 LOAD_FAST_BORROW(port)
      212 CALL(1)  220 POP_TOP  222 JUMP_BACKWARD(to 64)
 35   for i in range(1000):
      226 END_FOR  228 POP_ITER
 39   return chosen
      230 LOAD_FAST_BORROW(chosen)  232 RETURN_VALUE
```

#### `ProxyTest.test_sticky_removal.<locals>.<genexpr>`

```text
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      8 FOR_ITER(to 60)  12 UNPACK_SEQUENCE(2)  16 STORE_FAST_STORE_FAST(a, b)  18 LOAD_FAST_BORROW(a)
      20 LOAD_CONST(8002)  22 COMPARE_OP(==)  26 COPY(1)  28 TO_BOOL  36 POP_JUMP_IF_TRUE(to 50)
      40 NOT_TAKEN  42 POP_TOP  44 LOAD_FAST_BORROW_LOAD_FAST_BORROW(a, b)  46 COMPARE_OP(==)
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      50 YIELD_VALUE(0)  52 RESUME(5)  54 POP_TOP  56 JUMP_BACKWARD(to 8)
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      60 END_FOR  62 POP_ITER  64 LOAD_CONST(None)  66 RETURN_VALUE
  -   (compiler-generated)
      68 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  70 RERAISE(1)
```

#### `ProxyTest.test_refill`

```text
 45   def test_refill(self):
      0 RESUME(0)
 46   from unittest.mock import patch
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(('patch',))  6 IMPORT_NAME(unittest.mock)
      8 IMPORT_FROM(patch)  10 STORE_FAST(patch)  12 POP_TOP
 47   buckets = Routes(rate=2).buckets
      14 LOAD_GLOBAL(Routes + NULL)  24 LOAD_SMALL_INT(2)  26 LOAD_CONST(('rate',))
      28 CALL_KW(1)  36 LOAD_ATTR(buckets)  56 STORE_FAST(buckets)
 48   with patch("minikube_py.proxy.limits.monotonic", return_value=0) as clock:
      58 LOAD_FAST_BORROW(patch)  60 PUSH_NULL  62 LOAD_CONST('minikube_py.proxy.limits.monotonic')
      64 LOAD_SMALL_INT(0)  66 LOAD_CONST(('return_value',))  68 CALL_KW(2)  76 COPY(1)
      78 LOAD_SPECIAL(__exit__)  80 SWAP(2)  82 SWAP(3)  84 LOAD_SPECIAL(__enter__)
      86 CALL(0)  94 STORE_FAST(clock)
 49   self.assertEqual([buckets.allow("a") for _ in range(3)], [True, True, False])
      96 LOAD_FAST(self)  98 LOAD_ATTR(assertEqual + NULL|self)  118 LOAD_GLOBAL(range + NULL)
      128 LOAD_SMALL_INT(3)  130 CALL(1)  138 GET_ITER  140 LOAD_FAST_AND_CLEAR(_)  142 SWAP(2)
      144 BUILD_LIST(0)  146 SWAP(2)
 49   self.assertEqual([buckets.allow("a") for _ in range(3)], [True, True, False])
      148 FOR_ITER(to 190)  152 STORE_FAST_LOAD_FAST(_, buckets)  154 LOAD_ATTR(allow + NULL|self)
      174 LOAD_CONST('a')  176 CALL(1)  184 LIST_APPEND(2)  186 JUMP_BACKWARD(to 148)
 49   self.assertEqual([buckets.allow("a") for _ in range(3)], [True, True, False])
      190 END_FOR  192 POP_ITER  194 SWAP(2)  196 STORE_FAST(_)  198 BUILD_LIST(0)  200 LOAD_CONST((True, True, False))
      202 LIST_EXTEND(1)  204 CALL(2)  212 POP_TOP
 50   self.assertTrue(buckets.allow("b"))
      214 LOAD_FAST_BORROW(self)  216 LOAD_ATTR(assertTrue + NULL|self)  236 LOAD_FAST_BORROW(buckets)
      238 LOAD_ATTR(allow + NULL|self)  258 LOAD_CONST('b')  260 CALL(1)  268 CALL(1)
      276 POP_TOP
 51   clock.return_value = 0.49
      278 LOAD_CONST(0.49)  280 LOAD_FAST_BORROW(clock)  282 STORE_ATTR(return_value)
 52   self.assertFalse(buckets.allow("a"))
      292 LOAD_FAST_BORROW(self)  294 LOAD_ATTR(assertFalse + NULL|self)  314 LOAD_FAST_BORROW(buckets)
      316 LOAD_ATTR(allow + NULL|self)  336 LOAD_CONST('a')  338 CALL(1)  346 CALL(1)
      354 POP_TOP
 53   clock.return_value = 0.5
      356 LOAD_CONST(0.5)  358 LOAD_FAST_BORROW(clock)  360 STORE_ATTR(return_value)
 54   self.assertTrue(buckets.allow("a"))
      370 LOAD_FAST_BORROW(self)  372 LOAD_ATTR(assertTrue + NULL|self)  392 LOAD_FAST_BORROW(buckets)
      394 LOAD_ATTR(allow + NULL|self)  414 LOAD_CONST('a')  416 CALL(1)  424 CALL(1)
      432 POP_TOP
 48   with patch("minikube_py.proxy.limits.monotonic", return_value=0) as clock:
      434 LOAD_CONST(None)  436 LOAD_CONST(None)  438 LOAD_CONST(None)  440 CALL(3)
      448 POP_TOP  450 LOAD_CONST(None)  452 RETURN_VALUE
  -   (compiler-generated)
      454 SWAP(2)  456 POP_TOP
 49   self.assertEqual([buckets.allow("a") for _ in range(3)], [True, True, False])
      458 SWAP(2)  460 STORE_FAST(_)  462 RERAISE(0)
 48   with patch("minikube_py.proxy.limits.monotonic", return_value=0) as clock:
      464 PUSH_EXC_INFO  466 WITH_EXCEPT_START  468 TO_BOOL  476 POP_JUMP_IF_TRUE(to 484)
      480 NOT_TAKEN  482 RERAISE(2)
 48   with patch("minikube_py.proxy.limits.monotonic", return_value=0) as clock:
      484 POP_TOP  486 POP_EXCEPT  488 POP_TOP  490 POP_TOP  492 POP_TOP  494 LOAD_CONST(None)
      496 RETURN_VALUE
  -   (compiler-generated)
      498 COPY(3)  500 POP_EXCEPT  502 RERAISE(1)
```
