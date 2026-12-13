# 027 — Reuse one idle HTTP connection per eligible backend

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `0f3eca5`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/027-perf-pool.md`.

- `minikube_py/proxy/routing.py` at blob `ba38eaf769fa1bdfae2d8346d16ebe50a15009da`
- `minikube_py/proxy/server.py` at blob `3b46c2d0410a4f77912b86b3174c3ee8ae24f9fc`
- `test_proxy.py` at blob `bb870b13f0cde7f9a19153a7818cb85bf18cd5ee`

`python3 -m unittest -v test_cluster test_proxy test_framing` passed nine checks. Two clients shared one backend connection in all 50 benchmark trials. Timed two-request fixtures averaged about 2.11 ms.

One operation starts an event loop, listener and HTTP/1.1 fixture, serves
two GETs and closes them down. Times are converted from rounded timeit
millisecond output. They include startup and network waits. This confirms
reuse but cannot quantify the speedup over new connections. Idle storage
is bounded by the number of ready ports. Each lookup uses a dictionary.

[Step-by-step explanation](027-explain-pool.md)

### Reproduce the measurement

```sh
python3 -m timeit -n 5 -r 10 -v -s 'from test_proxy import ProxyTest; import asyncio' 'asyncio.run(ProxyTest().test_reuse())'
```

Batch times in nanoseconds, including one initial warm-up excluded from the calculations, were 10700000, 9610000, 9720000, 9480000, 9580000, 10200000, 9840000, 10300000, 12800000, 13200000. Each batch ran 5 operation(s).

- Mean = 94730000 / 45 = **2105111.11 ns/op**.
- Idealized target under best observed conditions = 9480000 / 5 = 1896000.00 ns/op. Gap = 209111.11 ns/op (11.03%).
- Practical third-fastest batch = 9610000 / 5 = 1922000.00 ns/op. Gap = 183111.11 ns/op (9.53%).

Each percentage is (mean / target − 1) × 100. Three batches reached the practical target. The idealized estimate assumes the fastest batch could be sustained. This finite run cannot establish a physical limit.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/proxy/routing.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   from time import monotonic
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(('monotonic',))  6 IMPORT_NAME(time)  8 IMPORT_FROM(monotonic)
      10 STORE_NAME(monotonic)  12 POP_TOP
  2   from collections import deque, defaultdict
      14 LOAD_SMALL_INT(0)  16 LOAD_CONST(('deque', 'defaultdict'))  18 IMPORT_NAME(collections)
      20 IMPORT_FROM(deque)  22 STORE_NAME(deque)  24 IMPORT_FROM(defaultdict)  26 STORE_NAME(defaultdict)
      28 POP_TOP
  3   from bisect import bisect_left
      30 LOAD_SMALL_INT(0)  32 LOAD_CONST(('bisect_left',))  34 IMPORT_NAME(bisect)
      36 IMPORT_FROM(bisect_left)  38 STORE_NAME(bisect_left)  40 POP_TOP
  4   from collections import Counter
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(('Counter',))  46 IMPORT_NAME(collections)
      48 IMPORT_FROM(Counter)  50 STORE_NAME(Counter)  52 POP_TOP
  5   from hashlib import blake2b
      54 LOAD_SMALL_INT(0)  56 LOAD_CONST(('blake2b',))  58 IMPORT_NAME(hashlib)  60 IMPORT_FROM(blake2b)
      62 STORE_NAME(blake2b)  64 POP_TOP
  6   from minikube_py.proxy.limits import Buckets
      66 LOAD_SMALL_INT(0)  68 LOAD_CONST(('Buckets',))  70 IMPORT_NAME(minikube_py.proxy.limits)
      72 IMPORT_FROM(Buckets)  74 STORE_NAME(Buckets)  76 POP_TOP
  9   def digest(data):
      78 LOAD_CONST(digest)  80 MAKE_FUNCTION  82 STORE_NAME(digest)
 13   class Routes:
      84 LOAD_BUILD_CLASS  86 PUSH_NULL  88 LOAD_CONST(Routes)  90 MAKE_FUNCTION  92 LOAD_CONST('Routes')
      94 CALL(2)  102 STORE_NAME(Routes)  104 LOAD_CONST(None)  106 RETURN_VALUE
```

#### `digest`

```text
  9   def digest(data):
      0 RESUME(0)
 10   return blake2b(data, digest_size=8).digest()
      2 LOAD_GLOBAL(blake2b + NULL)  12 LOAD_FAST_BORROW(data)  14 LOAD_SMALL_INT(8)
      16 LOAD_CONST(('digest_size',))  18 CALL_KW(2)  26 LOAD_ATTR(digest + NULL|self)
      46 CALL(0)  54 RETURN_VALUE
```

#### `Routes`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 13   class Routes:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Routes')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(13)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 14   def __init__(self, policy="round", rate=0):
      20 LOAD_CONST(('round', 0))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION  26 SET_FUNCTION_ATTRIBUTE(defaults)
      28 STORE_NAME(__init__)
 24   def discard(self, port):
      30 LOAD_CONST(discard)  32 MAKE_FUNCTION  34 STORE_NAME(discard)
 30   def update(self, ports):
      36 LOAD_CONST(update)  38 MAKE_FUNCTION  40 STORE_NAME(update)
 43   def choose(self, headers):
      42 LOAD_CONST(choose)  44 MAKE_FUNCTION  46 STORE_NAME(choose)
 68   def finish(self, port, failed=False):
      48 LOAD_CONST((False,))  50 LOAD_CONST(finish)  52 MAKE_FUNCTION  54 SET_FUNCTION_ATTRIBUTE(defaults)
      56 STORE_NAME(finish)  58 LOAD_CONST(('active', 'buckets', 'idle', 'policy', 'ports', 'recent', 'retry', 'ring', 'turn'))
      60 STORE_NAME(__static_attributes__)  62 LOAD_FAST_BORROW(__classdict__)  64 STORE_NAME(__classdictcell__)
      66 LOAD_CONST(None)  68 RETURN_VALUE
```

#### `Routes.__init__`

```text
 14   def __init__(self, policy="round", rate=0):
      0 RESUME(0)
 15   self.buckets = Buckets(rate)
      2 LOAD_GLOBAL(Buckets + NULL)  12 LOAD_FAST_BORROW(rate)  14 CALL(1)  22 LOAD_FAST_BORROW(self)
      24 STORE_ATTR(buckets)
 16   self.policy = policy
      34 LOAD_FAST_BORROW_LOAD_FAST_BORROW(policy, self)  36 STORE_ATTR(policy)
 17   self.ports = []
      46 BUILD_LIST(0)  48 LOAD_FAST_BORROW(self)  50 STORE_ATTR(ports)
 18   self.active = Counter()
      60 LOAD_GLOBAL(Counter + NULL)  70 CALL(0)  78 LOAD_FAST_BORROW(self)  80 STORE_ATTR(active)
 19   self.turn = 0
      90 LOAD_SMALL_INT(0)  92 LOAD_FAST_BORROW(self)  94 STORE_ATTR(turn)
 20   self.recent = defaultdict(lambda: deque(maxlen=5))
      104 LOAD_GLOBAL(defaultdict + NULL)  114 LOAD_CONST(<lambda>)  116 MAKE_FUNCTION
      118 CALL(1)  126 LOAD_FAST_BORROW(self)  128 STORE_ATTR(recent)
 21   self.retry = {}
      138 BUILD_MAP(0)  140 LOAD_FAST_BORROW(self)  142 STORE_ATTR(retry)
 22   self.idle = {}
      152 BUILD_MAP(0)  154 LOAD_FAST_BORROW(self)  156 STORE_ATTR(idle)  166 LOAD_CONST(None)
      168 RETURN_VALUE
```

#### `Routes.__init__.<locals>.<lambda>`

```text
 20   self.recent = defaultdict(lambda: deque(maxlen=5))
      0 RESUME(0)  2 LOAD_GLOBAL(deque + NULL)  12 LOAD_SMALL_INT(5)  14 LOAD_CONST(('maxlen',))
      16 CALL_KW(1)  24 RETURN_VALUE
```

#### `Routes.discard`

```text
 24   def discard(self, port):
      0 RESUME(0)
 25   if port in self.idle:
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, self)  4 LOAD_ATTR(idle)  24 CONTAINS_OP(in)
      28 POP_JUMP_IF_FALSE(to 162)  32 NOT_TAKEN
 26   _, writer, timer = self.idle.pop(port)
      34 LOAD_FAST_BORROW(self)  36 LOAD_ATTR(idle)  56 LOAD_ATTR(pop + NULL|self)
      76 LOAD_FAST_BORROW(port)  78 CALL(1)  86 UNPACK_SEQUENCE(3)  90 STORE_FAST_STORE_FAST(_, writer)
      92 STORE_FAST(timer)
 27   timer.cancel()
      94 LOAD_FAST_BORROW(timer)  96 LOAD_ATTR(cancel + NULL|self)  116 CALL(0)  124 POP_TOP
 28   writer.close()
      126 LOAD_FAST_BORROW(writer)  128 LOAD_ATTR(close + NULL|self)  148 CALL(0)
      156 POP_TOP  158 LOAD_CONST(None)  160 RETURN_VALUE
 25   if port in self.idle:
      162 LOAD_CONST(None)  164 RETURN_VALUE
