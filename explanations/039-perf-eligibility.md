# 039 — Apply routing policies only to eligible backends

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `d87f7a0`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/039-perf-eligibility.md`.

- `minikube_py/proxy/routing.py` at blob `56978979c9283a3cefabce3aaba66880a4374dd4`
- `test_proxy.py` at blob `67ffd1ee14cb9aa92ac5c1719b00101f681afacc`

`python3 -m unittest test_proxy.ProxyTest.test_eligible_least test_proxy.ProxyTest.test_sticky_fallback test_proxy.ProxyTest.test_half_open` passed three cases. Both new tests failed before the change. A three-port least selection and finish took 2.13 µs on average.

Each operation selects and releases a worker with one permanently open
circuit. Time and transient storage for eligibility grow with the port count.
Sticky fallback may scan a long interval of ineligible ring entries.
The timed policy is least-connections. Only clock and memory work are involved.

[Step-by-step explanation](039-explain-eligibility.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 50,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 50000 -s 'from minikube_py.proxy.routing import Routes; r=Routes("least"); r.update([8001,8002,8003]); r.active.update({8001:10,8002:1}); r.retry[8003]=float("inf")' 'r.finish(r.choose({}))'
```

Batch times in ns were 161270067, 95675147, 106657319, 91921976, 92543111, 114818702, 93064644, 109460434, 93996990.

- Mean = 959,408,390 / 450,000 = **2,132.02 ns/op**.
- Idealized local target = fastest batch / 50,000 = **1,838.44 ns/op**.
  Gap = 293.58 ns/op or 15.97%.
- Practical target = third fastest batch / 50,000 = **1,861.29 ns/op**.
  Gap = 270.73 ns/op or 14.55%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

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
  2   from collections import Counter, defaultdict, deque
      14 LOAD_SMALL_INT(0)  16 LOAD_CONST(('Counter', 'defaultdict', 'deque'))  18 IMPORT_NAME(collections)
      20 IMPORT_FROM(Counter)  22 STORE_NAME(Counter)  24 IMPORT_FROM(defaultdict)
      26 STORE_NAME(defaultdict)  28 IMPORT_FROM(deque)  30 STORE_NAME(deque)  32 POP_TOP
  3   from bisect import bisect_left
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(('bisect_left',))  38 IMPORT_NAME(bisect)
      40 IMPORT_FROM(bisect_left)  42 STORE_NAME(bisect_left)  44 POP_TOP
  4   from hashlib import blake2b
      46 LOAD_SMALL_INT(0)  48 LOAD_CONST(('blake2b',))  50 IMPORT_NAME(hashlib)  52 IMPORT_FROM(blake2b)
      54 STORE_NAME(blake2b)  56 POP_TOP
  5   from minikube_py.proxy.limits import Buckets
      58 LOAD_SMALL_INT(0)  60 LOAD_CONST(('Buckets',))  62 IMPORT_NAME(minikube_py.proxy.limits)
      64 IMPORT_FROM(Buckets)  66 STORE_NAME(Buckets)  68 POP_TOP
  8   def digest(data):
      70 LOAD_CONST(digest)  72 MAKE_FUNCTION  74 STORE_NAME(digest)
 12   class Routes:
      76 LOAD_BUILD_CLASS  78 PUSH_NULL  80 LOAD_CONST(Routes)  82 MAKE_FUNCTION  84 LOAD_CONST('Routes')
      86 CALL(2)  94 STORE_NAME(Routes)  96 LOAD_CONST(None)  98 RETURN_VALUE
```

#### `digest`

```text
  8   def digest(data):
      0 RESUME(0)
  9   return blake2b(data, digest_size=8).digest()
      2 LOAD_GLOBAL(blake2b + NULL)  12 LOAD_FAST_BORROW(data)  14 LOAD_SMALL_INT(8)
      16 LOAD_CONST(('digest_size',))  18 CALL_KW(2)  26 LOAD_ATTR(digest + NULL|self)
      46 CALL(0)  54 RETURN_VALUE
