# 023 — Select workers by load or a consistent hash ring

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `7ff55dd`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/023-perf-routing.md`.

- `minikube_py/proxy/routing.py` at blob `0190308a9509cfbbc34bfb3aa98e9e5b74c12f2c`

The Python routing check in the report moved only the 3,797 of 10,000 keys on the removed port. Least-connections chose the idle worker. One sticky selection plus release averaged 2.65 µs.

For B ports, building the ring costs O(100B log(100B)) with O(100B)
positions. The timed operation hashes a fixed key and searches 300 positions
in O(log(100B)) plus key length. Least-connections scans B counters. The
work is in memory. No HTTP requests or network waits enter this run.
Only keys assigned to port 8002 moved when it disappeared. This result
does not imply perfect balance.

[Step-by-step explanation](023-explain-routing.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 50,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 50000 -s 'from minikube_py.proxy.routing import Routes; r=Routes("sticky"); r.update([8001,8002,8003]); h={b"x-session":b"42"}' 'r.finish(r.choose(h))'
```

Batch times in ns were 125398179, 125958196, 125576916, 126945698, 125636745, 129851195, 161966220, 152556223, 119636395.

- Mean = 1,193,525,767 / 450,000 = **2,652.28 ns/op**.
- Idealized local target = fastest batch / 50,000 = **2,392.73 ns/op**.
  Gap = 259.55 ns/op or 10.85%.
- Practical target = third fastest batch / 50,000 = **2,511.54 ns/op**.
  Gap = 140.74 ns/op or 5.60%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.


### Routing check

```sh
python3 - <<'PY'
from minikube_py.proxy.routing import Routes
def snapshot(r,ports):
    r.update(ports)
    result = []
    for i in range(10000):
        p = r.choose({b"x-session":str(i).encode()})
        result.append(p)
        r.finish(p)
    assert not r.active
    return result
r = Routes("sticky")
a = snapshot(r,[8001,8002,8003])
b = snapshot(r,[8001,8003])
assert all(x==8002 or x==y for x,y in zip(a,b))
print(a.count(8002),"moved out of",len(a))
r=Routes("least")
r.update([1,2])
assert r.choose({})==1 and r.choose({})==2
r.finish(2)
assert r.choose({})==2
PY
```

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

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
  6   def digest(data):
      38 LOAD_CONST(digest)  40 MAKE_FUNCTION  42 STORE_NAME(digest)
 10   class Routes:
      44 LOAD_BUILD_CLASS  46 PUSH_NULL  48 LOAD_CONST(Routes)  50 MAKE_FUNCTION  52 LOAD_CONST('Routes')
      54 CALL(2)  62 STORE_NAME(Routes)  64 LOAD_CONST(None)  66 RETURN_VALUE
```

#### `digest`

```text
  6   def digest(data):
      0 RESUME(0)
  7   return blake2b(data, digest_size=8).digest()
      2 LOAD_GLOBAL(blake2b + NULL)  12 LOAD_FAST_BORROW(data)  14 LOAD_SMALL_INT(8)
      16 LOAD_CONST(('digest_size',))  18 CALL_KW(2)  26 LOAD_ATTR(digest + NULL|self)
      46 CALL(0)  54 RETURN_VALUE
```

#### `Routes`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 10   class Routes:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Routes')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(10)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 11   def __init__(self, policy="round"):
      20 LOAD_CONST(('round',))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION  26 SET_FUNCTION_ATTRIBUTE(defaults)
      28 STORE_NAME(__init__)
 17   def update(self, ports):
      30 LOAD_CONST(update)  32 MAKE_FUNCTION  34 STORE_NAME(update)
 25   def choose(self, headers):
      36 LOAD_CONST(choose)  38 MAKE_FUNCTION  40 STORE_NAME(choose)
 40   def finish(self, port):
      42 LOAD_CONST(finish)  44 MAKE_FUNCTION  46 STORE_NAME(finish)  48 LOAD_CONST(('active', 'policy', 'ports', 'ring', 'turn'))
      50 STORE_NAME(__static_attributes__)  52 LOAD_FAST_BORROW(__classdict__)  54 STORE_NAME(__classdictcell__)
      56 LOAD_CONST(None)  58 RETURN_VALUE
```

#### `Routes.__init__`