```

#### `Routes.update`

```text
 30   def update(self, ports):
      0 RESUME(0)
 31   if self.ports == ports:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(ports)  24 LOAD_FAST_BORROW(ports)  26 COMPARE_OP(bool(==))
      30 POP_JUMP_IF_FALSE(to 40)  34 NOT_TAKEN
 32   return
      36 LOAD_CONST(None)  38 RETURN_VALUE
 33   self.ports = list(ports)
      40 LOAD_GLOBAL(list + NULL)  50 LOAD_FAST_BORROW(ports)  52 CALL(1)  60 LOAD_FAST_BORROW(self)
      62 STORE_ATTR(ports)
 34   for port in self.idle.keys() - set(ports):
      72 LOAD_FAST_BORROW(self)  74 LOAD_ATTR(idle)  94 LOAD_ATTR(keys + NULL|self)
      114 CALL(0)  122 LOAD_GLOBAL(set + NULL)  132 LOAD_FAST_BORROW(ports)  134 CALL(1)
      142 BINARY_OP(-)  154 GET_ITER
 34   for port in self.idle.keys() - set(ports):
      156 FOR_ITER(to 200)  160 STORE_FAST(port)
 35   self.discard(port)
      162 LOAD_FAST_BORROW(self)  164 LOAD_ATTR(discard + NULL|self)  184 LOAD_FAST_BORROW(port)
      186 CALL(1)  194 POP_TOP  196 JUMP_BACKWARD(to 156)
 34   for port in self.idle.keys() - set(ports):
      200 END_FOR  202 POP_ITER
 36   for port in self.recent.keys() - set(ports):
      204 LOAD_FAST_BORROW(self)  206 LOAD_ATTR(recent)  226 LOAD_ATTR(keys + NULL|self)
      246 CALL(0)  254 LOAD_GLOBAL(set + NULL)  264 LOAD_FAST_BORROW(ports)  266 CALL(1)
      274 BINARY_OP(-)  286 GET_ITER
 36   for port in self.recent.keys() - set(ports):
      288 FOR_ITER(to 380)  292 STORE_FAST(port)
 37   del self.recent[port]
      294 LOAD_FAST_BORROW(self)  296 LOAD_ATTR(recent)  316 LOAD_FAST_BORROW(port)
      318 DELETE_SUBSCR
 38   self.retry.pop(port, None)
      320 LOAD_FAST_BORROW(self)  322 LOAD_ATTR(retry)  342 LOAD_ATTR(pop + NULL|self)
      362 LOAD_FAST_BORROW(port)  364 LOAD_CONST(None)  366 CALL(2)  374 POP_TOP  376 JUMP_BACKWARD(to 288)
 36   for port in self.recent.keys() - set(ports):
      380 END_FOR  382 POP_ITER
 39   if self.policy == "sticky":
      384 LOAD_FAST_BORROW(self)  386 LOAD_ATTR(policy)  406 LOAD_CONST('sticky')
      408 COMPARE_OP(bool(==))  412 POP_JUMP_IF_FALSE(to 468)  416 NOT_TAKEN
 40   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      418 LOAD_GLOBAL(sorted + NULL)  428 LOAD_CONST(<genexpr>)  430 MAKE_FUNCTION
 41   for port in ports for i in range(100))
      432 LOAD_FAST_BORROW(ports)  434 GET_ITER
 40   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      436 CALL(0)  444 CALL(1)  452 LOAD_FAST_BORROW(self)  454 STORE_ATTR(ring)  464 LOAD_CONST(None)
      466 RETURN_VALUE
 39   if self.policy == "sticky":
      468 LOAD_CONST(None)  470 RETURN_VALUE
```

#### `Routes.update.<locals>.<genexpr>`

```text
 40   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 41   for port in ports for i in range(100))
      8 FOR_ITER(to 122)  12 STORE_FAST(port)  14 LOAD_GLOBAL(range + NULL)  24 LOAD_SMALL_INT(100)
      26 CALL(1)  34 GET_ITER
 41   for port in ports for i in range(100))
      36 FOR_ITER(to 114)  40 STORE_FAST(i)
 40   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      42 LOAD_GLOBAL(digest + NULL)  52 LOAD_FAST_BORROW(port)  54 FORMAT_SIMPLE  56 LOAD_CONST('/')
      58 LOAD_FAST_BORROW(i)  60 FORMAT_SIMPLE  62 BUILD_STRING(3)  64 LOAD_ATTR(encode + NULL|self)
      84 CALL(0)  92 CALL(1)  100 LOAD_FAST_BORROW(port)  102 BUILD_TUPLE(2)  104 YIELD_VALUE(0)
      106 RESUME(5)  108 POP_TOP  110 JUMP_BACKWARD(to 36)
 41   for port in ports for i in range(100))
      114 END_FOR  116 POP_ITER
 40   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      118 JUMP_BACKWARD(to 8)
 41   for port in ports for i in range(100))
      122 END_FOR  124 POP_ITER  126 LOAD_CONST(None)  128 RETURN_VALUE
  -   (compiler-generated)
      130 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  132 RERAISE(1)
```

#### `Routes.choose`

```text
 43   def choose(self, headers):
      0 RESUME(0)
 44   if not self.ports:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(ports)  24 TO_BOOL  32 POP_JUMP_IF_TRUE(to 42)
      36 NOT_TAKEN
 45   return None
      38 LOAD_CONST(None)  40 RETURN_VALUE
 46   start = self.turn % len(self.ports)
      42 LOAD_FAST_BORROW(self)  44 LOAD_ATTR(turn)  64 LOAD_GLOBAL(len + NULL)  74 LOAD_FAST_BORROW(self)
      76 LOAD_ATTR(ports)  96 CALL(1)  104 BINARY_OP(%)  116 STORE_FAST(start)
 47   self.turn += 1
      118 LOAD_FAST_BORROW(self)  120 COPY(1)  122 LOAD_ATTR(turn)  142 LOAD_SMALL_INT(1)
      144 BINARY_OP(+=)  156 SWAP(2)  158 STORE_ATTR(turn)
 48   port = self.ports[start]
      168 LOAD_FAST_BORROW(self)  170 LOAD_ATTR(ports)  190 LOAD_FAST_BORROW(start)
      192 BINARY_OP([])  204 STORE_FAST(port)
 49   if self.policy == "least":
      206 LOAD_FAST_BORROW(self)  208 LOAD_ATTR(policy)  228 LOAD_CONST('least')  230 COMPARE_OP(bool(==))
      234 POP_JUMP_IF_FALSE(to 374)  238 NOT_TAKEN
 50   order = self.ports[start:] + self.ports[:start]
      240 LOAD_FAST_BORROW(self)  242 LOAD_ATTR(ports)  262 LOAD_FAST_BORROW(start)
      264 LOAD_CONST(None)  266 BINARY_SLICE  268 LOAD_FAST_BORROW(self)  270 LOAD_ATTR(ports)
      290 LOAD_CONST(None)  292 LOAD_FAST_BORROW(start)  294 BINARY_SLICE  296 BINARY_OP(+)
      308 STORE_FAST(order)
 51   port = min(order, key=self.active.__getitem__)
      310 LOAD_GLOBAL(min + NULL)  320 LOAD_FAST_BORROW_LOAD_FAST_BORROW(order, self)
      322 LOAD_ATTR(active)  342 LOAD_ATTR(__getitem__)  362 LOAD_CONST(('key',))
      364 CALL_KW(2)  372 STORE_FAST(port)
 52   if self.policy == "sticky" and b"x-session" in headers:
      374 LOAD_FAST_BORROW(self)  376 LOAD_ATTR(policy)  396 LOAD_CONST('sticky')
      398 COMPARE_OP(bool(==))  402 POP_JUMP_IF_FALSE(to 604)  406 NOT_TAKEN  408 LOAD_CONST(b'x-session')
      410 LOAD_FAST_BORROW(headers)  412 CONTAINS_OP(in)  416 POP_JUMP_IF_FALSE(to 604)
      420 NOT_TAKEN
 53   index = bisect_left(self.ring, (digest(headers[b"x-session"]),))
      422 LOAD_GLOBAL(bisect_left + NULL)  432 LOAD_FAST_BORROW(self)  434 LOAD_ATTR(ring)
      454 LOAD_GLOBAL(digest + NULL)  464 LOAD_FAST_BORROW(headers)  466 LOAD_CONST(b'x-session')
      468 BINARY_OP([])  480 CALL(1)  488 BUILD_TUPLE(1)  490 CALL(2)  498 STORE_FAST(index)
 54   port = self.ring[index % len(self.ring)][1]
      500 LOAD_FAST_BORROW(self)  502 LOAD_ATTR(ring)  522 LOAD_FAST_BORROW(index)
      524 LOAD_GLOBAL(len + NULL)  534 LOAD_FAST_BORROW(self)  536 LOAD_ATTR(ring)
      556 CALL(1)  564 BINARY_OP(%)  576 BINARY_OP([])  588 LOAD_SMALL_INT(1)  590 BINARY_OP([])
      602 STORE_FAST(port)
 55   now = monotonic()
      604 LOAD_GLOBAL(monotonic + NULL)  614 CALL(0)  622 STORE_FAST(now)
 56   for candidate in [port, *self.ports]:
      624 LOAD_FAST_BORROW(port)  626 BUILD_LIST(1)  628 LOAD_FAST_BORROW(self)  630 LOAD_ATTR(ports)
      650 LIST_EXTEND(1)  652 GET_ITER
 56   for candidate in [port, *self.ports]:
      654 FOR_ITER(to 812)  658 STORE_FAST(candidate)
 57   if candidate not in self.retry:
      660 LOAD_FAST_BORROW_LOAD_FAST_BORROW(candidate, self)  662 LOAD_ATTR(retry)
      682 CONTAINS_OP(not in)  686 POP_JUMP_IF_FALSE(to 700)  690 NOT_TAKEN
 58   port = candidate
      692 LOAD_FAST(candidate)  694 STORE_FAST(port)
 59   break
      696 POP_TOP  698 JUMP_FORWARD(to 820)
 60   if now >= self.retry[candidate] and not self.active[candidate]:
      700 LOAD_FAST_BORROW_LOAD_FAST_BORROW(now, self)  702 LOAD_ATTR(retry)  722 LOAD_FAST_BORROW(candidate)
      724 BINARY_OP([])  736 COMPARE_OP(bool(>=))  740 POP_JUMP_IF_TRUE(to 750)  744 NOT_TAKEN
      746 JUMP_BACKWARD(to 654)
 60   if now >= self.retry[candidate] and not self.active[candidate]:
      750 LOAD_FAST_BORROW(self)  752 LOAD_ATTR(active)  772 LOAD_FAST_BORROW(candidate)
      774 BINARY_OP([])  786 TO_BOOL  794 POP_JUMP_IF_FALSE(to 804)  798 NOT_TAKEN  800 JUMP_BACKWARD(to 654)
 61   port = candidate
      804 LOAD_FAST(candidate)  806 STORE_FAST(port)
 62   break
      808 POP_TOP  810 JUMP_FORWARD(to 820)
 56   for candidate in [port, *self.ports]:
      812 END_FOR  814 POP_ITER
 64   return None
      816 LOAD_CONST(None)  818 RETURN_VALUE
 65   self.active[port] += 1
      820 LOAD_FAST_BORROW(self)  822 LOAD_ATTR(active)  842 LOAD_FAST_BORROW(port)
      844 COPY(2)  846 COPY(2)  848 BINARY_OP([])  860 LOAD_SMALL_INT(1)  862 BINARY_OP(+=)
      874 SWAP(3)  876 SWAP(2)  878 STORE_SUBSCR
 66   return port
      882 LOAD_FAST_BORROW(port)  884 RETURN_VALUE