```

#### `Routes`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 12   class Routes:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Routes')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(12)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 13   def __init__(self, policy="round", rate=0):
      20 LOAD_CONST(('round', 0))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION  26 SET_FUNCTION_ATTRIBUTE(defaults)
      28 STORE_NAME(__init__)
 23   def discard(self, port):
      30 LOAD_CONST(discard)  32 MAKE_FUNCTION  34 STORE_NAME(discard)
 29   def update(self, ports):
      36 LOAD_CONST(update)  38 MAKE_FUNCTION  40 STORE_NAME(update)
 42   def choose(self, headers):
      42 LOAD_CONST(choose)  44 MAKE_FUNCTION  46 STORE_NAME(choose)
 63   def finish(self, port, failed=False):
      48 LOAD_CONST((False,))  50 LOAD_CONST(finish)  52 MAKE_FUNCTION  54 SET_FUNCTION_ATTRIBUTE(defaults)
      56 STORE_NAME(finish)  58 LOAD_CONST(('active', 'buckets', 'idle', 'policy', 'ports', 'recent', 'retry', 'ring', 'turn'))
      60 STORE_NAME(__static_attributes__)  62 LOAD_FAST_BORROW(__classdict__)  64 STORE_NAME(__classdictcell__)
      66 LOAD_CONST(None)  68 RETURN_VALUE
```

#### `Routes.__init__`

```text
 13   def __init__(self, policy="round", rate=0):
      0 RESUME(0)
 14   self.buckets = Buckets(rate)
      2 LOAD_GLOBAL(Buckets + NULL)  12 LOAD_FAST_BORROW(rate)  14 CALL(1)  22 LOAD_FAST_BORROW(self)
      24 STORE_ATTR(buckets)
 15   self.policy = policy
      34 LOAD_FAST_BORROW_LOAD_FAST_BORROW(policy, self)  36 STORE_ATTR(policy)
 16   self.ports = []
      46 BUILD_LIST(0)  48 LOAD_FAST_BORROW(self)  50 STORE_ATTR(ports)
 17   self.active = Counter()
      60 LOAD_GLOBAL(Counter + NULL)  70 CALL(0)  78 LOAD_FAST_BORROW(self)  80 STORE_ATTR(active)
 18   self.turn = 0
      90 LOAD_SMALL_INT(0)  92 LOAD_FAST_BORROW(self)  94 STORE_ATTR(turn)
 19   self.recent = defaultdict(lambda: deque(maxlen=5))
      104 LOAD_GLOBAL(defaultdict + NULL)  114 LOAD_CONST(<lambda>)  116 MAKE_FUNCTION
      118 CALL(1)  126 LOAD_FAST_BORROW(self)  128 STORE_ATTR(recent)
 20   self.retry = {}
      138 BUILD_MAP(0)  140 LOAD_FAST_BORROW(self)  142 STORE_ATTR(retry)
 21   self.idle = {}
      152 BUILD_MAP(0)  154 LOAD_FAST_BORROW(self)  156 STORE_ATTR(idle)  166 LOAD_CONST(None)
      168 RETURN_VALUE
```

#### `Routes.__init__.<locals>.<lambda>`

```text
 19   self.recent = defaultdict(lambda: deque(maxlen=5))
      0 RESUME(0)  2 LOAD_GLOBAL(deque + NULL)  12 LOAD_SMALL_INT(5)  14 LOAD_CONST(('maxlen',))
      16 CALL_KW(1)  24 RETURN_VALUE
```

#### `Routes.discard`

```text
 23   def discard(self, port):
      0 RESUME(0)
 24   if port in self.idle:
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, self)  4 LOAD_ATTR(idle)  24 CONTAINS_OP(in)
      28 POP_JUMP_IF_FALSE(to 162)  32 NOT_TAKEN
 25   _, writer, timer = self.idle.pop(port)
      34 LOAD_FAST_BORROW(self)  36 LOAD_ATTR(idle)  56 LOAD_ATTR(pop + NULL|self)
      76 LOAD_FAST_BORROW(port)  78 CALL(1)  86 UNPACK_SEQUENCE(3)  90 STORE_FAST_STORE_FAST(_, writer)
      92 STORE_FAST(timer)
 26   timer.cancel()
      94 LOAD_FAST_BORROW(timer)  96 LOAD_ATTR(cancel + NULL|self)  116 CALL(0)  124 POP_TOP
 27   writer.close()
      126 LOAD_FAST_BORROW(writer)  128 LOAD_ATTR(close + NULL|self)  148 CALL(0)
      156 POP_TOP  158 LOAD_CONST(None)  160 RETURN_VALUE
 24   if port in self.idle:
      162 LOAD_CONST(None)  164 RETURN_VALUE
```