```text
 11   def __init__(self, policy="round"):
      0 RESUME(0)
 12   self.policy = policy
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(policy, self)  4 STORE_ATTR(policy)
 13   self.ports = []
      14 BUILD_LIST(0)  16 LOAD_FAST_BORROW(self)  18 STORE_ATTR(ports)
 14   self.active = Counter()
      28 LOAD_GLOBAL(Counter + NULL)  38 CALL(0)  46 LOAD_FAST_BORROW(self)  48 STORE_ATTR(active)
 15   self.turn = 0
      58 LOAD_SMALL_INT(0)  60 LOAD_FAST_BORROW(self)  62 STORE_ATTR(turn)  72 LOAD_CONST(None)
      74 RETURN_VALUE
```

#### `Routes.update`

```text
 17   def update(self, ports):
      0 RESUME(0)
 18   if self.ports == ports:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(ports)  24 LOAD_FAST_BORROW(ports)  26 COMPARE_OP(bool(==))
      30 POP_JUMP_IF_FALSE(to 40)  34 NOT_TAKEN
 19   return
      36 LOAD_CONST(None)  38 RETURN_VALUE
 20   self.ports = list(ports)
      40 LOAD_GLOBAL(list + NULL)  50 LOAD_FAST_BORROW(ports)  52 CALL(1)  60 LOAD_FAST_BORROW(self)
      62 STORE_ATTR(ports)
 21   if self.policy == "sticky":
      72 LOAD_FAST_BORROW(self)  74 LOAD_ATTR(policy)  94 LOAD_CONST('sticky')  96 COMPARE_OP(bool(==))
      100 POP_JUMP_IF_FALSE(to 156)  104 NOT_TAKEN
 22   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      106 LOAD_GLOBAL(sorted + NULL)  116 LOAD_CONST(<genexpr>)  118 MAKE_FUNCTION
 23   for port in ports for i in range(100))
      120 LOAD_FAST_BORROW(ports)  122 GET_ITER
 22   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      124 CALL(0)  132 CALL(1)  140 LOAD_FAST_BORROW(self)  142 STORE_ATTR(ring)  152 LOAD_CONST(None)
      154 RETURN_VALUE
 21   if self.policy == "sticky":
      156 LOAD_CONST(None)  158 RETURN_VALUE
```

#### `Routes.update.<locals>.<genexpr>`

```text
 22   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 23   for port in ports for i in range(100))
      8 FOR_ITER(to 122)  12 STORE_FAST(port)  14 LOAD_GLOBAL(range + NULL)  24 LOAD_SMALL_INT(100)
      26 CALL(1)  34 GET_ITER
 23   for port in ports for i in range(100))
      36 FOR_ITER(to 114)  40 STORE_FAST(i)
 22   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      42 LOAD_GLOBAL(digest + NULL)  52 LOAD_FAST_BORROW(port)  54 FORMAT_SIMPLE  56 LOAD_CONST('/')
      58 LOAD_FAST_BORROW(i)  60 FORMAT_SIMPLE  62 BUILD_STRING(3)  64 LOAD_ATTR(encode + NULL|self)
      84 CALL(0)  92 CALL(1)  100 LOAD_FAST_BORROW(port)  102 BUILD_TUPLE(2)  104 YIELD_VALUE(0)
      106 RESUME(5)  108 POP_TOP  110 JUMP_BACKWARD(to 36)
 23   for port in ports for i in range(100))
      114 END_FOR  116 POP_ITER
 22   self.ring = sorted((digest(f"{port}/{i}".encode()), port)
      118 JUMP_BACKWARD(to 8)
 23   for port in ports for i in range(100))
      122 END_FOR  124 POP_ITER  126 LOAD_CONST(None)  128 RETURN_VALUE
  -   (compiler-generated)
      130 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  132 RERAISE(1)
```

#### `Routes.choose`