```

#### `Routes.finish`

```text
 68   def finish(self, port, failed=False):
      0 RESUME(0)
 69   self.active[port] -= 1
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(active)  24 LOAD_FAST_BORROW(port)  26 COPY(2)
      28 COPY(2)  30 BINARY_OP([])  42 LOAD_SMALL_INT(1)  44 BINARY_OP(-=)  56 SWAP(3)
      58 SWAP(2)  60 STORE_SUBSCR
 70   if not self.active[port]:
      64 LOAD_FAST_BORROW(self)  66 LOAD_ATTR(active)  86 LOAD_FAST_BORROW(port)  88 BINARY_OP([])
      100 TO_BOOL  108 POP_JUMP_IF_TRUE(to 140)  112 NOT_TAKEN
 71   del self.active[port]
      114 LOAD_FAST_BORROW(self)  116 LOAD_ATTR(active)  136 LOAD_FAST_BORROW(port)
      138 DELETE_SUBSCR
 72   if port not in self.ports:
      140 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, self)  142 LOAD_ATTR(ports)  162 CONTAINS_OP(not in)
      166 POP_JUMP_IF_FALSE(to 176)  170 NOT_TAKEN
 73   return
      172 LOAD_CONST(None)  174 RETURN_VALUE
 74   history = self.recent[port]
      176 LOAD_FAST_BORROW(self)  178 LOAD_ATTR(recent)  198 LOAD_FAST_BORROW(port)
      200 BINARY_OP([])  212 STORE_FAST(history)
 75   if port in self.retry:
      214 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, self)  216 LOAD_ATTR(retry)  236 CONTAINS_OP(in)
      240 POP_JUMP_IF_FALSE(to 506)  244 NOT_TAKEN
 76   if self.active[port] or monotonic() < self.retry[port]:
      246 LOAD_FAST_BORROW(self)  248 LOAD_ATTR(active)  268 LOAD_FAST_BORROW(port)
      270 BINARY_OP([])  282 TO_BOOL  290 POP_JUMP_IF_TRUE(to 360)  294 NOT_TAKEN  296 LOAD_GLOBAL(monotonic + NULL)
      306 CALL(0)  314 LOAD_FAST_BORROW(self)  316 LOAD_ATTR(retry)  336 LOAD_FAST_BORROW(port)
      338 BINARY_OP([])  350 COMPARE_OP(bool(<))  354 POP_JUMP_IF_FALSE(to 364)  358 NOT_TAKEN
 77   return
      360 LOAD_CONST(None)  362 RETURN_VALUE
 78   if failed:
      364 LOAD_FAST_BORROW(failed)  366 TO_BOOL  374 POP_JUMP_IF_FALSE(to 444)  378 NOT_TAKEN
 79   self.retry[port] = monotonic() + 2
      380 LOAD_GLOBAL(monotonic + NULL)  390 CALL(0)  398 LOAD_SMALL_INT(2)  400 BINARY_OP(+)
      412 LOAD_FAST_BORROW(self)  414 LOAD_ATTR(retry)  434 LOAD_FAST_BORROW(port)
      436 STORE_SUBSCR
 83   return
      440 LOAD_CONST(None)  442 RETURN_VALUE
 81   del self.retry[port]
      444 LOAD_FAST_BORROW(self)  446 LOAD_ATTR(retry)  466 LOAD_FAST_BORROW(port)
      468 DELETE_SUBSCR
 82   history.clear()
      470 LOAD_FAST_BORROW(history)  472 LOAD_ATTR(clear + NULL|self)  492 CALL(0)
      500 POP_TOP
 83   return
      502 LOAD_CONST(None)  504 RETURN_VALUE
 84   history.append(failed)
      506 LOAD_FAST_BORROW(history)  508 LOAD_ATTR(append + NULL|self)  528 LOAD_FAST_BORROW(failed)
      530 CALL(1)  538 POP_TOP
 85   if len(history) == 5 and sum(history) >= 3:
      540 LOAD_GLOBAL(len + NULL)  550 LOAD_FAST_BORROW(history)  552 CALL(1)  560 LOAD_SMALL_INT(5)
      562 COMPARE_OP(bool(==))  566 POP_JUMP_IF_FALSE(to 672)  570 NOT_TAKEN  572 LOAD_GLOBAL(sum + NULL)
      582 LOAD_FAST_BORROW(history)  584 CALL(1)  592 LOAD_SMALL_INT(3)  594 COMPARE_OP(bool(>=))
      598 POP_JUMP_IF_FALSE(to 668)  602 NOT_TAKEN
 86   self.retry[port] = monotonic() + 2
      604 LOAD_GLOBAL(monotonic + NULL)  614 CALL(0)  622 LOAD_SMALL_INT(2)  624 BINARY_OP(+)
      636 LOAD_FAST_BORROW(self)  638 LOAD_ATTR(retry)  658 LOAD_FAST_BORROW(port)
      660 STORE_SUBSCR  664 LOAD_CONST(None)  666 RETURN_VALUE
 85   if len(history) == 5 and sum(history) >= 3:
      668 LOAD_CONST(None)  670 RETURN_VALUE
 85   if len(history) == 5 and sum(history) >= 3:
      672 LOAD_CONST(None)  674 RETURN_VALUE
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
 10   def head(line, headers, keep=False):
      54 LOAD_CONST((False,))  56 LOAD_CONST(head)  58 MAKE_FUNCTION  60 SET_FUNCTION_ATTRIBUTE(defaults)
      62 STORE_NAME(head)
 16   async def acquire(routes, port):
      64 LOAD_CONST(acquire)  66 MAKE_FUNCTION  68 STORE_NAME(acquire)
 25   async def exchange(client, reply, routes, state):
      70 LOAD_CONST(exchange)  72 MAKE_FUNCTION  74 STORE_NAME(exchange)
 69   async def handle(client, reply, routes, timeout):
      76 LOAD_CONST(handle)  78 MAKE_FUNCTION  80 STORE_NAME(handle)
 83   async def listen(routes, port=0, timeout=5):
      82 LOAD_CONST((0, 5))  84 LOAD_CONST(listen)  86 MAKE_FUNCTION  88 SET_FUNCTION_ATTRIBUTE(defaults)
      90 STORE_NAME(listen)  92 LOAD_CONST(None)  94 RETURN_VALUE
```

#### `head`

```text
 10   def head(line, headers, keep=False):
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
 12   fields.extend([] if keep else [b"Connection: close"])
      72 LOAD_FAST(fields)  74 LOAD_ATTR(extend + NULL|self)  94 LOAD_FAST_BORROW(keep)
      96 TO_BOOL  104 POP_JUMP_IF_FALSE(to 114)  108 NOT_TAKEN  110 BUILD_LIST(0)  112 JUMP_FORWARD(to 118)
 12   fields.extend([] if keep else [b"Connection: close"])
      114 LOAD_CONST(b'Connection: close')  116 BUILD_LIST(1)
 12   fields.extend([] if keep else [b"Connection: close"])
      118 CALL(1)  126 POP_TOP
 13   return b"\r\n".join([line, *fields, b"", b""])
      128 LOAD_CONST(b'\r\n')  130 LOAD_ATTR(join + NULL|self)  150 LOAD_FAST_BORROW(line)
      152 BUILD_LIST(1)  154 LOAD_FAST_BORROW(fields)  156 LIST_EXTEND(1)  158 LOAD_CONST(b'')
      160 LIST_APPEND(1)  162 LOAD_CONST(b'')  164 LIST_APPEND(1)  166 CALL(1)  174 RETURN_VALUE
  -   (compiler-generated)
      176 SWAP(2)  178 POP_TOP
 11   fields = [k + b": " + v for k, v in headers]
      180 SWAP(3)  182 STORE_FAST(v)  184 STORE_FAST(k)  186 RERAISE(0)
