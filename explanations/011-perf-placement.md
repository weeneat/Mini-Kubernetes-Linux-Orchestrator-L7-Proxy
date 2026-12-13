# 011 — Place replicas within CPU and memory budgets

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `d5cfb6c`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/011-perf-placement.md`.

- `minikube_py/controlplane/scheduler.py` at blob `f300d50e91a7317454ec5a163e1a5b1e61d5955a`
- `test_scheduler.py` at blob `34c5fd03c3e8fb4c6d22d6eac905e4cd82db26f0`

`python3 -m unittest -v test_scheduler` passed two tests. Planning four replicas across two buckets averaged 5.40 µs. One API replica remained pending due to anti-affinity.

Every call sorts S services and scans B buckets for each of R replicas.
With ordinary hash lookups this costs O(S log S + RB) CPU work. Each
replica holds at most B choices, and occupied sets plus the result take
O(B + R) space beyond sorted names. No I/O is expected during placement.
This small in-memory example cannot predict rollout or startup times.

[Step-by-step explanation](011-explain-placement.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 10,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 10000 -s 'from minikube_py.controlplane.scheduler import place; specs={"api":dict(replicas=3,cpu_pct=25,mem_mb=64),"db":dict(replicas=1,cpu_pct=75,mem_mb=128)}; capacity=[(100,256),(100,192)]' 'place(specs,capacity)'
```

Batch times in ns were 50034141, 50189105, 50865706, 50103700, 50107979, 49932043, 50196314, 58728820, 75925504.

- Mean = 486,083,312 / 90,000 = **5,400.93 ns/op**.
- Idealized local target = fastest batch / 10,000 = **4,993.20 ns/op**.
  Gap = 407.72 ns/op or 8.17%.
- Practical target = third fastest batch / 10,000 = **5,010.37 ns/op**.
  Gap = 390.56 ns/op or 7.79%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/controlplane/scheduler.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   def place(services, capacities):
      2 LOAD_CONST(place)  4 MAKE_FUNCTION  6 STORE_NAME(place)  8 LOAD_CONST(None)
      10 RETURN_VALUE