#### `Routes.update`

```text
 29   def update(self, ports):
      0 RESUME(0)
 30   if self.ports == ports:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(ports)  24 LOAD_FAST_BORROW(ports)  26 COMPARE_OP(bool(==))
      30 POP_JUMP_IF_FALSE(to 40)  34 NOT_TAKEN
 31   return
      36 LOAD_CONST(None)  38 RETURN_VALUE
 32   self.ports = list(ports)
      40 LOAD_GLOBAL(list + NULL)  50 LOAD_FAST_BORROW(ports)  52 CALL(1)  60 LOAD_FAST_BORROW(self)
      62 STORE_ATTR(ports)
 33   for port in self.idle.keys() - set(ports):
      72 LOAD_FAST_BORROW(self)  74 LOAD_ATTR(idle)  94 LOAD_ATTR(keys + NULL|self)
      114 CALL(0)  122 LOAD_GLOBAL(set + NULL)  132 LOAD_FAST_BORROW(ports)  134 CALL(1)
      142 BINARY_OP(-)  154 GET_ITER
 33   for port in self.idle.keys() - set(ports):
      156 FOR_ITER(to 200)  160 STORE_FAST(port)
 34   self.discard(port)
      162 LOAD_FAST_BORROW(self)  164 LOAD_ATTR(discard + NULL|self)  184 LOAD_FAST_BORROW(port)
      186 CALL(1)  194 POP_TOP  196 JUMP_BACKWARD(to 156)
 33   for port in self.idle.keys() - set(ports):
      200 END_FOR  202 POP_ITER
 35   for port in self.recent.keys() - set(ports):
      204 LOAD_FAST_BORROW(self)  206 LOAD_ATTR(recent)  226 LOAD_ATTR(keys + NULL|self)
      246 CALL(0)  254 LOAD_GLOBAL(set + NULL)  264 LOAD_FAST_BORROW(ports)  266 CALL(1)
      274 BINARY_OP(-)  286 GET_ITER
 35   for port in self.recent.keys() - set(ports):
      288 FOR_ITER(to 380)  292 STORE_FAST(port)
 36   del self.recent[port]
      294 LOAD_FAST_BORROW(self)  296 LOAD_ATTR(recent)  316 LOAD_FAST_BORROW(port)
      318 DELETE_SUBSCR
 37   self.retry.pop(port, None)
      320 LOAD_FAST_BORROW(self)  322 LOAD_ATTR(retry)  342 LOAD_ATTR(pop + NULL|self)
      362 LOAD_FAST_BORROW(port)  364 LOAD_CONST(None)  366 CALL(2)  374 POP_TOP  376 JUMP_BACKWARD(to 288)
 35   for port in self.recent.keys() - set(ports):
      380 END_FOR  382 POP_ITER
 38   if self.policy == "sticky":
      384 LOAD_FAST_BORROW(self)  386 LOAD_ATTR(policy)  406 LOAD_CONST('sticky')
      408 COMPARE_OP(bool(==))  412 POP_JUMP_IF_FALSE(to 468)  416 NOT_TAKEN
 39   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      418 LOAD_GLOBAL(sorted + NULL)  428 LOAD_CONST(<genexpr>)  430 MAKE_FUNCTION
 40   for port in ports for i in range(100))
      432 LOAD_FAST_BORROW(ports)  434 GET_ITER
 39   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      436 CALL(0)  444 CALL(1)  452 LOAD_FAST_BORROW(self)  454 STORE_ATTR(ring)  464 LOAD_CONST(None)
      466 RETURN_VALUE
 38   if self.policy == "sticky":
      468 LOAD_CONST(None)  470 RETURN_VALUE
```