```

#### `acquire`

```text
 16   async def acquire(routes, port):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 17   if port in routes.idle:
      6 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, routes)  8 LOAD_ATTR(idle)  28 CONTAINS_OP(in)
      32 POP_JUMP_IF_FALSE(to 256)  36 NOT_TAKEN
 18   reader, writer, timer = routes.idle.pop(port)
      38 LOAD_FAST_BORROW(routes)  40 LOAD_ATTR(idle)  60 LOAD_ATTR(pop + NULL|self)
      80 LOAD_FAST_BORROW(port)  82 CALL(1)  90 UNPACK_SEQUENCE(3)  94 STORE_FAST_STORE_FAST(reader, writer)
      96 STORE_FAST(timer)
 19   timer.cancel()
      98 LOAD_FAST_BORROW(timer)  100 LOAD_ATTR(cancel + NULL|self)  120 CALL(0)  128 POP_TOP
 20   if not reader.at_eof() and not writer.is_closing():
      130 LOAD_FAST_BORROW(reader)  132 LOAD_ATTR(at_eof + NULL|self)  152 CALL(0)
      160 TO_BOOL  168 POP_JUMP_IF_TRUE(to 224)  172 NOT_TAKEN  174 LOAD_FAST_BORROW(writer)
      176 LOAD_ATTR(is_closing + NULL|self)  196 CALL(0)  204 TO_BOOL  212 POP_JUMP_IF_TRUE(to 224)
      216 NOT_TAKEN
 21   return reader, writer
      218 LOAD_FAST_BORROW_LOAD_FAST_BORROW(reader, writer)  220 BUILD_TUPLE(2)
      222 RETURN_VALUE
 22   writer.close()
      224 LOAD_FAST_BORROW(writer)  226 LOAD_ATTR(close + NULL|self)  246 CALL(0)
      254 POP_TOP
 23   return await asyncio.open_connection(HOST, port, limit=16384)
      256 LOAD_GLOBAL(asyncio)  266 LOAD_ATTR(open_connection)  286 PUSH_NULL  288 LOAD_GLOBAL(HOST)
      298 LOAD_FAST_BORROW(port)  300 LOAD_CONST(16384)  302 LOAD_CONST(('limit',))
      304 CALL_KW(3)  312 GET_AWAITABLE(0)  314 LOAD_CONST(None)
 23   return await asyncio.open_connection(HOST, port, limit=16384)
      316 SEND(to 326)  320 YIELD_VALUE(1)  322 RESUME(3)  324 JUMP_BACKWARD_NO_INTERRUPT(to 316)
 23   return await asyncio.open_connection(HOST, port, limit=16384)
      326 END_SEND  328 RETURN_VALUE  330 CLEANUP_THROW  332 JUMP_BACKWARD_NO_INTERRUPT(to 326)
  -   (compiler-generated)
      334 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  336 RERAISE(1)