```

#### `place`

```text
  -   (compiler-generated)
      0 MAKE_CELL(services)
  1   def place(services, capacities):
      2 RESUME(0)
  3   remaining = list(capacities)
      4 LOAD_GLOBAL(list + NULL)  14 LOAD_FAST_BORROW(capacities)  16 CALL(1)  24 STORE_FAST(remaining)
  4   occupied = [set() for _ in remaining]
      26 LOAD_FAST_BORROW(remaining)  28 GET_ITER  30 LOAD_FAST_AND_CLEAR(_)  32 SWAP(2)
      34 BUILD_LIST(0)  36 SWAP(2)
  4   occupied = [set() for _ in remaining]
      38 FOR_ITER(to 68)  42 STORE_FAST(_)  44 LOAD_GLOBAL(set + NULL)  54 CALL(0)  62 LIST_APPEND(2)
      64 JUMP_BACKWARD(to 38)
  4   occupied = [set() for _ in remaining]
      68 END_FOR  70 POP_ITER  72 STORE_FAST(occupied)  74 STORE_FAST(_)
  5   plan = {}
      76 BUILD_MAP(0)  78 STORE_FAST(plan)
  7   def size(name):
      80 LOAD_FAST_BORROW(services)  82 BUILD_TUPLE(1)  84 LOAD_CONST(size)  86 MAKE_FUNCTION
      88 SET_FUNCTION_ATTRIBUTE(closure)  90 STORE_FAST(size)
 11   for name in sorted(services, key=size):
      92 LOAD_GLOBAL(sorted + NULL)  102 LOAD_DEREF(services)  104 LOAD_FAST_BORROW(size)
      106 LOAD_CONST(('key',))  108 CALL_KW(2)  116 GET_ITER
 11   for name in sorted(services, key=size):
      118 FOR_ITER(to 538)  122 STORE_FAST(name)
 12   spec = services[name]
      124 LOAD_DEREF(services)  126 LOAD_FAST_BORROW(name)  128 BINARY_OP([])  140 STORE_FAST(spec)
 13   for replica in range(spec["replicas"]):
      142 LOAD_GLOBAL(range + NULL)  152 LOAD_FAST_BORROW(spec)  154 LOAD_CONST('replicas')
      156 BINARY_OP([])  168 CALL(1)  176 GET_ITER
 13   for replica in range(spec["replicas"]):
      178 FOR_ITER(to 530)  182 STORE_FAST(replica)
 14   choices = []
      184 BUILD_LIST(0)  186 STORE_FAST(choices)
 15   for index, (cpu, memory) in enumerate(remaining):
      188 LOAD_GLOBAL(enumerate + NULL)  198 LOAD_FAST_BORROW(remaining)  200 CALL(1)
      208 GET_ITER
 15   for index, (cpu, memory) in enumerate(remaining):
      210 FOR_ITER(to 394)  214 UNPACK_SEQUENCE(2)  218 STORE_FAST(index)  220 UNPACK_SEQUENCE(2)
      224 STORE_FAST_STORE_FAST(cpu, memory)
 16   spare = memory - spec["mem_mb"]
      226 LOAD_FAST_BORROW_LOAD_FAST_BORROW(memory, spec)  228 LOAD_CONST('mem_mb')
      230 BINARY_OP([])  242 BINARY_OP(-)  254 STORE_FAST(spare)
 17   idle = cpu - spec["cpu_pct"]
      256 LOAD_FAST_BORROW_LOAD_FAST_BORROW(cpu, spec)  258 LOAD_CONST('cpu_pct')
      260 BINARY_OP([])  272 BINARY_OP(-)  284 STORE_FAST(idle)
 18   if min(spare, idle) >= 0 and name not in occupied[index]:
      286 LOAD_GLOBAL(min + NULL)  296 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spare, idle)
      298 CALL(2)  306 LOAD_SMALL_INT(0)  308 COMPARE_OP(bool(>=))  312 POP_JUMP_IF_TRUE(to 322)
      316 NOT_TAKEN  318 JUMP_BACKWARD(to 210)
 18   if min(spare, idle) >= 0 and name not in occupied[index]:
      322 LOAD_FAST_BORROW_LOAD_FAST_BORROW(name, occupied)  324 LOAD_FAST_BORROW(index)
      326 BINARY_OP([])  338 CONTAINS_OP(not in)  342 POP_JUMP_IF_TRUE(to 352)  346 NOT_TAKEN
      348 JUMP_BACKWARD(to 210)
 19   choices.append((spare, idle, index))
      352 LOAD_FAST_BORROW(choices)  354 LOAD_ATTR(append + NULL|self)  374 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spare, idle)
      376 LOAD_FAST_BORROW(index)  378 BUILD_TUPLE(3)  380 CALL(1)  388 POP_TOP  390 JUMP_BACKWARD(to 210)
 15   for index, (cpu, memory) in enumerate(remaining):
      394 END_FOR  396 POP_ITER
 20   key = name, replica
      398 LOAD_FAST_BORROW_LOAD_FAST_BORROW(name, replica)  400 BUILD_TUPLE(2)  402 STORE_FAST(key)
 21   if not choices:
      404 LOAD_FAST_BORROW(choices)  406 TO_BOOL  414 POP_JUMP_IF_TRUE(to 434)  418 NOT_TAKEN
 22   plan[key] = None
      420 LOAD_CONST(None)  422 LOAD_FAST_BORROW(plan)  424 LOAD_FAST_BORROW(key)
      426 STORE_SUBSCR
 23   continue
      430 JUMP_BACKWARD(to 178)
 24   spare, idle, index = min(choices)
      434 LOAD_GLOBAL(min + NULL)  444 LOAD_FAST_BORROW(choices)  446 CALL(1)  454 UNPACK_SEQUENCE(3)
      458 STORE_FAST_STORE_FAST(spare, idle)  460 STORE_FAST(index)
 25   plan[key] = index
      462 LOAD_FAST_BORROW_LOAD_FAST_BORROW(index, plan)  464 LOAD_FAST_BORROW(key)
      466 STORE_SUBSCR
 26   remaining[index] = idle, spare
      470 LOAD_FAST_BORROW_LOAD_FAST_BORROW(idle, spare)  472 BUILD_TUPLE(2)  474 LOAD_FAST_BORROW_LOAD_FAST_BORROW(remaining, index)
      476 STORE_SUBSCR
 27   occupied[index].add(name)
      480 LOAD_FAST_BORROW_LOAD_FAST_BORROW(occupied, index)  482 BINARY_OP([])
      494 LOAD_ATTR(add + NULL|self)  514 LOAD_FAST_BORROW(name)  516 CALL(1)  524 POP_TOP
      526 JUMP_BACKWARD(to 178)
 13   for replica in range(spec["replicas"]):
      530 END_FOR  532 POP_ITER  534 JUMP_BACKWARD(to 118)
 11   for name in sorted(services, key=size):
      538 END_FOR  540 POP_ITER
 28   return plan
      542 LOAD_FAST_BORROW(plan)  544 RETURN_VALUE
  -   (compiler-generated)
      546 SWAP(2)  548 POP_TOP
  4   occupied = [set() for _ in remaining]
      550 SWAP(2)  552 STORE_FAST(_)  554 RERAISE(0)