#### `Routes.update.<locals>.<genexpr>`

```text
 39   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 40   for port in ports for i in range(100))
      8 FOR_ITER(to 122)  12 STORE_FAST(port)  14 LOAD_GLOBAL(range + NULL)  24 LOAD_SMALL_INT(100)
      26 CALL(1)  34 GET_ITER
 40   for port in ports for i in range(100))
      36 FOR_ITER(to 114)  40 STORE_FAST(i)
 39   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      42 LOAD_GLOBAL(digest + NULL)  52 LOAD_FAST_BORROW(port)  54 FORMAT_SIMPLE  56 LOAD_CONST('/')
      58 LOAD_FAST_BORROW(i)  60 FORMAT_SIMPLE  62 BUILD_STRING(3)  64 LOAD_ATTR(encode + NULL|self)
      84 CALL(0)  92 CALL(1)  100 LOAD_FAST_BORROW(port)  102 BUILD_TUPLE(2)  104 YIELD_VALUE(0)
      106 RESUME(5)  108 POP_TOP  110 JUMP_BACKWARD(to 36)
 40   for port in ports for i in range(100))
      114 END_FOR  116 POP_ITER
 39   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      118 JUMP_BACKWARD(to 8)
 40   for port in ports for i in range(100))
      122 END_FOR  124 POP_ITER  126 LOAD_CONST(None)  128 RETURN_VALUE
  -   (compiler-generated)
      130 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  132 RERAISE(1)
```

#### `Routes.choose`