```

#### `exchange`

```text
 25   async def exchange(client, reply, routes, state):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 26   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      6 LOAD_GLOBAL(parse + NULL)  16 LOAD_FAST_BORROW(client)  18 LOAD_ATTR(readuntil + NULL|self)
      38 LOAD_CONST(b'\r\n\r\n')  40 CALL(1)  48 GET_AWAITABLE(0)  50 LOAD_CONST(None)
 26   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      52 SEND(to 62)  56 YIELD_VALUE(1)  58 RESUME(3)  60 JUMP_BACKWARD_NO_INTERRUPT(to 52)
 26   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      62 END_SEND  64 CALL(1)  72 UNPACK_SEQUENCE(4)  76 STORE_FAST_STORE_FAST(line, headers)
      78 STORE_FAST_STORE_FAST(length, _)
 27   method, target, version = line.split(b" ")
      80 LOAD_FAST_BORROW(line)  82 LOAD_ATTR(split + NULL|self)  102 LOAD_CONST(b' ')
      104 CALL(1)  112 UNPACK_SEQUENCE(3)  116 STORE_FAST_STORE_FAST(method, target)
      118 STORE_FAST(version)
 28   if method not in (b"GET", b"POST") or not target.startswith(b"/") or version != b"HTTP/1.1":
      120 LOAD_FAST_BORROW(method)  122 LOAD_CONST((b'GET', b'POST'))  124 CONTAINS_OP(not in)
      128 POP_JUMP_IF_TRUE(to 194)  132 NOT_TAKEN  134 LOAD_FAST_BORROW(target)  136 LOAD_ATTR(startswith + NULL|self)
      156 LOAD_CONST(b'/')  158 CALL(1)  166 TO_BOOL  174 POP_JUMP_IF_FALSE(to 194)
      178 NOT_TAKEN  180 LOAD_FAST_BORROW(version)  182 LOAD_CONST(b'HTTP/1.1')  184 COMPARE_OP(bool(!=))
      188 POP_JUMP_IF_FALSE(to 216)  192 NOT_TAKEN
 29   raise ValueError("expected HTTP/1.1 GET or POST")
      194 LOAD_GLOBAL(ValueError + NULL)  204 LOAD_CONST('expected HTTP/1.1 GET or POST')
      206 CALL(1)  214 RAISE_VARARGS(1)
 30   hosts = [v for k, v in headers if k == b"host"]
      216 LOAD_FAST_BORROW(headers)  218 GET_ITER  220 LOAD_FAST_AND_CLEAR(k)  222 LOAD_FAST_AND_CLEAR(v)
      224 SWAP(3)  226 BUILD_LIST(0)  228 SWAP(2)
 30   hosts = [v for k, v in headers if k == b"host"]
      230 FOR_ITER(to 266)  234 UNPACK_SEQUENCE(2)  238 STORE_FAST_STORE_FAST(k, v)
      240 LOAD_FAST_BORROW(k)  242 LOAD_CONST(b'host')  244 COMPARE_OP(bool(==))  248 POP_JUMP_IF_TRUE(to 258)
      252 NOT_TAKEN  254 JUMP_BACKWARD(to 230)
 30   hosts = [v for k, v in headers if k == b"host"]
      258 LOAD_FAST_BORROW(v)  260 LIST_APPEND(2)  262 JUMP_BACKWARD(to 230)
 30   hosts = [v for k, v in headers if k == b"host"]
      266 END_FOR  268 POP_ITER  270 STORE_FAST(hosts)  272 STORE_FAST(k)  274 STORE_FAST(v)
 31   if len(hosts) != 1 or not hosts[0]:
      276 LOAD_GLOBAL(len + NULL)  286 LOAD_FAST_BORROW(hosts)  288 CALL(1)  296 LOAD_SMALL_INT(1)
      298 COMPARE_OP(bool(!=))  302 POP_JUMP_IF_TRUE(to 338)  306 NOT_TAKEN  308 LOAD_FAST_BORROW(hosts)
      310 LOAD_SMALL_INT(0)  312 BINARY_OP([])  324 TO_BOOL  332 POP_JUMP_IF_TRUE(to 360)
      336 NOT_TAKEN
 32   raise ValueError("expected one Host")
      338 LOAD_GLOBAL(ValueError + NULL)  348 LOAD_CONST('expected one Host')  350 CALL(1)
      358 RAISE_VARARGS(1)
 33   if not routes.buckets.allow(reply.get_extra_info("peername")[0]):
      360 LOAD_FAST_BORROW(routes)  362 LOAD_ATTR(buckets)  382 LOAD_ATTR(allow + NULL|self)
      402 LOAD_FAST_BORROW(reply)  404 LOAD_ATTR(get_extra_info + NULL|self)  424 LOAD_CONST('peername')
      426 CALL(1)  434 LOAD_SMALL_INT(0)  436 BINARY_OP([])  448 CALL(1)  456 TO_BOOL
      464 POP_JUMP_IF_TRUE(to 528)  468 NOT_TAKEN
 34   reply.write(head(b"HTTP/1.1 429 Too Many Requests", []))
      470 LOAD_FAST_BORROW(reply)  472 LOAD_ATTR(write + NULL|self)  492 LOAD_GLOBAL(head + NULL)
      502 LOAD_CONST(b'HTTP/1.1 429 Too Many Requests')  504 BUILD_LIST(0)  506 CALL(2)
      514 CALL(1)  522 POP_TOP
 35   return
      524 LOAD_CONST(None)  526 RETURN_VALUE
 36   port = routes.choose(dict(headers))
      528 LOAD_FAST_BORROW(routes)  530 LOAD_ATTR(choose + NULL|self)  550 LOAD_GLOBAL(dict + NULL)
      560 LOAD_FAST_BORROW(headers)  562 CALL(1)  570 CALL(1)  578 STORE_FAST(port)
 37   state.port = port
      580 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, state)  582 STORE_ATTR(port)
 38   if port is None:
      592 LOAD_FAST_BORROW(port)  594 POP_JUMP_IF_NOT_NONE(to 638)  598 NOT_TAKEN
 39   reply.write(b"HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n")
      600 LOAD_FAST_BORROW(reply)  602 LOAD_ATTR(write + NULL|self)  622 LOAD_CONST(b'HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n')
      624 CALL(1)  632 POP_TOP
 40   return
      634 LOAD_CONST(None)  636 RETURN_VALUE
 41   state.error = 502
      638 LOAD_CONST(502)  640 LOAD_FAST_BORROW(state)  642 STORE_ATTR(error)
 42   source, upstream = await acquire(routes, port)
      652 LOAD_GLOBAL(acquire + NULL)  662 LOAD_FAST_BORROW_LOAD_FAST_BORROW(routes, port)
      664 CALL(2)  672 GET_AWAITABLE(0)  674 LOAD_CONST(None)
 42   source, upstream = await acquire(routes, port)
      676 SEND(to 686)  680 YIELD_VALUE(1)  682 RESUME(3)  684 JUMP_BACKWARD_NO_INTERRUPT(to 676)
 42   source, upstream = await acquire(routes, port)
      686 END_SEND  688 UNPACK_SEQUENCE(2)  692 STORE_FAST(source)  694 STORE_FAST(upstream)
 43   try:
      696 NOP
 44   upstream.write(head(line, headers, keep=True))
      698 LOAD_FAST_BORROW(upstream)  700 LOAD_ATTR(write + NULL|self)  720 LOAD_GLOBAL(head + NULL)
      730 LOAD_FAST_BORROW_LOAD_FAST_BORROW(line, headers)  732 LOAD_CONST(True)
      734 LOAD_CONST(('keep',))  736 CALL_KW(3)  744 CALL(1)  752 POP_TOP
 45   await upstream.drain()
      754 LOAD_FAST_BORROW(upstream)  756 LOAD_ATTR(drain + NULL|self)  776 CALL(0)
      784 GET_AWAITABLE(0)  786 LOAD_CONST(None)
 45   await upstream.drain()
      788 SEND(to 798)  792 YIELD_VALUE(1)  794 RESUME(3)  796 JUMP_BACKWARD_NO_INTERRUPT(to 788)
 45   await upstream.drain()
      798 END_SEND  800 POP_TOP
 46   state.error = 400
      802 LOAD_CONST(400)  804 LOAD_FAST_BORROW(state)  806 STORE_ATTR(error)
 47   await copy_body(client, upstream, length or 0)
      816 LOAD_GLOBAL(copy_body + NULL)  826 LOAD_FAST(client)  828 LOAD_FAST(upstream)
      830 LOAD_FAST(length)  832 COPY(1)  834 TO_BOOL  842 POP_JUMP_IF_TRUE(to 852)
      846 NOT_TAKEN  848 POP_TOP  850 LOAD_SMALL_INT(0)
 47   await copy_body(client, upstream, length or 0)
      852 CALL(3)  860 GET_AWAITABLE(0)  862 LOAD_CONST(None)
 47   await copy_body(client, upstream, length or 0)
      864 SEND(to 874)  868 YIELD_VALUE(1)  870 RESUME(3)  872 JUMP_BACKWARD_NO_INTERRUPT(to 864)
 47   await copy_body(client, upstream, length or 0)
      874 END_SEND  876 POP_TOP
 48   state.error = 502
      878 LOAD_CONST(502)  880 LOAD_FAST_BORROW(state)  882 STORE_ATTR(error)
 49   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      892 LOAD_GLOBAL(parse + NULL)  902 LOAD_FAST_BORROW(source)  904 LOAD_ATTR(readuntil + NULL|self)
      924 LOAD_CONST(b'\r\n\r\n')  926 CALL(1)  934 GET_AWAITABLE(0)  936 LOAD_CONST(None)
 49   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      938 SEND(to 948)  942 YIELD_VALUE(1)  944 RESUME(3)  946 JUMP_BACKWARD_NO_INTERRUPT(to 938)
 49   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      948 END_SEND  950 CALL(1)  958 UNPACK_SEQUENCE(4)  962 STORE_FAST(status)  964 STORE_FAST(fields)
      966 STORE_FAST(size)  968 STORE_FAST(close)
 50   protocol, code, *_ = status.split(b" ")
      970 LOAD_FAST_BORROW(status)  972 LOAD_ATTR(split + NULL|self)  992 LOAD_CONST(b' ')
      994 CALL(1)  1002 UNPACK_EX(2)  1004 STORE_FAST(protocol)  1006 STORE_FAST(code)
      1008 STORE_FAST(_)
 51   if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit() or len(code) != 3 or not 200 <= int(code) <= 599:
      1010 LOAD_FAST_BORROW(protocol)  1012 LOAD_CONST((b'HTTP/1.0', b'HTTP/1.1'))
      1014 CONTAINS_OP(not in)  1018 POP_JUMP_IF_TRUE(to 1152)  1022 NOT_TAKEN  1024 LOAD_FAST_BORROW(code)
      1026 LOAD_ATTR(isdigit + NULL|self)  1046 CALL(0)  1054 TO_BOOL  1062 POP_JUMP_IF_FALSE(to 1152)
      1066 NOT_TAKEN  1068 LOAD_GLOBAL(len + NULL)  1078 LOAD_FAST_BORROW(code)  1080 CALL(1)
      1088 LOAD_SMALL_INT(3)  1090 COMPARE_OP(bool(!=))  1094 POP_JUMP_IF_TRUE(to 1152)
      1098 NOT_TAKEN  1100 LOAD_SMALL_INT(200)  1102 LOAD_GLOBAL(int + NULL)  1112 LOAD_FAST_BORROW(code)
      1114 CALL(1)  1122 SWAP(2)  1124 COPY(2)  1126 COMPARE_OP(bool(<=))  1130 POP_JUMP_IF_FALSE(to 1150)
      1134 NOT_TAKEN  1136 LOAD_CONST(599)  1138 COMPARE_OP(bool(<=))  1142 POP_JUMP_IF_TRUE(to 1174)
      1146 NOT_TAKEN  1148 JUMP_FORWARD(to 1152)
 51   if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit() or len(code) != 3 or not 200 <= int(code) <= 599:
      1150 POP_TOP
 52   raise ValueError("unsupported upstream status")
      1152 LOAD_GLOBAL(ValueError + NULL)  1162 LOAD_CONST('unsupported upstream status')
      1164 CALL(1)  1172 RAISE_VARARGS(1)
 53   state.failed = int(code) >= 500
      1174 LOAD_GLOBAL(int + NULL)  1184 LOAD_FAST_BORROW(code)  1186 CALL(1)  1194 LOAD_CONST(500)
      1196 COMPARE_OP(>=)  1200 LOAD_FAST_BORROW(state)  1202 STORE_ATTR(failed)
 54   state.error = None
      1212 LOAD_CONST(None)  1214 LOAD_FAST_BORROW(state)  1216 STORE_ATTR(error)
 55   reply.write(head(status, fields))
      1226 LOAD_FAST_BORROW(reply)  1228 LOAD_ATTR(write + NULL|self)  1248 LOAD_GLOBAL(head + NULL)
      1258 LOAD_FAST_BORROW(status)  1260 LOAD_FAST_BORROW(fields)  1262 CALL(2)  1270 CALL(1)
      1278 POP_TOP
 56   await reply.drain()
      1280 LOAD_FAST_BORROW(reply)  1282 LOAD_ATTR(drain + NULL|self)  1302 CALL(0)
      1310 GET_AWAITABLE(0)  1312 LOAD_CONST(None)
 56   await reply.drain()
      1314 SEND(to 1324)  1318 YIELD_VALUE(1)  1320 RESUME(3)  1322 JUMP_BACKWARD_NO_INTERRUPT(to 1314)
 56   await reply.drain()
      1324 END_SEND  1326 POP_TOP
 57   if int(code) not in (204, 304):
      1328 LOAD_GLOBAL(int + NULL)  1338 LOAD_FAST_BORROW(code)  1340 CALL(1)  1348 LOAD_CONST((204, 304))
      1350 CONTAINS_OP(not in)  1354 POP_JUMP_IF_FALSE(to 1400)  1358 NOT_TAKEN
 58   await copy_body(source, reply, size)
      1360 LOAD_GLOBAL(copy_body + NULL)  1370 LOAD_FAST_BORROW_LOAD_FAST_BORROW(source, reply)
      1372 LOAD_FAST_BORROW(size)  1374 CALL(3)  1382 GET_AWAITABLE(0)  1384 LOAD_CONST(None)
 58   await copy_body(source, reply, size)
      1386 SEND(to 1396)  1390 YIELD_VALUE(1)  1392 RESUME(3)  1394 JUMP_BACKWARD_NO_INTERRUPT(to 1386)
 58   await copy_body(source, reply, size)
      1396 END_SEND  1398 POP_TOP
 59   if (protocol == b"HTTP/1.1" and not close and size is not None
      1400 LOAD_FAST_BORROW(protocol)  1402 LOAD_CONST(b'HTTP/1.1')  1404 COMPARE_OP(bool(==))
      1408 POP_JUMP_IF_FALSE(to 1670)  1412 NOT_TAKEN  1414 LOAD_FAST_BORROW(close)
      1416 TO_BOOL  1424 POP_JUMP_IF_TRUE(to 1670)  1428 NOT_TAKEN  1430 LOAD_FAST_BORROW(size)
      1432 POP_JUMP_IF_NONE(to 1670)  1436 NOT_TAKEN
 60   and int(code) == 200 and port in routes.ports and port not in routes.idle):
      1438 LOAD_GLOBAL(int + NULL)  1448 LOAD_FAST_BORROW(code)  1450 CALL(1)  1458 LOAD_SMALL_INT(200)
      1460 COMPARE_OP(bool(==))  1464 POP_JUMP_IF_FALSE(to 1670)  1468 NOT_TAKEN  1470 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, routes)
      1472 LOAD_ATTR(ports)  1492 CONTAINS_OP(in)  1496 POP_JUMP_IF_FALSE(to 1670)
      1500 NOT_TAKEN  1502 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, routes)  1504 LOAD_ATTR(idle)
      1524 CONTAINS_OP(not in)  1528 POP_JUMP_IF_FALSE(to 1670)  1532 NOT_TAKEN
 61   timer = asyncio.get_running_loop().call_later(2, routes.discard, port)
      1534 LOAD_GLOBAL(asyncio)  1544 LOAD_ATTR(get_running_loop)  1564 PUSH_NULL
      1566 CALL(0)  1574 LOAD_ATTR(call_later + NULL|self)  1594 LOAD_SMALL_INT(2)
      1596 LOAD_FAST_BORROW(routes)  1598 LOAD_ATTR(discard)  1618 LOAD_FAST_BORROW(port)
      1620 CALL(3)  1628 STORE_FAST(timer)
 62   routes.idle[port] = source, upstream, timer
      1630 LOAD_FAST_BORROW(source)  1632 LOAD_FAST_BORROW(upstream)  1634 LOAD_FAST_BORROW(timer)
      1636 BUILD_TUPLE(3)  1638 LOAD_FAST_BORROW(routes)  1640 LOAD_ATTR(idle)  1660 LOAD_FAST_BORROW(port)
      1662 STORE_SUBSCR
 63   upstream = None
      1666 LOAD_CONST(None)  1668 STORE_FAST(upstream)
 65   if upstream:
      1670 LOAD_FAST_BORROW(upstream)  1672 TO_BOOL  1680 POP_JUMP_IF_FALSE(to 1722)
      1684 NOT_TAKEN
 66   upstream.close()
      1686 LOAD_FAST_BORROW(upstream)  1688 LOAD_ATTR(close + NULL|self)  1708 CALL(0)
      1716 POP_TOP  1718 LOAD_CONST(None)  1720 RETURN_VALUE
 65   if upstream:
      1722 LOAD_CONST(None)  1724 RETURN_VALUE
 26   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      1726 CLEANUP_THROW  1728 EXTENDED_ARG(3)  1730 JUMP_BACKWARD_NO_INTERRUPT(to 62)
  -   (compiler-generated)
      1732 SWAP(2)  1734 POP_TOP
 30   hosts = [v for k, v in headers if k == b"host"]
      1736 SWAP(3)  1738 STORE_FAST(v)  1740 STORE_FAST(k)  1742 RERAISE(0)
 42   source, upstream = await acquire(routes, port)
      1744 CLEANUP_THROW  1746 EXTENDED_ARG(2)  1748 JUMP_BACKWARD_NO_INTERRUPT(to 686)
 45   await upstream.drain()
      1750 CLEANUP_THROW  1752 EXTENDED_ARG(1)  1754 JUMP_BACKWARD_NO_INTERRUPT(to 798)
 47   await copy_body(client, upstream, length or 0)
      1756 CLEANUP_THROW  1758 EXTENDED_ARG(1)  1760 JUMP_BACKWARD_NO_INTERRUPT(to 874)
 49   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      1762 CLEANUP_THROW  1764 EXTENDED_ARG(1)  1766 JUMP_BACKWARD_NO_INTERRUPT(to 948)
 56   await reply.drain()
      1768 CLEANUP_THROW  1770 JUMP_BACKWARD_NO_INTERRUPT(to 1324)
 58   await copy_body(source, reply, size)
      1772 CLEANUP_THROW  1774 JUMP_BACKWARD_NO_INTERRUPT(to 1396)
  -   (compiler-generated)
      1776 PUSH_EXC_INFO
 65   if upstream:
      1778 LOAD_FAST(upstream)  1780 TO_BOOL  1788 POP_JUMP_IF_FALSE(to 1828)  1792 NOT_TAKEN
 66   upstream.close()
      1794 LOAD_FAST(upstream)  1796 LOAD_ATTR(close + NULL|self)  1816 CALL(0)  1824 POP_TOP
      1826 RERAISE(0)
 65   if upstream:
      1828 RERAISE(0)
  -   (compiler-generated)
      1830 COPY(3)  1832 POP_EXCEPT  1834 RERAISE(1)  1836 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      1838 RERAISE(1)