```text
 25   def choose(self, headers):
      0 RESUME(0)
 26   if not self.ports:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(ports)  24 TO_BOOL  32 POP_JUMP_IF_TRUE(to 42)
      36 NOT_TAKEN
 27   return None
      38 LOAD_CONST(None)  40 RETURN_VALUE
 28   start = self.turn % len(self.ports)
      42 LOAD_FAST_BORROW(self)  44 LOAD_ATTR(turn)  64 LOAD_GLOBAL(len + NULL)  74 LOAD_FAST_BORROW(self)
      76 LOAD_ATTR(ports)  96 CALL(1)  104 BINARY_OP(%)  116 STORE_FAST(start)
 29   self.turn += 1
      118 LOAD_FAST_BORROW(self)  120 COPY(1)  122 LOAD_ATTR(turn)  142 LOAD_SMALL_INT(1)
      144 BINARY_OP(+=)  156 SWAP(2)  158 STORE_ATTR(turn)
 30   port = self.ports[start]
      168 LOAD_FAST_BORROW(self)  170 LOAD_ATTR(ports)  190 LOAD_FAST_BORROW(start)
      192 BINARY_OP([])  204 STORE_FAST(port)
 31   if self.policy == "least":
      206 LOAD_FAST_BORROW(self)  208 LOAD_ATTR(policy)  228 LOAD_CONST('least')  230 COMPARE_OP(bool(==))
      234 POP_JUMP_IF_FALSE(to 374)  238 NOT_TAKEN
 32   order = self.ports[start:] + self.ports[:start]
      240 LOAD_FAST_BORROW(self)  242 LOAD_ATTR(ports)  262 LOAD_FAST_BORROW(start)
      264 LOAD_CONST(None)  266 BINARY_SLICE  268 LOAD_FAST_BORROW(self)  270 LOAD_ATTR(ports)
      290 LOAD_CONST(None)  292 LOAD_FAST_BORROW(start)  294 BINARY_SLICE  296 BINARY_OP(+)
      308 STORE_FAST(order)
 33   port = min(order, key=self.active.__getitem__)
      310 LOAD_GLOBAL(min + NULL)  320 LOAD_FAST_BORROW_LOAD_FAST_BORROW(order, self)
      322 LOAD_ATTR(active)  342 LOAD_ATTR(__getitem__)  362 LOAD_CONST(('key',))
      364 CALL_KW(2)  372 STORE_FAST(port)
 34   if self.policy == "sticky" and b"x-session" in headers:
      374 LOAD_FAST_BORROW(self)  376 LOAD_ATTR(policy)  396 LOAD_CONST('sticky')
      398 COMPARE_OP(bool(==))  402 POP_JUMP_IF_FALSE(to 604)  406 NOT_TAKEN  408 LOAD_CONST(b'x-session')
      410 LOAD_FAST_BORROW(headers)  412 CONTAINS_OP(in)  416 POP_JUMP_IF_FALSE(to 604)
      420 NOT_TAKEN
 35   index = bisect_left(self.ring, (digest(headers[b"x-session"]),))
      422 LOAD_GLOBAL(bisect_left + NULL)  432 LOAD_FAST_BORROW(self)  434 LOAD_ATTR(ring)
      454 LOAD_GLOBAL(digest + NULL)  464 LOAD_FAST_BORROW(headers)  466 LOAD_CONST(b'x-session')
      468 BINARY_OP([])  480 CALL(1)  488 BUILD_TUPLE(1)  490 CALL(2)  498 STORE_FAST(index)
 36   port = self.ring[index % len(self.ring)][1]
      500 LOAD_FAST_BORROW(self)  502 LOAD_ATTR(ring)  522 LOAD_FAST_BORROW(index)
      524 LOAD_GLOBAL(len + NULL)  534 LOAD_FAST_BORROW(self)  536 LOAD_ATTR(ring)
      556 CALL(1)  564 BINARY_OP(%)  576 BINARY_OP([])  588 LOAD_SMALL_INT(1)  590 BINARY_OP([])
      602 STORE_FAST(port)
 37   self.active[port] += 1
      604 LOAD_FAST_BORROW(self)  606 LOAD_ATTR(active)  626 LOAD_FAST_BORROW(port)
      628 COPY(2)  630 COPY(2)  632 BINARY_OP([])  644 LOAD_SMALL_INT(1)  646 BINARY_OP(+=)
      658 SWAP(3)  660 SWAP(2)  662 STORE_SUBSCR
 38   return port
      666 LOAD_FAST_BORROW(port)  668 RETURN_VALUE
```

#### `Routes.finish`

```text
 40   def finish(self, port):
      0 RESUME(0)
 41   self.active[port] -= 1
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(active)  24 LOAD_FAST_BORROW(port)  26 COPY(2)
      28 COPY(2)  30 BINARY_OP([])  42 LOAD_SMALL_INT(1)  44 BINARY_OP(-=)  56 SWAP(3)
      58 SWAP(2)  60 STORE_SUBSCR
 42   if not self.active[port]:
      64 LOAD_FAST_BORROW(self)  66 LOAD_ATTR(active)  86 LOAD_FAST_BORROW(port)  88 BINARY_OP([])
      100 TO_BOOL  108 POP_JUMP_IF_TRUE(to 144)  112 NOT_TAKEN
 43   del self.active[port]
      114 LOAD_FAST_BORROW(self)  116 LOAD_ATTR(active)  136 LOAD_FAST_BORROW(port)
      138 DELETE_SUBSCR  140 LOAD_CONST(None)  142 RETURN_VALUE
 42   if not self.active[port]:
      144 LOAD_CONST(None)  146 RETURN_VALUE
```