```text
 42   def choose(self, headers):
      0 RESUME(0)
 43   now = monotonic()
      2 LOAD_GLOBAL(monotonic + NULL)  12 CALL(0)  20 STORE_FAST(now)
 44   eligible = [p for p in self.ports if p not in self.retry
      22 LOAD_FAST_BORROW(self)  24 LOAD_ATTR(ports)  44 GET_ITER  46 LOAD_FAST_AND_CLEAR(p)
      48 SWAP(2)  50 BUILD_LIST(0)  52 SWAP(2)
 44   eligible = [p for p in self.ports if p not in self.retry
      54 FOR_ITER(to 204)  58 STORE_FAST_LOAD_FAST(p, p)  60 LOAD_FAST_BORROW(self)
      62 LOAD_ATTR(retry)  82 CONTAINS_OP(not in)  86 POP_JUMP_IF_TRUE(to 196)  90 NOT_TAKEN
 45   or (now >= self.retry[p] and not self.active[p])]
      92 LOAD_FAST_BORROW_LOAD_FAST_BORROW(now, self)  94 LOAD_ATTR(retry)  114 LOAD_FAST_BORROW(p)
      116 BINARY_OP([])  128 COMPARE_OP(bool(>=))
 44   eligible = [p for p in self.ports if p not in self.retry
      132 POP_JUMP_IF_TRUE(to 142)  136 NOT_TAKEN  138 JUMP_BACKWARD(to 54)
 45   or (now >= self.retry[p] and not self.active[p])]
      142 LOAD_FAST_BORROW(self)  144 LOAD_ATTR(active)  164 LOAD_FAST_BORROW(p)  166 BINARY_OP([])
      178 TO_BOOL
 44   eligible = [p for p in self.ports if p not in self.retry
      186 POP_JUMP_IF_FALSE(to 196)  190 NOT_TAKEN  192 JUMP_BACKWARD(to 54)
 44   eligible = [p for p in self.ports if p not in self.retry
      196 LOAD_FAST_BORROW(p)  198 LIST_APPEND(2)  200 JUMP_BACKWARD(to 54)
 44   eligible = [p for p in self.ports if p not in self.retry
      204 END_FOR  206 POP_ITER  208 STORE_FAST(eligible)  210 STORE_FAST(p)
 46   if not eligible:
      212 LOAD_FAST_BORROW(eligible)  214 TO_BOOL  222 POP_JUMP_IF_TRUE(to 232)  226 NOT_TAKEN
 47   return None
      228 LOAD_CONST(None)  230 RETURN_VALUE
 48   start = self.turn % len(eligible)
      232 LOAD_FAST_BORROW(self)  234 LOAD_ATTR(turn)  254 LOAD_GLOBAL(len + NULL)
      264 LOAD_FAST_BORROW(eligible)  266 CALL(1)  274 BINARY_OP(%)  286 STORE_FAST(start)
 49   self.turn += 1
      288 LOAD_FAST_BORROW(self)  290 COPY(1)  292 LOAD_ATTR(turn)  312 LOAD_SMALL_INT(1)
      314 BINARY_OP(+=)  326 SWAP(2)  328 STORE_ATTR(turn)
 50   port = eligible[start]
      338 LOAD_FAST_BORROW_LOAD_FAST_BORROW(eligible, start)  340 BINARY_OP([])
      352 STORE_FAST(port)
 51   if self.policy == "least":
      354 LOAD_FAST_BORROW(self)  356 LOAD_ATTR(policy)  376 LOAD_CONST('least')  378 COMPARE_OP(bool(==))
      382 POP_JUMP_IF_FALSE(to 480)  386 NOT_TAKEN
 52   order = eligible[start:] + eligible[:start]
      388 LOAD_FAST_BORROW_LOAD_FAST_BORROW(eligible, start)  390 LOAD_CONST(None)
      392 BINARY_SLICE  394 LOAD_FAST_BORROW(eligible)  396 LOAD_CONST(None)  398 LOAD_FAST_BORROW(start)
      400 BINARY_SLICE  402 BINARY_OP(+)  414 STORE_FAST(order)
 53   port = min(order, key=self.active.__getitem__)
      416 LOAD_GLOBAL(min + NULL)  426 LOAD_FAST_BORROW_LOAD_FAST_BORROW(order, self)
      428 LOAD_ATTR(active)  448 LOAD_ATTR(__getitem__)  468 LOAD_CONST(('key',))
      470 CALL_KW(2)  478 STORE_FAST(port)
 54   if self.policy == "sticky" and b"x-session" in headers:
      480 LOAD_FAST_BORROW(self)  482 LOAD_ATTR(policy)  502 LOAD_CONST('sticky')
      504 COMPARE_OP(bool(==))  508 POP_JUMP_IF_FALSE(to 868)  512 NOT_TAKEN  514 LOAD_CONST(b'x-session')
      516 LOAD_FAST_BORROW(headers)  518 CONTAINS_OP(in)  522 POP_JUMP_IF_FALSE(to 868)
      526 NOT_TAKEN
 55   index = bisect_left(self.ring, (digest(headers[b"x-session"]),))
      528 LOAD_GLOBAL(bisect_left + NULL)  538 LOAD_FAST_BORROW(self)  540 LOAD_ATTR(ring)
      560 LOAD_GLOBAL(digest + NULL)  570 LOAD_FAST_BORROW(headers)  572 LOAD_CONST(b'x-session')
      574 BINARY_OP([])  586 CALL(1)  594 BUILD_TUPLE(1)  596 CALL(2)  604 STORE_FAST(index)
 56   allowed = set(eligible)
      606 LOAD_GLOBAL(set + NULL)  616 LOAD_FAST_BORROW(eligible)  618 CALL(1)  626 STORE_FAST(allowed)
 57   while self.ring[index % len(self.ring)][1] not in allowed:
      628 LOAD_FAST_BORROW(self)  630 LOAD_ATTR(ring)  650 LOAD_FAST_BORROW(index)
      652 LOAD_GLOBAL(len + NULL)  662 LOAD_FAST_BORROW(self)  664 LOAD_ATTR(ring)
      684 CALL(1)  692 BINARY_OP(%)  704 BINARY_OP([])  716 LOAD_SMALL_INT(1)  718 BINARY_OP([])
      730 LOAD_FAST_BORROW(allowed)  732 CONTAINS_OP(not in)  736 POP_JUMP_IF_FALSE(to 764)
      740 NOT_TAKEN
 58   index += 1
      742 LOAD_FAST_BORROW(index)  744 LOAD_SMALL_INT(1)  746 BINARY_OP(+=)  758 STORE_FAST(index)
      760 JUMP_BACKWARD(to 628)
 59   port = self.ring[index % len(self.ring)][1]
      764 LOAD_FAST_BORROW(self)  766 LOAD_ATTR(ring)  786 LOAD_FAST_BORROW(index)
      788 LOAD_GLOBAL(len + NULL)  798 LOAD_FAST_BORROW(self)  800 LOAD_ATTR(ring)
      820 CALL(1)  828 BINARY_OP(%)  840 BINARY_OP([])  852 LOAD_SMALL_INT(1)  854 BINARY_OP([])
      866 STORE_FAST(port)
 60   self.active[port] += 1
      868 LOAD_FAST_BORROW(self)  870 LOAD_ATTR(active)  890 LOAD_FAST_BORROW(port)
      892 COPY(2)  894 COPY(2)  896 BINARY_OP([])  908 LOAD_SMALL_INT(1)  910 BINARY_OP(+=)
      922 SWAP(3)  924 SWAP(2)  926 STORE_SUBSCR
 61   return port
      930 LOAD_FAST_BORROW(port)  932 RETURN_VALUE
  -   (compiler-generated)
      934 SWAP(2)  936 POP_TOP
 44   eligible = [p for p in self.ports if p not in self.retry
      938 SWAP(2)  940 STORE_FAST(p)  942 RERAISE(0)
```