```

#### `place.<locals>.size`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
  7   def size(name):
      2 RESUME(0)
  8   service = services[name]
      4 LOAD_DEREF(services)  6 LOAD_FAST_BORROW(name)  8 BINARY_OP([])  20 STORE_FAST(service)
  9   return -service["mem_mb"], -service["cpu_pct"], name
      22 LOAD_FAST_BORROW(service)  24 LOAD_CONST('mem_mb')  26 BINARY_OP([])  38 UNARY_NEGATIVE
      40 LOAD_FAST_BORROW(service)  42 LOAD_CONST('cpu_pct')  44 BINARY_OP([])  56 UNARY_NEGATIVE
      58 LOAD_FAST_BORROW(name)  60 BUILD_TUPLE(3)  62 RETURN_VALUE
```

### `test_scheduler.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import unittest
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(unittest)  8 STORE_NAME(unittest)
  2   from minikube_py.controlplane.scheduler import place
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(('place',))  14 IMPORT_NAME(minikube_py.controlplane.scheduler)
      16 IMPORT_FROM(place)  18 STORE_NAME(place)  20 POP_TOP
  5   class PlacementTest(unittest.TestCase):
      22 LOAD_BUILD_CLASS  24 PUSH_NULL  26 LOAD_CONST(PlacementTest)  28 MAKE_FUNCTION
      30 LOAD_CONST('PlacementTest')  32 LOAD_NAME(unittest)  34 LOAD_ATTR(TestCase)
      54 CALL(3)  62 STORE_NAME(PlacementTest)  64 LOAD_CONST(None)  66 RETURN_VALUE