```

#### `handle`

```text
 69   async def handle(client, reply, routes, timeout):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 70   state = SimpleNamespace(error=400, port=None, failed=True)
      6 LOAD_GLOBAL(SimpleNamespace + NULL)  16 LOAD_CONST(400)  18 LOAD_CONST(None)
      20 LOAD_CONST(True)  22 LOAD_CONST(('error', 'port', 'failed'))  24 CALL_KW(3)
      32 STORE_FAST(state)
 71   try:
      34 NOP
 72   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      36 LOAD_GLOBAL(asyncio)  46 LOAD_ATTR(wait_for)  66 PUSH_NULL  68 LOAD_GLOBAL(exchange + NULL)
      78 LOAD_FAST_BORROW_LOAD_FAST_BORROW(client, reply)  80 LOAD_FAST_BORROW_LOAD_FAST_BORROW(routes, state)
      82 CALL(4)  90 LOAD_FAST_BORROW(timeout)  92 CALL(2)  100 GET_AWAITABLE(0)  102 LOAD_CONST(None)
 72   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      104 SEND(to 114)  108 YIELD_VALUE(1)  110 RESUME(3)  112 JUMP_BACKWARD_NO_INTERRUPT(to 104)
 72   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      114 END_SEND  116 POP_TOP
 78   if state.port is not None:
      118 LOAD_FAST_BORROW(state)  120 LOAD_ATTR(port)  140 POP_JUMP_IF_NONE(to 268)
      144 NOT_TAKEN
 79   routes.finish(state.port, state.failed and state.error != 400)
      146 LOAD_FAST(routes)  148 LOAD_ATTR(finish + NULL|self)  168 LOAD_FAST_BORROW(state)
      170 LOAD_ATTR(port)  190 LOAD_FAST_BORROW(state)  192 LOAD_ATTR(failed)  212 COPY(1)
      214 TO_BOOL  222 POP_JUMP_IF_FALSE(to 258)  226 NOT_TAKEN  228 POP_TOP  230 LOAD_FAST_BORROW(state)
      232 LOAD_ATTR(error)  252 LOAD_CONST(400)  254 COMPARE_OP(!=)
 79   routes.finish(state.port, state.failed and state.error != 400)
      258 CALL(2)  266 POP_TOP
 80   reply.close()
      268 LOAD_FAST_BORROW(reply)  270 LOAD_ATTR(close + NULL|self)  290 CALL(0)  298 POP_TOP
      300 LOAD_CONST(None)  302 RETURN_VALUE
 72   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      304 CLEANUP_THROW  306 JUMP_BACKWARD_NO_INTERRUPT(to 114)
  -   (compiler-generated)
      308 PUSH_EXC_INFO
 73   except (OSError, EOFError, ValueError, asyncio.LimitOverrunError, asyncio.TimeoutError) as error:
      310 LOAD_GLOBAL(OSError)  320 LOAD_GLOBAL(EOFError)  330 LOAD_GLOBAL(ValueError)
      340 LOAD_GLOBAL(asyncio)  350 LOAD_ATTR(LimitOverrunError)  370 LOAD_GLOBAL(asyncio)
      380 LOAD_ATTR(TimeoutError)  400 BUILD_TUPLE(5)  402 CHECK_EXC_MATCH  404 POP_JUMP_IF_FALSE(to 694)
      408 NOT_TAKEN  410 STORE_FAST(error)
 74   if state.error and not reply.is_closing():
      412 LOAD_FAST(state)  414 LOAD_ATTR(error)  434 TO_BOOL  442 POP_JUMP_IF_FALSE(to 674)
      446 NOT_TAKEN  448 LOAD_FAST(reply)  450 LOAD_ATTR(is_closing + NULL|self)  470 CALL(0)
      478 TO_BOOL  486 POP_JUMP_IF_TRUE(to 674)  490 NOT_TAKEN
 75   code = 504 if isinstance(error, asyncio.TimeoutError) else state.error
      492 LOAD_GLOBAL(isinstance + NULL)  502 LOAD_FAST(error)  504 LOAD_GLOBAL(asyncio)
      514 LOAD_ATTR(TimeoutError)  534 CALL(2)  542 TO_BOOL  550 POP_JUMP_IF_FALSE(to 560)
      554 NOT_TAKEN  556 LOAD_CONST(504)  558 JUMP_FORWARD(to 582)
 75   code = 504 if isinstance(error, asyncio.TimeoutError) else state.error
      560 LOAD_FAST(state)  562 LOAD_ATTR(error)
 75   code = 504 if isinstance(error, asyncio.TimeoutError) else state.error
      582 STORE_FAST(code)
 76   reply.write(head(f"HTTP/1.1 {code} Error".encode(), []))
      584 LOAD_FAST(reply)  586 LOAD_ATTR(write + NULL|self)  606 LOAD_GLOBAL(head + NULL)
      616 LOAD_CONST('HTTP/1.1 ')  618 LOAD_FAST(code)  620 FORMAT_SIMPLE  622 LOAD_CONST(' Error')
      624 BUILD_STRING(3)  626 LOAD_ATTR(encode + NULL|self)  646 CALL(0)  654 BUILD_LIST(0)
      656 CALL(2)  664 CALL(1)  672 POP_TOP
  -   (compiler-generated)
      674 POP_EXCEPT  676 LOAD_CONST(None)  678 STORE_FAST(error)  680 DELETE_FAST(error)
      682 EXTENDED_ARG(1)  684 JUMP_BACKWARD_NO_INTERRUPT(to 118)  686 LOAD_CONST(None)
      688 STORE_FAST(error)  690 DELETE_FAST(error)  692 RERAISE(1)
 73   except (OSError, EOFError, ValueError, asyncio.LimitOverrunError, asyncio.TimeoutError) as error:
      694 RERAISE(0)
  -   (compiler-generated)
      696 COPY(3)  698 POP_EXCEPT  700 RERAISE(1)  702 PUSH_EXC_INFO
 78   if state.port is not None:
      704 LOAD_FAST(state)  706 LOAD_ATTR(port)  726 POP_JUMP_IF_NONE(to 854)  730 NOT_TAKEN
 79   routes.finish(state.port, state.failed and state.error != 400)
      732 LOAD_FAST(routes)  734 LOAD_ATTR(finish + NULL|self)  754 LOAD_FAST(state)
      756 LOAD_ATTR(port)  776 LOAD_FAST(state)  778 LOAD_ATTR(failed)  798 COPY(1)
      800 TO_BOOL  808 POP_JUMP_IF_FALSE(to 844)  812 NOT_TAKEN  814 POP_TOP  816 LOAD_FAST(state)
      818 LOAD_ATTR(error)  838 LOAD_CONST(400)  840 COMPARE_OP(!=)
 79   routes.finish(state.port, state.failed and state.error != 400)
      844 CALL(2)  852 POP_TOP
 80   reply.close()
      854 LOAD_FAST(reply)  856 LOAD_ATTR(close + NULL|self)  876 CALL(0)  884 POP_TOP
      886 RERAISE(0)
  -   (compiler-generated)
      888 COPY(3)  890 POP_EXCEPT  892 RERAISE(1)  894 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      896 RERAISE(1)