#### `Routes.finish`

```text
 63   def finish(self, port, failed=False):
      0 RESUME(0)
 64   self.active[port] -= 1
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(active)  24 LOAD_FAST_BORROW(port)  26 COPY(2)
      28 COPY(2)  30 BINARY_OP([])  42 LOAD_SMALL_INT(1)  44 BINARY_OP(-=)  56 SWAP(3)
      58 SWAP(2)  60 STORE_SUBSCR
 65   if not self.active[port]:
      64 LOAD_FAST_BORROW(self)  66 LOAD_ATTR(active)  86 LOAD_FAST_BORROW(port)  88 BINARY_OP([])
      100 TO_BOOL  108 POP_JUMP_IF_TRUE(to 140)  112 NOT_TAKEN
 66   del self.active[port]
      114 LOAD_FAST_BORROW(self)  116 LOAD_ATTR(active)  136 LOAD_FAST_BORROW(port)
      138 DELETE_SUBSCR
 67   if port not in self.ports:
      140 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, self)  142 LOAD_ATTR(ports)  162 CONTAINS_OP(not in)
      166 POP_JUMP_IF_FALSE(to 176)  170 NOT_TAKEN
 68   return
      172 LOAD_CONST(None)  174 RETURN_VALUE
 69   history = self.recent[port]
      176 LOAD_FAST_BORROW(self)  178 LOAD_ATTR(recent)  198 LOAD_FAST_BORROW(port)
      200 BINARY_OP([])  212 STORE_FAST(history)
 70   if port in self.retry:
      214 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, self)  216 LOAD_ATTR(retry)  236 CONTAINS_OP(in)
      240 POP_JUMP_IF_FALSE(to 506)  244 NOT_TAKEN
 71   if self.active[port] or monotonic() < self.retry[port]:
      246 LOAD_FAST_BORROW(self)  248 LOAD_ATTR(active)  268 LOAD_FAST_BORROW(port)
      270 BINARY_OP([])  282 TO_BOOL  290 POP_JUMP_IF_TRUE(to 360)  294 NOT_TAKEN  296 LOAD_GLOBAL(monotonic + NULL)
      306 CALL(0)  314 LOAD_FAST_BORROW(self)  316 LOAD_ATTR(retry)  336 LOAD_FAST_BORROW(port)
      338 BINARY_OP([])  350 COMPARE_OP(bool(<))  354 POP_JUMP_IF_FALSE(to 364)  358 NOT_TAKEN
 72   return
      360 LOAD_CONST(None)  362 RETURN_VALUE
 73   if failed:
      364 LOAD_FAST_BORROW(failed)  366 TO_BOOL  374 POP_JUMP_IF_FALSE(to 444)  378 NOT_TAKEN
 74   self.retry[port] = monotonic() + 2
      380 LOAD_GLOBAL(monotonic + NULL)  390 CALL(0)  398 LOAD_SMALL_INT(2)  400 BINARY_OP(+)
      412 LOAD_FAST_BORROW(self)  414 LOAD_ATTR(retry)  434 LOAD_FAST_BORROW(port)
      436 STORE_SUBSCR
 78   return
      440 LOAD_CONST(None)  442 RETURN_VALUE
 76   del self.retry[port]
      444 LOAD_FAST_BORROW(self)  446 LOAD_ATTR(retry)  466 LOAD_FAST_BORROW(port)
      468 DELETE_SUBSCR
 77   history.clear()
      470 LOAD_FAST_BORROW(history)  472 LOAD_ATTR(clear + NULL|self)  492 CALL(0)
      500 POP_TOP
 78   return
      502 LOAD_CONST(None)  504 RETURN_VALUE
 79   history.append(failed)
      506 LOAD_FAST_BORROW(history)  508 LOAD_ATTR(append + NULL|self)  528 LOAD_FAST_BORROW(failed)
      530 CALL(1)  538 POP_TOP
 80   if len(history) == 5 and sum(history) >= 3:
      540 LOAD_GLOBAL(len + NULL)  550 LOAD_FAST_BORROW(history)  552 CALL(1)  560 LOAD_SMALL_INT(5)
      562 COMPARE_OP(bool(==))  566 POP_JUMP_IF_FALSE(to 672)  570 NOT_TAKEN  572 LOAD_GLOBAL(sum + NULL)
      582 LOAD_FAST_BORROW(history)  584 CALL(1)  592 LOAD_SMALL_INT(3)  594 COMPARE_OP(bool(>=))
      598 POP_JUMP_IF_FALSE(to 668)  602 NOT_TAKEN
 81   self.retry[port] = monotonic() + 2
      604 LOAD_GLOBAL(monotonic + NULL)  614 CALL(0)  622 LOAD_SMALL_INT(2)  624 BINARY_OP(+)
      636 LOAD_FAST_BORROW(self)  638 LOAD_ATTR(retry)  658 LOAD_FAST_BORROW(port)
      660 STORE_SUBSCR  664 LOAD_CONST(None)  666 RETURN_VALUE
 80   if len(history) == 5 and sum(history) >= 3:
      668 LOAD_CONST(None)  670 RETURN_VALUE
 80   if len(history) == 5 and sum(history) >= 3:
      672 LOAD_CONST(None)  674 RETURN_VALUE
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
      50 LOAD_CONST(test_reuse)  52 MAKE_FUNCTION  54 STORE_NAME(test_reuse)
 90   def test_eligible_least(self):
      56 LOAD_CONST(test_eligible_least)  58 MAKE_FUNCTION  60 STORE_NAME(test_eligible_least)
 97   def test_sticky_fallback(self):
      62 LOAD_CONST(test_sticky_fallback)  64 MAKE_FUNCTION  66 STORE_NAME(test_sticky_fallback)
      68 LOAD_CONST(())  70 STORE_NAME(__static_attributes__)  72 LOAD_FAST_BORROW(__classdict__)
      74 STORE_NAME(__classdictcell__)  76 LOAD_CONST(None)  78 RETURN_VALUE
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

#### `ProxyTest.test_eligible_least`

```text
 90   def test_eligible_least(self):
      0 RESUME(0)
 91   routes = Routes("least")
      2 LOAD_GLOBAL(Routes + NULL)  12 LOAD_CONST('least')  14 CALL(1)  22 STORE_FAST(routes)
 92   routes.update([8001, 8002, 8003])
      24 LOAD_FAST_BORROW(routes)  26 LOAD_ATTR(update + NULL|self)  46 BUILD_LIST(0)
      48 LOAD_CONST((8001, 8002, 8003))  50 LIST_EXTEND(1)  52 CALL(1)  60 POP_TOP
 93   routes.active.update({8001: 10, 8002: 1})
      62 LOAD_FAST_BORROW(routes)  64 LOAD_ATTR(active)  84 LOAD_ATTR(update + NULL|self)
      104 LOAD_CONST(8001)  106 LOAD_SMALL_INT(10)  108 LOAD_CONST(8002)  110 LOAD_SMALL_INT(1)
      112 BUILD_MAP(2)  114 CALL(1)  122 POP_TOP
 94   routes.retry[8003] = float("inf")
      124 LOAD_GLOBAL(float + NULL)  134 LOAD_CONST('inf')  136 CALL(1)  144 LOAD_FAST_BORROW(routes)
      146 LOAD_ATTR(retry)  166 LOAD_CONST(8003)  168 STORE_SUBSCR
 95   self.assertEqual(routes.choose({}), 8002)
      172 LOAD_FAST_BORROW(self)  174 LOAD_ATTR(assertEqual + NULL|self)  194 LOAD_FAST_BORROW(routes)
      196 LOAD_ATTR(choose + NULL|self)  216 BUILD_MAP(0)  218 CALL(1)  226 LOAD_CONST(8002)
      228 CALL(2)  236 POP_TOP  238 LOAD_CONST(None)  240 RETURN_VALUE