```

#### `PlacementTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  5   class PlacementTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('PlacementTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(5)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  6   def test_best_fit_and_spread(self):
      20 LOAD_CONST(test_best_fit_and_spread)  22 MAKE_FUNCTION  24 STORE_NAME(test_best_fit_and_spread)
 17   def test_cpu_exhaustion(self):
      26 LOAD_CONST(test_cpu_exhaustion)  28 MAKE_FUNCTION  30 STORE_NAME(test_cpu_exhaustion)
      32 LOAD_CONST(())  34 STORE_NAME(__static_attributes__)  36 LOAD_FAST_BORROW(__classdict__)
      38 STORE_NAME(__classdictcell__)  40 LOAD_CONST(None)  42 RETURN_VALUE
```

#### `PlacementTest.test_best_fit_and_spread`

```text
  6   def test_best_fit_and_spread(self):
      0 RESUME(0)
  8   "api": dict(replicas=3, cpu_pct=25, mem_mb=64),
      2 LOAD_CONST('api')  4 LOAD_GLOBAL(dict + NULL)  14 LOAD_SMALL_INT(3)  16 LOAD_SMALL_INT(25)
      18 LOAD_SMALL_INT(64)  20 LOAD_CONST(('replicas', 'cpu_pct', 'mem_mb'))  22 CALL_KW(3)
  9   "db": dict(replicas=1, cpu_pct=75, mem_mb=128),
      30 LOAD_CONST('db')  32 LOAD_GLOBAL(dict + NULL)  42 LOAD_SMALL_INT(1)  44 LOAD_SMALL_INT(75)
      46 LOAD_SMALL_INT(128)  48 LOAD_CONST(('replicas', 'cpu_pct', 'mem_mb'))  50 CALL_KW(3)
  7   specs = {
      58 BUILD_MAP(2)  60 STORE_FAST(specs)
 11   capacity = [(100, 256), (100, 192)]
      62 LOAD_CONST((100, 256))  64 LOAD_CONST((100, 192))  66 BUILD_LIST(2)  68 STORE_FAST(capacity)
 12   self.assertEqual(place(specs, capacity), {
      70 LOAD_FAST_BORROW(self)  72 LOAD_ATTR(assertEqual + NULL|self)  92 LOAD_GLOBAL(place + NULL)
      102 LOAD_FAST_BORROW_LOAD_FAST_BORROW(specs, capacity)  104 CALL(2)
 13   ("db", 0): 1, ("api", 0): 1, ("api", 1): 0, ("api", 2): None,
      112 LOAD_CONST(('db', 0))  114 LOAD_SMALL_INT(1)  116 LOAD_CONST(('api', 0))
      118 LOAD_SMALL_INT(1)  120 LOAD_CONST(('api', 1))  122 LOAD_SMALL_INT(0)  124 LOAD_CONST(('api', 2))
      126 LOAD_CONST(None)
 12   self.assertEqual(place(specs, capacity), {
      128 BUILD_MAP(4)  130 CALL(2)  138 POP_TOP
 15   self.assertEqual(capacity, [(100, 256), (100, 192)])
      140 LOAD_FAST_BORROW(self)  142 LOAD_ATTR(assertEqual + NULL|self)  162 LOAD_FAST_BORROW(capacity)
      164 LOAD_CONST((100, 256))  166 LOAD_CONST((100, 192))  168 BUILD_LIST(2)  170 CALL(2)
      178 POP_TOP  180 LOAD_CONST(None)  182 RETURN_VALUE
```

#### `PlacementTest.test_cpu_exhaustion`

```text
 17   def test_cpu_exhaustion(self):
      0 RESUME(0)
 18   services = {"a": dict(replicas=1, cpu_pct=51, mem_mb=1)}
      2 LOAD_CONST('a')  4 LOAD_GLOBAL(dict + NULL)  14 LOAD_SMALL_INT(1)  16 LOAD_SMALL_INT(51)
      18 LOAD_SMALL_INT(1)  20 LOAD_CONST(('replicas', 'cpu_pct', 'mem_mb'))  22 CALL_KW(3)
      30 BUILD_MAP(1)  32 STORE_FAST(services)
 19   self.assertIsNone(place(services, [(50, 100)])[("a", 0)])
      34 LOAD_FAST_BORROW(self)  36 LOAD_ATTR(assertIsNone + NULL|self)  56 LOAD_GLOBAL(place + NULL)
      66 LOAD_FAST_BORROW(services)  68 LOAD_CONST((50, 100))  70 BUILD_LIST(1)  72 CALL(2)
      80 LOAD_CONST(('a', 0))  82 BINARY_OP([])  94 CALL(1)  102 POP_TOP  104 LOAD_CONST(None)
      106 RETURN_VALUE
```