```

#### `listen`

```text
 83   async def listen(routes, port=0, timeout=5):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 84   handler = partial(handle, routes=routes, timeout=timeout)
      6 LOAD_GLOBAL(partial + NULL)  16 LOAD_GLOBAL(handle)  26 LOAD_FAST_BORROW_LOAD_FAST_BORROW(routes, timeout)
      28 LOAD_CONST(('routes', 'timeout'))  30 CALL_KW(3)  38 STORE_FAST(handler)
 85   return await asyncio.start_server(handler, HOST, port, limit=16384)
      40 LOAD_GLOBAL(asyncio)  50 LOAD_ATTR(start_server)  70 PUSH_NULL  72 LOAD_FAST_BORROW(handler)
      74 LOAD_GLOBAL(HOST)  84 LOAD_FAST_BORROW(port)  86 LOAD_CONST(16384)  88 LOAD_CONST(('limit',))
      90 CALL_KW(4)  98 GET_AWAITABLE(0)  100 LOAD_CONST(None)
 85   return await asyncio.start_server(handler, HOST, port, limit=16384)
      102 SEND(to 112)  106 YIELD_VALUE(1)  108 RESUME(3)  110 JUMP_BACKWARD_NO_INTERRUPT(to 102)
 85   return await asyncio.start_server(handler, HOST, port, limit=16384)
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
      38 LOAD_CONST(test_refill)  40 MAKE_FUNCTION  42 STORE_NAME(test_refill)
 56   def test_half_open(self):
      44 LOAD_CONST(test_half_open)  46 MAKE_FUNCTION  48 STORE_NAME(test_half_open)
 70   async def test_reuse(self):
      50 LOAD_CONST(test_reuse)  52 MAKE_FUNCTION  54 STORE_NAME(test_reuse)  56 LOAD_CONST(())
      58 STORE_NAME(__static_attributes__)  60 LOAD_FAST_BORROW(__classdict__)  62 STORE_NAME(__classdictcell__)
      64 LOAD_CONST(None)  66 RETURN_VALUE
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

#### `ProxyTest.test_half_open`

```text
 56   def test_half_open(self):
      0 RESUME(0)
 57   from unittest.mock import patch
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(('patch',))  6 IMPORT_NAME(unittest.mock)
      8 IMPORT_FROM(patch)  10 STORE_FAST(patch)  12 POP_TOP
 58   routes = Routes()
      14 LOAD_GLOBAL(Routes + NULL)  24 CALL(0)  32 STORE_FAST(routes)
 59   routes.update([8001])
      34 LOAD_FAST_BORROW(routes)  36 LOAD_ATTR(update + NULL|self)  56 LOAD_CONST(8001)
      58 BUILD_LIST(1)  60 CALL(1)  68 POP_TOP
 60   with patch("minikube_py.proxy.routing.monotonic", return_value=0) as clock:
      70 LOAD_FAST_BORROW(patch)  72 PUSH_NULL  74 LOAD_CONST('minikube_py.proxy.routing.monotonic')
      76 LOAD_SMALL_INT(0)  78 LOAD_CONST(('return_value',))  80 CALL_KW(2)  88 COPY(1)
      90 LOAD_SPECIAL(__exit__)  92 SWAP(2)  94 SWAP(3)  96 LOAD_SPECIAL(__enter__)
      98 CALL(0)  106 STORE_FAST(clock)
 61   for error in (True, False, True, False, True):
      108 LOAD_CONST((True, False, True, False, True))  110 GET_ITER
 61   for error in (True, False, True, False, True):
      112 FOR_ITER(to 188)  116 STORE_FAST(error)
 62   routes.finish(routes.choose({}), error)
      118 LOAD_FAST_BORROW(routes)  120 LOAD_ATTR(finish + NULL|self)  140 LOAD_FAST_BORROW(routes)
      142 LOAD_ATTR(choose + NULL|self)  162 BUILD_MAP(0)  164 CALL(1)  172 LOAD_FAST_BORROW(error)
      174 CALL(2)  182 POP_TOP  184 JUMP_BACKWARD(to 112)
 61   for error in (True, False, True, False, True):
      188 END_FOR  190 POP_ITER
 63   self.assertIsNone(routes.choose({}))
      192 LOAD_FAST_BORROW(self)  194 LOAD_ATTR(assertIsNone + NULL|self)  214 LOAD_FAST_BORROW(routes)
      216 LOAD_ATTR(choose + NULL|self)  236 BUILD_MAP(0)  238 CALL(1)  246 CALL(1)
      254 POP_TOP
 64   clock.return_value = 2
      256 LOAD_SMALL_INT(2)  258 LOAD_FAST_BORROW(clock)  260 STORE_ATTR(return_value)
 65   self.assertEqual(routes.choose({}), 8001)
      270 LOAD_FAST_BORROW(self)  272 LOAD_ATTR(assertEqual + NULL|self)  292 LOAD_FAST_BORROW(routes)
      294 LOAD_ATTR(choose + NULL|self)  314 BUILD_MAP(0)  316 CALL(1)  324 LOAD_CONST(8001)
      326 CALL(2)  334 POP_TOP
 66   self.assertIsNone(routes.choose({}))
      336 LOAD_FAST_BORROW(self)  338 LOAD_ATTR(assertIsNone + NULL|self)  358 LOAD_FAST_BORROW(routes)
      360 LOAD_ATTR(choose + NULL|self)  380 BUILD_MAP(0)  382 CALL(1)  390 CALL(1)
      398 POP_TOP
 67   routes.finish(8001)
      400 LOAD_FAST_BORROW(routes)  402 LOAD_ATTR(finish + NULL|self)  422 LOAD_CONST(8001)
      424 CALL(1)  432 POP_TOP
 68   self.assertEqual(routes.choose({}), 8001)
      434 LOAD_FAST_BORROW(self)  436 LOAD_ATTR(assertEqual + NULL|self)  456 LOAD_FAST_BORROW(routes)
      458 LOAD_ATTR(choose + NULL|self)  478 BUILD_MAP(0)  480 CALL(1)  488 LOAD_CONST(8001)
      490 CALL(2)  498 POP_TOP
 60   with patch("minikube_py.proxy.routing.monotonic", return_value=0) as clock:
      500 LOAD_CONST(None)  502 LOAD_CONST(None)  504 LOAD_CONST(None)  506 CALL(3)
      514 POP_TOP  516 LOAD_CONST(None)  518 RETURN_VALUE  520 PUSH_EXC_INFO  522 WITH_EXCEPT_START
      524 TO_BOOL  532 POP_JUMP_IF_TRUE(to 540)  536 NOT_TAKEN  538 RERAISE(2)
 60   with patch("minikube_py.proxy.routing.monotonic", return_value=0) as clock:
      540 POP_TOP  542 POP_EXCEPT  544 POP_TOP  546 POP_TOP  548 POP_TOP  550 LOAD_CONST(None)
      552 RETURN_VALUE
  -   (compiler-generated)
      554 COPY(3)  556 POP_EXCEPT  558 RERAISE(1)
```

#### `ProxyTest.test_reuse`