```

#### `ProxyTest.test_sticky_fallback`

```text
 97   def test_sticky_fallback(self):
      0 RESUME(0)
 98   opened = Routes("sticky")
      2 LOAD_GLOBAL(Routes + NULL)  12 LOAD_CONST('sticky')  14 CALL(1)  22 STORE_FAST(opened)
 99   removed = Routes("sticky")
      24 LOAD_GLOBAL(Routes + NULL)  34 LOAD_CONST('sticky')  36 CALL(1)  44 STORE_FAST(removed)
100   opened.update([8001, 8002, 8003])
      46 LOAD_FAST_BORROW(opened)  48 LOAD_ATTR(update + NULL|self)  68 BUILD_LIST(0)
      70 LOAD_CONST((8001, 8002, 8003))  72 LIST_EXTEND(1)  74 CALL(1)  82 POP_TOP
101   opened.retry[8003] = float("inf")
      84 LOAD_GLOBAL(float + NULL)  94 LOAD_CONST('inf')  96 CALL(1)  104 LOAD_FAST_BORROW(opened)
      106 LOAD_ATTR(retry)  126 LOAD_CONST(8003)  128 STORE_SUBSCR
102   removed.update([8001, 8002])
      132 LOAD_FAST_BORROW(removed)  134 LOAD_ATTR(update + NULL|self)  154 LOAD_CONST(8001)
      156 LOAD_CONST(8002)  158 BUILD_LIST(2)  160 CALL(1)  168 POP_TOP