```text
  -   (compiler-generated)
      0 MAKE_CELL(peers)
 70   async def test_reuse(self):
      2 RETURN_GENERATOR  4 POP_TOP  6 RESUME(0)
 71   peers = []
      8 BUILD_LIST(0)  10 STORE_DEREF(peers)
 72   async def backend(reader, writer):
      12 LOAD_FAST_BORROW(peers)  14 BUILD_TUPLE(1)  16 LOAD_CONST(backend)  18 MAKE_FUNCTION
      20 SET_FUNCTION_ATTRIBUTE(closure)  22 STORE_FAST(backend)
 78   routes = Routes()
      24 LOAD_GLOBAL(Routes + NULL)  34 CALL(0)  42 STORE_FAST(routes)
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      44 LOAD_GLOBAL(asyncio)  54 LOAD_ATTR(start_server)  74 PUSH_NULL  76 LOAD_FAST_BORROW(backend)
      78 LOAD_CONST('127.0.0.1')  80 LOAD_SMALL_INT(0)  82 CALL(3)  90 GET_AWAITABLE(0)
      92 LOAD_CONST(None)
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      94 SEND(to 104)  98 YIELD_VALUE(1)  100 RESUME(3)  102 JUMP_BACKWARD_NO_INTERRUPT(to 94)
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      104 END_SEND  106 COPY(1)  108 LOAD_SPECIAL(__aexit__)  110 SWAP(2)  112 SWAP(3)
      114 LOAD_SPECIAL(__aenter__)  116 CALL(0)  124 GET_AWAITABLE(1)  126 LOAD_CONST(None)
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      128 SEND(to 138)  132 YIELD_VALUE(1)  134 RESUME(3)  136 JUMP_BACKWARD_NO_INTERRUPT(to 128)
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      138 END_SEND  140 STORE_FAST(worker)
 80   routes.update([worker.sockets[0].getsockname()[1]])
      142 LOAD_FAST_BORROW(routes)  144 LOAD_ATTR(update + NULL|self)  164 LOAD_FAST_BORROW(worker)
      166 LOAD_ATTR(sockets)  186 LOAD_SMALL_INT(0)  188 BINARY_OP([])  200 LOAD_ATTR(getsockname + NULL|self)
      220 CALL(0)  228 LOAD_SMALL_INT(1)  230 BINARY_OP([])  242 BUILD_LIST(1)  244 CALL(1)
      252 POP_TOP
 81   async with await listen(routes) as proxy:
      254 LOAD_GLOBAL(listen + NULL)  264 LOAD_FAST_BORROW(routes)  266 CALL(1)  274 GET_AWAITABLE(0)
      276 LOAD_CONST(None)
 81   async with await listen(routes) as proxy:
      278 SEND(to 288)  282 YIELD_VALUE(1)  284 RESUME(3)  286 JUMP_BACKWARD_NO_INTERRUPT(to 278)
 81   async with await listen(routes) as proxy:
      288 END_SEND  290 COPY(1)  292 LOAD_SPECIAL(__aexit__)  294 SWAP(2)  296 SWAP(3)
      298 LOAD_SPECIAL(__aenter__)  300 CALL(0)  308 GET_AWAITABLE(1)  310 LOAD_CONST(None)
 81   async with await listen(routes) as proxy:
      312 SEND(to 322)  316 YIELD_VALUE(1)  318 RESUME(3)  320 JUMP_BACKWARD_NO_INTERRUPT(to 312)
 81   async with await listen(routes) as proxy:
      322 END_SEND  324 STORE_FAST(proxy)
 82   for _ in range(2):
      326 LOAD_GLOBAL(range + NULL)  336 LOAD_SMALL_INT(2)  338 CALL(1)  346 GET_ITER
 82   for _ in range(2):
      348 FOR_ITER(to 696)  352 STORE_FAST(_)
 83   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      354 LOAD_GLOBAL(asyncio)  364 LOAD_ATTR(open_connection)  384 PUSH_NULL  386 LOAD_FAST_BORROW(proxy)
      388 LOAD_ATTR(sockets)  408 LOAD_SMALL_INT(0)  410 BINARY_OP([])  422 LOAD_ATTR(getsockname + NULL|self)
      442 CALL(0)  450 PUSH_NULL  452 CALL_FUNCTION_EX  454 GET_AWAITABLE(0)  456 LOAD_CONST(None)
 83   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      458 SEND(to 468)  462 YIELD_VALUE(1)  464 RESUME(3)  466 JUMP_BACKWARD_NO_INTERRUPT(to 458)
 83   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      468 END_SEND  470 UNPACK_SEQUENCE(2)  474 STORE_FAST_STORE_FAST(reader, writer)
 84   writer.write(b"GET / HTTP/1.1\r\nHost: demo\r\n\r\n")
      476 LOAD_FAST_BORROW(writer)  478 LOAD_ATTR(write + NULL|self)  498 LOAD_CONST(b'GET / HTTP/1.1\r\nHost: demo\r\n\r\n')
      500 CALL(1)  508 POP_TOP
 85   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"x"))
      510 LOAD_FAST(self)  512 LOAD_ATTR(assertTrue + NULL|self)  532 LOAD_GLOBAL(asyncio)
      542 LOAD_ATTR(wait_for)  562 PUSH_NULL  564 LOAD_FAST_BORROW(reader)  566 LOAD_ATTR(read + NULL|self)
      586 CALL(0)  594 LOAD_SMALL_INT(2)  596 CALL(2)  604 GET_AWAITABLE(0)  606 LOAD_CONST(None)
 85   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"x"))
      608 SEND(to 618)  612 YIELD_VALUE(1)  614 RESUME(3)  616 JUMP_BACKWARD_NO_INTERRUPT(to 608)
 85   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"x"))
      618 END_SEND  620 LOAD_ATTR(endswith + NULL|self)  640 LOAD_CONST(b'x')  642 CALL(1)
      650 CALL(1)  658 POP_TOP
 86   writer.close()
      660 LOAD_FAST_BORROW(writer)  662 LOAD_ATTR(close + NULL|self)  682 CALL(0)
      690 POP_TOP  692 JUMP_BACKWARD(to 348)
 82   for _ in range(2):
      696 END_FOR  698 POP_ITER
 87   routes.update([])
      700 LOAD_FAST_BORROW(routes)  702 LOAD_ATTR(update + NULL|self)  722 BUILD_LIST(0)
      724 CALL(1)  732 POP_TOP
 81   async with await listen(routes) as proxy:
      734 LOAD_CONST(None)  736 LOAD_CONST(None)  738 LOAD_CONST(None)  740 CALL(3)
      748 GET_AWAITABLE(2)  750 LOAD_CONST(None)
 81   async with await listen(routes) as proxy:
      752 SEND(to 762)  756 YIELD_VALUE(1)  758 RESUME(3)  760 JUMP_BACKWARD_NO_INTERRUPT(to 752)
 81   async with await listen(routes) as proxy:
      762 END_SEND  764 POP_TOP
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      766 LOAD_CONST(None)  768 LOAD_CONST(None)  770 LOAD_CONST(None)  772 CALL(3)
      780 GET_AWAITABLE(2)  782 LOAD_CONST(None)
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      784 SEND(to 794)  788 YIELD_VALUE(1)  790 RESUME(3)  792 JUMP_BACKWARD_NO_INTERRUPT(to 784)
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      794 END_SEND  796 POP_TOP
 88   self.assertIs(peers[0], peers[1])
      798 LOAD_FAST_BORROW(self)  800 LOAD_ATTR(assertIs + NULL|self)  820 LOAD_DEREF(peers)
      822 LOAD_SMALL_INT(0)  824 BINARY_OP([])  836 LOAD_DEREF(peers)  838 LOAD_SMALL_INT(1)
      840 BINARY_OP([])  852 CALL(2)  860 POP_TOP  862 LOAD_CONST(None)  864 RETURN_VALUE
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      866 CLEANUP_THROW  868 EXTENDED_ARG(1)  870 JUMP_BACKWARD_NO_INTERRUPT(to 104)
      872 CLEANUP_THROW  874 EXTENDED_ARG(1)  876 JUMP_BACKWARD_NO_INTERRUPT(to 138)
 81   async with await listen(routes) as proxy:
      878 CLEANUP_THROW  880 EXTENDED_ARG(1)  882 JUMP_BACKWARD_NO_INTERRUPT(to 288)
      884 CLEANUP_THROW  886 EXTENDED_ARG(1)  888 JUMP_BACKWARD_NO_INTERRUPT(to 322)
 83   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      890 CLEANUP_THROW  892 JUMP_BACKWARD_NO_INTERRUPT(to 468)
 85   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"x"))
      894 CLEANUP_THROW  896 JUMP_BACKWARD_NO_INTERRUPT(to 618)
 81   async with await listen(routes) as proxy:
      898 CLEANUP_THROW  900 JUMP_BACKWARD_NO_INTERRUPT(to 762)  902 PUSH_EXC_INFO
      904 WITH_EXCEPT_START  906 GET_AWAITABLE(2)  908 LOAD_CONST(None)
 81   async with await listen(routes) as proxy:
      910 SEND(to 922)  914 YIELD_VALUE(1)  916 RESUME(3)  918 JUMP_BACKWARD_NO_INTERRUPT(to 910)
      920 CLEANUP_THROW
 81   async with await listen(routes) as proxy:
      922 END_SEND  924 TO_BOOL  932 POP_JUMP_IF_TRUE(to 940)  936 NOT_TAKEN  938 RERAISE(2)
 81   async with await listen(routes) as proxy:
      940 POP_TOP  942 POP_EXCEPT  944 POP_TOP  946 POP_TOP  948 POP_TOP  950 JUMP_BACKWARD_NO_INTERRUPT(to 766)
  -   (compiler-generated)
      952 COPY(3)  954 POP_EXCEPT  956 RERAISE(1)
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      958 CLEANUP_THROW  960 JUMP_BACKWARD_NO_INTERRUPT(to 794)  962 PUSH_EXC_INFO
      964 WITH_EXCEPT_START  966 GET_AWAITABLE(2)  968 LOAD_CONST(None)
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      970 SEND(to 982)  974 YIELD_VALUE(1)  976 RESUME(3)  978 JUMP_BACKWARD_NO_INTERRUPT(to 970)
      980 CLEANUP_THROW
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      982 END_SEND  984 TO_BOOL  992 POP_JUMP_IF_TRUE(to 1000)  996 NOT_TAKEN  998 RERAISE(2)
 79   async with await asyncio.start_server(backend, "127.0.0.1", 0) as worker:
      1000 POP_TOP  1002 POP_EXCEPT  1004 POP_TOP  1006 POP_TOP  1008 POP_TOP  1010 JUMP_BACKWARD_NO_INTERRUPT(to 798)
  -   (compiler-generated)
      1012 COPY(3)  1014 POP_EXCEPT  1016 RERAISE(1)  1018 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      1020 RERAISE(1)
```

#### `ProxyTest.test_reuse.<locals>.backend`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 72   async def backend(reader, writer):
      2 RETURN_GENERATOR  4 POP_TOP  6 RESUME(0)
 73   for _ in range(2):
      8 LOAD_GLOBAL(range + NULL)  18 LOAD_SMALL_INT(2)  20 CALL(1)  28 GET_ITER
 73   for _ in range(2):
      30 FOR_ITER(to 158)  34 STORE_FAST(_)
 74   await reader.readuntil(b"\r\n\r\n")
      36 LOAD_FAST_BORROW(reader)  38 LOAD_ATTR(readuntil + NULL|self)  58 LOAD_CONST(b'\r\n\r\n')
      60 CALL(1)  68 GET_AWAITABLE(0)  70 LOAD_CONST(None)
 74   await reader.readuntil(b"\r\n\r\n")
      72 SEND(to 82)  76 YIELD_VALUE(1)  78 RESUME(3)  80 JUMP_BACKWARD_NO_INTERRUPT(to 72)
 74   await reader.readuntil(b"\r\n\r\n")
      82 END_SEND  84 POP_TOP
 75   peers.append(writer)
      86 LOAD_DEREF(peers)  88 LOAD_ATTR(append + NULL|self)  108 LOAD_FAST_BORROW(writer)
      110 CALL(1)  118 POP_TOP
 76   writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 1\r\n\r\nx")
      120 LOAD_FAST_BORROW(writer)  122 LOAD_ATTR(write + NULL|self)  142 LOAD_CONST(b'HTTP/1.1 200 OK\r\nContent-Length: 1\r\n\r\nx')
      144 CALL(1)  152 POP_TOP  154 JUMP_BACKWARD(to 30)
 73   for _ in range(2):
      158 END_FOR  160 POP_ITER
 77   writer.close()
      162 LOAD_FAST_BORROW(writer)  164 LOAD_ATTR(close + NULL|self)  184 CALL(0)
      192 POP_TOP  194 LOAD_CONST(None)  196 RETURN_VALUE
 74   await reader.readuntil(b"\r\n\r\n")
      198 CLEANUP_THROW  200 JUMP_BACKWARD_NO_INTERRUPT(to 82)
  -   (compiler-generated)
      202 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  204 RERAISE(1)
```