103   for i in range(100):
      170 LOAD_GLOBAL(range + NULL)  180 LOAD_SMALL_INT(100)  182 CALL(1)  190 GET_ITER
103   for i in range(100):
      192 FOR_ITER(to 352)  196 STORE_FAST(i)
104   key = {b"x-session": str(i).encode()}
      198 LOAD_CONST(b'x-session')  200 LOAD_GLOBAL(str + NULL)  210 LOAD_FAST_BORROW(i)
      212 CALL(1)  220 LOAD_ATTR(encode + NULL|self)  240 CALL(0)  248 BUILD_MAP(1)
      250 STORE_FAST(key)
105   self.assertEqual(opened.choose(key), removed.choose(key))
      252 LOAD_FAST_BORROW(self)  254 LOAD_ATTR(assertEqual + NULL|self)  274 LOAD_FAST_BORROW(opened)
      276 LOAD_ATTR(choose + NULL|self)  296 LOAD_FAST_BORROW(key)  298 CALL(1)  306 LOAD_FAST_BORROW(removed)
      308 LOAD_ATTR(choose + NULL|self)  328 LOAD_FAST_BORROW(key)  330 CALL(1)  338 CALL(2)
      346 POP_TOP  348 JUMP_BACKWARD(to 192)
103   for i in range(100):
      352 END_FOR  354 POP_ITER  356 LOAD_CONST(None)  358 RETURN_VALUE
```
