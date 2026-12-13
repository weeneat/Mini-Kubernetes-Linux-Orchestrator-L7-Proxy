# 029 — Promote a single ready replacement before draining the old worker

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `3d4b38c`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/029-perf-surge.md`.

- `minikube_py/agent/node.py` at blob `bf562c88ac7798ddb675bddbf4bce86514b0b190`
- `test_drain.py` at blob `591929d774645354b33859f1a13fb0be311d60e2`

`python3 -m unittest -v test_cluster test_drain` passed three tests. A count change preserved the worker and a version change created one candidate. Checking three existing slots averaged 2.02 µs.

The synthetic plan compares three worker specs with a count-only change.
Each scan copies one small dictionary per slot and is linear in workers
times fields. Peak temporary storage scales with one spec. There is no
process startup, readiness wait or HTTP traffic in this measurement.

[Step-by-step explanation](029-explain-surge.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 30,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 30000 -s 'from minikube_py.agent.node import Agent; from types import SimpleNamespace; from test_spec import DEMO; a=Agent(); plan={("demo",i):i for i in range(3)}; a.workers={k:SimpleNamespace(spec=DEMO) for k in plan}; services={"demo":dict(DEMO,replicas=4)}' 'a.roll(services,plan)'
```

Batch times in ns were 67873057, 59681460, 57932534, 60930480, 59295643, 58469936, 57536122, 60161812, 62799499.

- Mean = 544,680,543 / 270,000 = **2,017.34 ns/op**.
- Idealized local target = fastest batch / 30,000 = **1,917.87 ns/op**.
  Gap = 99.46 ns/op or 5.19%.
- Practical target = third fastest batch / 30,000 = **1,949.00 ns/op**.
  Gap = 68.34 ns/op or 3.51%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/agent/node.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import time
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(time)  8 STORE_NAME(time)
  3   from minikube_py.agent.health import Health
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(('Health',))  14 IMPORT_NAME(minikube_py.agent.health)
      16 IMPORT_FROM(Health)  18 STORE_NAME(Health)  20 POP_TOP
  4   from minikube_py.agent.replica import Replica
      22 LOAD_SMALL_INT(0)  24 LOAD_CONST(('Replica',))  26 IMPORT_NAME(minikube_py.agent.replica)
      28 IMPORT_FROM(Replica)  30 STORE_NAME(Replica)  32 POP_TOP
  5   from minikube_py.isolation.cgroup import create
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(('create',))  38 IMPORT_NAME(minikube_py.isolation.cgroup)
      40 IMPORT_FROM(create)  42 STORE_NAME(create)  44 POP_TOP
  8   class Agent:
      46 LOAD_BUILD_CLASS  48 PUSH_NULL  50 LOAD_CONST(Agent)  52 MAKE_FUNCTION  54 LOAD_CONST('Agent')
      56 CALL(2)  64 STORE_NAME(Agent)  66 LOAD_CONST(None)  68 RETURN_VALUE
```

#### `Agent`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  8   class Agent:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Agent')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(8)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  9   def __init__(self, root=None):
      20 LOAD_CONST((None,))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION  26 SET_FUNCTION_ATTRIBUTE(defaults)
      28 STORE_NAME(__init__)
 17   def launch(self, spec, bucket):
      30 LOAD_CONST(launch)  32 MAKE_FUNCTION  34 STORE_NAME(launch)
 28   def reconcile(self, services, plan):
      36 LOAD_CONST(reconcile)  38 MAKE_FUNCTION  40 STORE_NAME(reconcile)
 51   def roll(self, services, plan):
      42 LOAD_CONST(roll)  44 MAKE_FUNCTION  46 STORE_NAME(roll)
 78   def retire(self, name, worker):
      48 LOAD_CONST(retire)  50 MAKE_FUNCTION  52 STORE_NAME(retire)
 81   def drain(self, traffic):
      54 LOAD_CONST(drain)  56 MAKE_FUNCTION  58 STORE_NAME(drain)
 91   def close(self):
      60 LOAD_CONST(close)  62 MAKE_FUNCTION  64 STORE_NAME(close)  66 LOAD_CONST(('candidate', 'health', 'retiring', 'roll_health', 'root', 'workers'))
      68 STORE_NAME(__static_attributes__)  70 LOAD_FAST_BORROW(__classdict__)  72 STORE_NAME(__classdictcell__)
      74 LOAD_CONST(None)  76 RETURN_VALUE
```

#### `Agent.__init__`

```text
  9   def __init__(self, root=None):
      0 RESUME(0)
 10   self.root = root
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(root, self)  4 STORE_ATTR(root)
 11   self.workers = {}
      14 BUILD_MAP(0)  16 LOAD_FAST_BORROW(self)  18 STORE_ATTR(workers)
 12   self.health = {}
      28 BUILD_MAP(0)  30 LOAD_FAST_BORROW(self)  32 STORE_ATTR(health)
 13   self.retiring = {}
      42 BUILD_MAP(0)  44 LOAD_FAST_BORROW(self)  46 STORE_ATTR(retiring)
 14   self.candidate = None
      56 LOAD_CONST(None)  58 LOAD_FAST_BORROW(self)  60 STORE_ATTR(candidate)
 15   self.roll_health = Health()
      70 LOAD_GLOBAL(Health + NULL)  80 CALL(0)  88 LOAD_FAST_BORROW(self)  90 STORE_ATTR(roll_health)
      100 LOAD_CONST(None)  102 RETURN_VALUE
```

#### `Agent.launch`

```text
 17   def launch(self, spec, bucket):
      0 RESUME(0)
 18   group = None
      2 LOAD_CONST(None)  4 STORE_FAST(group)
 19   if self.root:
      6 LOAD_FAST_BORROW(self)  8 LOAD_ATTR(root)  28 TO_BOOL  36 POP_JUMP_IF_FALSE(to 118)
      40 NOT_TAKEN
 20   group = create(self.root, spec["cpu_pct"], spec["mem_mb"], 32)
      42 LOAD_GLOBAL(create + NULL)  52 LOAD_FAST_BORROW(self)  54 LOAD_ATTR(root)
      74 LOAD_FAST_BORROW(spec)  76 LOAD_CONST('cpu_pct')  78 BINARY_OP([])  90 LOAD_FAST_BORROW(spec)
      92 LOAD_CONST('mem_mb')  94 BINARY_OP([])  106 LOAD_SMALL_INT(32)  108 CALL(4)
      116 STORE_FAST(group)
 21   try:
      118 NOP
 22   return Replica(spec, bucket, group)
      120 LOAD_GLOBAL(Replica + NULL)  130 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, bucket)
      132 LOAD_FAST_BORROW(group)  134 CALL(3)  142 RETURN_VALUE
  -   (compiler-generated)
      144 PUSH_EXC_INFO
 23   except OSError:
      146 LOAD_GLOBAL(OSError)  156 CHECK_EXC_MATCH  158 POP_JUMP_IF_FALSE(to 216)
      162 NOT_TAKEN  164 POP_TOP
 24   if group:
      166 LOAD_FAST(group)  168 TO_BOOL  176 POP_JUMP_IF_FALSE(to 214)  180 NOT_TAKEN
 25   group.rmdir()
      182 LOAD_FAST(group)  184 LOAD_ATTR(rmdir + NULL|self)  204 CALL(0)  212 POP_TOP
 26   raise
      214 RAISE_VARARGS(0)
 23   except OSError:
      216 RERAISE(0)
  -   (compiler-generated)
      218 COPY(3)  220 POP_EXCEPT  222 RERAISE(1)
```

#### `Agent.reconcile`

```text
 28   def reconcile(self, services, plan):
      0 RESUME(0)
 29   desired = {key for key, bucket in plan.items() if bucket is not None}
      2 LOAD_FAST_BORROW(plan)  4 LOAD_ATTR(items + NULL|self)  24 CALL(0)  32 GET_ITER
      34 LOAD_FAST_AND_CLEAR(key)  36 LOAD_FAST_AND_CLEAR(bucket)  38 SWAP(3)  40 BUILD_SET(0)
      42 SWAP(2)
 29   desired = {key for key, bucket in plan.items() if bucket is not None}
      44 FOR_ITER(to 74)  48 UNPACK_SEQUENCE(2)  52 STORE_FAST_STORE_FAST(key, bucket)
      54 LOAD_FAST_BORROW(bucket)  56 POP_JUMP_IF_NOT_NONE(to 66)  60 NOT_TAKEN  62 JUMP_BACKWARD(to 44)
 29   desired = {key for key, bucket in plan.items() if bucket is not None}
      66 LOAD_FAST_BORROW(key)  68 SET_ADD(2)  70 JUMP_BACKWARD(to 44)
 29   desired = {key for key, bucket in plan.items() if bucket is not None}
      74 END_FOR  76 POP_ITER  78 STORE_FAST(desired)  80 STORE_FAST(key)  82 STORE_FAST(bucket)
 30   for key, worker in list(self.workers.items()):
      84 LOAD_GLOBAL(list + NULL)  94 LOAD_FAST_BORROW(self)  96 LOAD_ATTR(workers)
      116 LOAD_ATTR(items + NULL|self)  136 CALL(0)  144 CALL(1)  152 GET_ITER
 30   for key, worker in list(self.workers.items()):
      154 FOR_ITER(to 482)  158 UNPACK_SEQUENCE(2)  162 STORE_FAST_STORE_FAST(key, worker)
 31   record = self.health[key]
      164 LOAD_FAST_BORROW(self)  166 LOAD_ATTR(health)  186 LOAD_FAST_BORROW(key)
      188 BINARY_OP([])  200 STORE_FAST(record)
 32   if worker.poll() is not None:
      202 LOAD_FAST_BORROW(worker)  204 LOAD_ATTR(poll + NULL|self)  224 CALL(0)  232 POP_JUMP_IF_NONE(to 272)
      236 NOT_TAKEN
 33   record.crashed()
      238 LOAD_FAST_BORROW(record)  240 LOAD_ATTR(crashed + NULL|self)  260 CALL(0)
      268 POP_TOP  270 JUMP_FORWARD(to 452)
 34   elif key not in desired:
      272 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, desired)  274 CONTAINS_OP(not in)
      278 POP_JUMP_IF_FALSE(to 336)  282 NOT_TAKEN
 35   self.retire(key[0], worker)
      284 LOAD_FAST_BORROW(self)  286 LOAD_ATTR(retire + NULL|self)  306 LOAD_FAST_BORROW(key)
      308 LOAD_SMALL_INT(0)  310 BINARY_OP([])  322 LOAD_FAST_BORROW(worker)  324 CALL(2)
      332 POP_TOP  334 JUMP_FORWARD(to 452)
 36   elif record.check(worker):
      336 LOAD_FAST_BORROW(record)  338 LOAD_ATTR(check + NULL|self)  358 LOAD_FAST_BORROW(worker)
      360 CALL(1)  368 TO_BOOL  376 POP_JUMP_IF_FALSE(to 448)  380 NOT_TAKEN
 37   worker.terminate()
      382 LOAD_FAST_BORROW(worker)  384 LOAD_ATTR(terminate + NULL|self)  404 CALL(0)
      412 POP_TOP
 38   record.crashed()
      414 LOAD_FAST_BORROW(record)  416 LOAD_ATTR(crashed + NULL|self)  436 CALL(0)
      444 POP_TOP  446 JUMP_FORWARD(to 452)
 40   continue
      448 JUMP_BACKWARD(to 154)
 41   del self.workers[key]
      452 LOAD_FAST_BORROW(self)  454 LOAD_ATTR(workers)  474 LOAD_FAST_BORROW(key)
      476 DELETE_SUBSCR  478 JUMP_BACKWARD(to 154)
 30   for key, worker in list(self.workers.items()):
      482 END_FOR  484 POP_ITER
 42   for key in self.health.keys() - desired:
      486 LOAD_FAST_BORROW(self)  488 LOAD_ATTR(health)  508 LOAD_ATTR(keys + NULL|self)
      528 CALL(0)  536 LOAD_FAST_BORROW(desired)  538 BINARY_OP(-)  550 GET_ITER
 42   for key in self.health.keys() - desired:
      552 FOR_ITER(to 588)  556 STORE_FAST(key)
 43   del self.health[key]
      558 LOAD_FAST_BORROW(self)  560 LOAD_ATTR(health)  580 LOAD_FAST_BORROW(key)
      582 DELETE_SUBSCR  584 JUMP_BACKWARD(to 552)
 42   for key in self.health.keys() - desired:
      588 END_FOR  590 POP_ITER
 44   for key in sorted(desired - self.workers.keys()):
      592 LOAD_GLOBAL(sorted + NULL)  602 LOAD_FAST_BORROW_LOAD_FAST_BORROW(desired, self)
      604 LOAD_ATTR(workers)  624 LOAD_ATTR(keys + NULL|self)  644 CALL(0)  652 BINARY_OP(-)
      664 CALL(1)  672 GET_ITER
 44   for key in sorted(desired - self.workers.keys()):
      674 FOR_ITER(to 932)  678 STORE_FAST(key)
 45   record = self.health.setdefault(key, Health())
      680 LOAD_FAST_BORROW(self)  682 LOAD_ATTR(health)  702 LOAD_ATTR(setdefault + NULL|self)
      722 LOAD_FAST_BORROW(key)  724 LOAD_GLOBAL(Health + NULL)  734 CALL(0)  742 CALL(2)
      750 STORE_FAST(record)
 46   if time.monotonic() >= record.retry_at:
      752 LOAD_GLOBAL(time)  762 LOAD_ATTR(monotonic)  782 PUSH_NULL  784 CALL(0)  792 LOAD_FAST_BORROW(record)
      794 LOAD_ATTR(retry_at)  814 COMPARE_OP(bool(>=))  818 POP_JUMP_IF_TRUE(to 828)
      822 NOT_TAKEN  824 JUMP_BACKWARD(to 674)
 47   self.workers[key] = self.launch(services[key[0]], plan[key])
      828 LOAD_FAST_BORROW(self)  830 LOAD_ATTR(launch + NULL|self)  850 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)
      852 LOAD_SMALL_INT(0)  854 BINARY_OP([])  866 BINARY_OP([])  878 LOAD_FAST_BORROW_LOAD_FAST_BORROW(plan, key)
      880 BINARY_OP([])  892 CALL(2)  900 LOAD_FAST_BORROW(self)  902 LOAD_ATTR(workers)
      922 LOAD_FAST_BORROW(key)  924 STORE_SUBSCR  928 JUMP_BACKWARD(to 674)
 44   for key in sorted(desired - self.workers.keys()):
      932 END_FOR  934 POP_ITER
 49   self.roll(services, plan)
      936 LOAD_FAST_BORROW(self)  938 LOAD_ATTR(roll + NULL|self)  958 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      960 CALL(2)  968 POP_TOP  970 LOAD_CONST(None)  972 RETURN_VALUE
  -   (compiler-generated)
      974 SWAP(2)  976 POP_TOP
 29   desired = {key for key, bucket in plan.items() if bucket is not None}
      978 SWAP(3)  980 STORE_FAST(bucket)  982 STORE_FAST(key)  984 RERAISE(0)
```

#### `Agent.roll`

```text
 51   def roll(self, services, plan):
      0 RESUME(0)
 52   if self.candidate:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(candidate)  24 TO_BOOL  32 EXTENDED_ARG(1)
      34 POP_JUMP_IF_FALSE(to 768)  38 NOT_TAKEN
 53   key, new = self.candidate
      40 LOAD_FAST_BORROW(self)  42 LOAD_ATTR(candidate)  62 UNPACK_SEQUENCE(2)  66 STORE_FAST_STORE_FAST(key, new)
 54   if new.poll() is not None:
      68 LOAD_FAST_BORROW(new)  70 LOAD_ATTR(poll + NULL|self)  90 CALL(0)  98 POP_JUMP_IF_NONE(to 160)
      102 NOT_TAKEN
 55   self.roll_health.crashed()
      104 LOAD_FAST_BORROW(self)  106 LOAD_ATTR(roll_health)  126 LOAD_ATTR(crashed + NULL|self)
      146 CALL(0)  154 POP_TOP  156 EXTENDED_ARG(1)  158 JUMP_FORWARD(to 754)
 56   elif key not in self.workers or new.spec != services[key[0]]:
      160 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, self)  162 LOAD_ATTR(workers)  182 CONTAINS_OP(not in)
      186 POP_JUMP_IF_TRUE(to 252)  190 NOT_TAKEN  192 LOAD_FAST_BORROW(new)  194 LOAD_ATTR(spec)
      214 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)  216 LOAD_SMALL_INT(0)
      218 BINARY_OP([])  230 BINARY_OP([])  242 COMPARE_OP(bool(!=))  246 POP_JUMP_IF_FALSE(to 286)
      250 NOT_TAKEN
 57   new.terminate()
      252 LOAD_FAST_BORROW(new)  254 LOAD_ATTR(terminate + NULL|self)  274 CALL(0)
      282 POP_TOP  284 JUMP_FORWARD(to 754)
 58   elif self.roll_health.check(new) or time.monotonic() - new.started > 15:
      286 LOAD_FAST_BORROW(self)  288 LOAD_ATTR(roll_health)  308 LOAD_ATTR(check + NULL|self)
      328 LOAD_FAST_BORROW(new)  330 CALL(1)  338 TO_BOOL  346 POP_JUMP_IF_TRUE(to 438)
      350 NOT_TAKEN  352 LOAD_GLOBAL(time)  362 LOAD_ATTR(monotonic)  382 PUSH_NULL
      384 CALL(0)  392 LOAD_FAST_BORROW(new)  394 LOAD_ATTR(started)  414 BINARY_OP(-)
      426 LOAD_SMALL_INT(15)  428 COMPARE_OP(bool(>))  432 POP_JUMP_IF_FALSE(to 524)
      436 NOT_TAKEN
 59   new.terminate()
      438 LOAD_FAST_BORROW(new)  440 LOAD_ATTR(terminate + NULL|self)  460 CALL(0)
      468 POP_TOP
 60   self.roll_health.crashed()
      470 LOAD_FAST_BORROW(self)  472 LOAD_ATTR(roll_health)  492 LOAD_ATTR(crashed + NULL|self)
      512 CALL(0)  520 POP_TOP  522 JUMP_FORWARD(to 754)
 61   elif new.ready:
      524 LOAD_FAST_BORROW(new)  526 LOAD_ATTR(ready)  546 TO_BOOL  554 POP_JUMP_IF_FALSE(to 750)
      558 NOT_TAKEN
 62   self.retire(key[0], self.workers[key])
      560 LOAD_FAST_BORROW(self)  562 LOAD_ATTR(retire + NULL|self)  582 LOAD_FAST_BORROW(key)
      584 LOAD_SMALL_INT(0)  586 BINARY_OP([])  598 LOAD_FAST_BORROW(self)  600 LOAD_ATTR(workers)
      620 LOAD_FAST_BORROW(key)  622 BINARY_OP([])  634 CALL(2)  642 POP_TOP
 63   self.workers[key] = new
      644 LOAD_FAST_BORROW_LOAD_FAST_BORROW(new, self)  646 LOAD_ATTR(workers)  666 LOAD_FAST_BORROW(key)
      668 STORE_SUBSCR
 64   self.health[key] = Health()
      672 LOAD_GLOBAL(Health + NULL)  682 CALL(0)  690 LOAD_FAST_BORROW(self)  692 LOAD_ATTR(health)
      712 LOAD_FAST_BORROW(key)  714 STORE_SUBSCR
 65   self.roll_health = Health()
      718 LOAD_GLOBAL(Health + NULL)  728 CALL(0)  736 LOAD_FAST_BORROW(self)  738 STORE_ATTR(roll_health)
      748 JUMP_FORWARD(to 754)
 67   return
      750 LOAD_CONST(None)  752 RETURN_VALUE
 68   self.candidate = None
      754 LOAD_CONST(None)  756 LOAD_FAST_BORROW(self)  758 STORE_ATTR(candidate)
 69   if self.retiring or time.monotonic() < self.roll_health.retry_at:
      768 LOAD_FAST_BORROW(self)  770 LOAD_ATTR(retiring)  790 TO_BOOL  798 POP_JUMP_IF_TRUE(to 896)
      802 NOT_TAKEN  804 LOAD_GLOBAL(time)  814 LOAD_ATTR(monotonic)  834 PUSH_NULL
      836 CALL(0)  844 LOAD_FAST_BORROW(self)  846 LOAD_ATTR(roll_health)  866 LOAD_ATTR(retry_at)
      886 COMPARE_OP(bool(<))  890 POP_JUMP_IF_FALSE(to 900)  894 NOT_TAKEN
 70   return
      896 LOAD_CONST(None)  898 RETURN_VALUE
 71   for key, current in self.workers.items():
      900 LOAD_FAST_BORROW(self)  902 LOAD_ATTR(workers)  922 LOAD_ATTR(items + NULL|self)
      942 CALL(0)  950 GET_ITER
 71   for key, current in self.workers.items():
      952 FOR_ITER(to 1176)  956 UNPACK_SEQUENCE(2)  960 STORE_FAST_STORE_FAST(key, current)
 72   spec = services[key[0]]
      962 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)  964 LOAD_SMALL_INT(0)
      966 BINARY_OP([])  978 BINARY_OP([])  990 STORE_FAST(spec)
 73   current.bucket = plan[key]
      992 LOAD_FAST_BORROW_LOAD_FAST_BORROW(plan, key)  994 BINARY_OP([])  1006 LOAD_FAST_BORROW(current)
      1008 STORE_ATTR(bucket)
 74   if current.spec != dict(spec, replicas=current.spec["replicas"]):
      1018 LOAD_FAST_BORROW(current)  1020 LOAD_ATTR(spec)  1040 LOAD_GLOBAL(dict + NULL)
      1050 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, current)  1052 LOAD_ATTR(spec)
      1072 LOAD_CONST('replicas')  1074 BINARY_OP([])  1086 LOAD_CONST(('replicas',))
      1088 CALL_KW(2)  1096 COMPARE_OP(bool(!=))  1100 POP_JUMP_IF_TRUE(to 1110)  1104 NOT_TAKEN
      1106 JUMP_BACKWARD(to 952)
 75   self.candidate = key, self.launch(spec, plan[key])
      1110 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, self)  1112 LOAD_ATTR(launch + NULL|self)
      1132 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, plan)  1134 LOAD_FAST_BORROW(key)
      1136 BINARY_OP([])  1148 CALL(2)  1156 BUILD_TUPLE(2)  1158 LOAD_FAST_BORROW(self)
      1160 STORE_ATTR(candidate)
 76   return
      1170 POP_TOP  1172 LOAD_CONST(None)  1174 RETURN_VALUE
 71   for key, current in self.workers.items():
      1176 END_FOR  1178 POP_ITER  1180 LOAD_CONST(None)  1182 RETURN_VALUE
```

#### `Agent.retire`

```text
 78   def retire(self, name, worker):
      0 RESUME(0)
 79   self.retiring[worker.pid] = (name, worker, time.monotonic())
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(name, worker)  4 LOAD_GLOBAL(time)  14 LOAD_ATTR(monotonic)
      34 PUSH_NULL  36 CALL(0)  44 BUILD_TUPLE(3)  46 LOAD_FAST_BORROW(self)  48 LOAD_ATTR(retiring)
      68 LOAD_FAST_BORROW(worker)  70 LOAD_ATTR(pid)  90 STORE_SUBSCR  94 LOAD_CONST(None)
      96 RETURN_VALUE
```

#### `Agent.drain`

```text
 81   def drain(self, traffic):
      0 RESUME(0)
 82   for pid, (name, worker, since) in list(self.retiring.items()):
      2 LOAD_GLOBAL(list + NULL)  12 LOAD_FAST_BORROW(self)  14 LOAD_ATTR(retiring)
      34 LOAD_ATTR(items + NULL|self)  54 CALL(0)  62 CALL(1)  70 GET_ITER
 82   for pid, (name, worker, since) in list(self.retiring.items()):
      72 FOR_ITER(to 444)  76 UNPACK_SEQUENCE(2)  80 STORE_FAST(pid)  82 UNPACK_SEQUENCE(3)
      86 STORE_FAST_STORE_FAST(name, worker)  88 STORE_FAST(since)
 83   seen, held = traffic.get(name, (0, []))
      90 LOAD_FAST_BORROW(traffic)  92 LOAD_ATTR(get + NULL|self)  112 LOAD_FAST_BORROW(name)
      114 LOAD_SMALL_INT(0)  116 BUILD_LIST(0)  118 BUILD_TUPLE(2)  120 CALL(2)  128 UNPACK_SEQUENCE(2)
      132 STORE_FAST_STORE_FAST(seen, held)
 84   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      134 LOAD_FAST_LOAD_FAST(since, seen)  136 SWAP(2)  138 COPY(2)  140 COMPARE_OP(<=)
      144 COPY(1)  146 TO_BOOL  154 POP_JUMP_IF_FALSE(to 208)  158 NOT_TAKEN  160 POP_TOP
      162 LOAD_GLOBAL(time)  172 LOAD_ATTR(monotonic)  192 PUSH_NULL  194 CALL(0)  202 COMPARE_OP(<=)
      206 JUMP_FORWARD(to 212)
 84   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      208 SWAP(2)  210 POP_TOP
 84   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      212 COPY(1)  214 TO_BOOL  222 POP_JUMP_IF_FALSE(to 258)  226 NOT_TAKEN  228 POP_TOP
      230 LOAD_FAST_BORROW(worker)  232 LOAD_ATTR(port)  252 LOAD_FAST_BORROW(held)
      254 CONTAINS_OP(not in)
 84   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      258 STORE_FAST(acknowledged)
 85   if worker.poll() is None:
      260 LOAD_FAST_BORROW(worker)  262 LOAD_ATTR(poll + NULL|self)  282 CALL(0)  290 POP_JUMP_IF_NOT_NONE(to 414)
      294 NOT_TAKEN
 86   if not acknowledged and time.monotonic() - since < 9:
      296 LOAD_FAST_BORROW(acknowledged)  298 TO_BOOL  306 POP_JUMP_IF_TRUE(to 382)
      310 NOT_TAKEN  312 LOAD_GLOBAL(time)  322 LOAD_ATTR(monotonic)  342 PUSH_NULL
      344 CALL(0)  352 LOAD_FAST_BORROW(since)  354 BINARY_OP(-)  366 LOAD_SMALL_INT(9)
      368 COMPARE_OP(bool(<))  372 POP_JUMP_IF_FALSE(to 382)  376 NOT_TAKEN
 87   continue
      378 JUMP_BACKWARD(to 72)
 88   worker.terminate()
      382 LOAD_FAST_BORROW(worker)  384 LOAD_ATTR(terminate + NULL|self)  404 CALL(0)
      412 POP_TOP
 89   del self.retiring[pid]
      414 LOAD_FAST_BORROW(self)  416 LOAD_ATTR(retiring)  436 LOAD_FAST_BORROW(pid)
      438 DELETE_SUBSCR  440 JUMP_BACKWARD(to 72)
 82   for pid, (name, worker, since) in list(self.retiring.items()):
      444 END_FOR  446 POP_ITER  448 LOAD_CONST(None)  450 RETURN_VALUE
```

#### `Agent.close`

```text
 91   def close(self):
      0 RESUME(0)
 92   self.reconcile({}, {})
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(reconcile + NULL|self)  24 BUILD_MAP(0)
      26 BUILD_MAP(0)  28 CALL(2)  36 POP_TOP
 93   for _, worker, _ in self.retiring.values():
      38 LOAD_FAST_BORROW(self)  40 LOAD_ATTR(retiring)  60 LOAD_ATTR(values + NULL|self)
      80 CALL(0)  88 GET_ITER
 93   for _, worker, _ in self.retiring.values():
      90 FOR_ITER(to 138)  94 UNPACK_SEQUENCE(3)  98 STORE_FAST_STORE_FAST(_, worker)
      100 STORE_FAST(_)
 94   worker.terminate()
      102 LOAD_FAST_BORROW(worker)  104 LOAD_ATTR(terminate + NULL|self)  124 CALL(0)
      132 POP_TOP  134 JUMP_BACKWARD(to 90)
 93   for _, worker, _ in self.retiring.values():
      138 END_FOR  140 POP_ITER
 95   self.retiring.clear()
      142 LOAD_FAST_BORROW(self)  144 LOAD_ATTR(retiring)  164 LOAD_ATTR(clear + NULL|self)
      184 CALL(0)  192 POP_TOP  194 LOAD_CONST(None)  196 RETURN_VALUE
```

### `test_drain.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import unittest
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(unittest)  8 STORE_NAME(unittest)
  2   from unittest.mock import Mock
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(('Mock',))  14 IMPORT_NAME(unittest.mock)
      16 IMPORT_FROM(Mock)  18 STORE_NAME(Mock)  20 POP_TOP
  3   from minikube_py.agent.node import Agent
      22 LOAD_SMALL_INT(0)  24 LOAD_CONST(('Agent',))  26 IMPORT_NAME(minikube_py.agent.node)
      28 IMPORT_FROM(Agent)  30 STORE_NAME(Agent)  32 POP_TOP
  5   class DrainTest(unittest.TestCase):
      34 LOAD_BUILD_CLASS  36 PUSH_NULL  38 LOAD_CONST(DrainTest)  40 MAKE_FUNCTION
      42 LOAD_CONST('DrainTest')  44 LOAD_NAME(unittest)  46 LOAD_ATTR(TestCase)  66 CALL(3)
      74 STORE_NAME(DrainTest)  76 LOAD_CONST(None)  78 RETURN_VALUE
```

#### `DrainTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  5   class DrainTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('DrainTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(5)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  6   def test_active(self):
      20 LOAD_CONST(test_active)  22 MAKE_FUNCTION  24 STORE_NAME(test_active)
 18   def test_surge(self):
      26 LOAD_CONST(test_surge)  28 MAKE_FUNCTION  30 STORE_NAME(test_surge)  32 LOAD_CONST(())
      34 STORE_NAME(__static_attributes__)  36 LOAD_FAST_BORROW(__classdict__)  38 STORE_NAME(__classdictcell__)
      40 LOAD_CONST(None)  42 RETURN_VALUE
```

#### `DrainTest.test_active`

```text
  6   def test_active(self):
      0 RESUME(0)
  7   agent = Agent()
      2 LOAD_GLOBAL(Agent + NULL)  12 CALL(0)  20 STORE_FAST(agent)
  8   worker = Mock(pid=7, port=8081)
      22 LOAD_GLOBAL(Mock + NULL)  32 LOAD_SMALL_INT(7)  34 LOAD_CONST(8081)  36 LOAD_CONST(('pid', 'port'))
      38 CALL_KW(2)  46 STORE_FAST(worker)
  9   worker.poll.return_value = None
      48 LOAD_CONST(None)  50 LOAD_FAST_BORROW(worker)  52 LOAD_ATTR(poll)  72 STORE_ATTR(return_value)
 10   agent.retire("api", worker)
      82 LOAD_FAST_BORROW(agent)  84 LOAD_ATTR(retire + NULL|self)  104 LOAD_CONST('api')
      106 LOAD_FAST_BORROW(worker)  108 CALL(2)  116 POP_TOP
 11   seen = agent.retiring[7][2]
      118 LOAD_FAST_BORROW(agent)  120 LOAD_ATTR(retiring)  140 LOAD_SMALL_INT(7)
      142 BINARY_OP([])  154 LOAD_SMALL_INT(2)  156 BINARY_OP([])  168 STORE_FAST(seen)
 12   for stamp, ports in ((seen - 1, []), (seen, [8081])):
      170 LOAD_FAST_BORROW(seen)  172 LOAD_SMALL_INT(1)  174 BINARY_OP(-)  186 BUILD_LIST(0)
      188 BUILD_TUPLE(2)  190 LOAD_FAST_BORROW(seen)  192 LOAD_CONST(8081)  194 BUILD_LIST(1)
      196 BUILD_TUPLE(2)  198 BUILD_TUPLE(2)  200 GET_ITER
 12   for stamp, ports in ((seen - 1, []), (seen, [8081])):
      202 FOR_ITER(to 308)  206 UNPACK_SEQUENCE(2)  210 STORE_FAST_STORE_FAST(stamp, ports)
 13   agent.drain({"api": (stamp, ports)})
      212 LOAD_FAST_BORROW(agent)  214 LOAD_ATTR(drain + NULL|self)  234 LOAD_CONST('api')
      236 LOAD_FAST_BORROW_LOAD_FAST_BORROW(stamp, ports)  238 BUILD_TUPLE(2)  240 BUILD_MAP(1)
      242 CALL(1)  250 POP_TOP
 14   worker.terminate.assert_not_called()
      252 LOAD_FAST_BORROW(worker)  254 LOAD_ATTR(terminate)  274 LOAD_ATTR(assert_not_called + NULL|self)
      294 CALL(0)  302 POP_TOP  304 JUMP_BACKWARD(to 202)
 12   for stamp, ports in ((seen - 1, []), (seen, [8081])):
      308 END_FOR  310 POP_ITER
 15   agent.drain({"api": (seen, [])})
      312 LOAD_FAST_BORROW(agent)  314 LOAD_ATTR(drain + NULL|self)  334 LOAD_CONST('api')
      336 LOAD_FAST_BORROW(seen)  338 BUILD_LIST(0)  340 BUILD_TUPLE(2)  342 BUILD_MAP(1)
      344 CALL(1)  352 POP_TOP
 16   worker.terminate.assert_called_once()
      354 LOAD_FAST_BORROW(worker)  356 LOAD_ATTR(terminate)  376 LOAD_ATTR(assert_called_once + NULL|self)
      396 CALL(0)  404 POP_TOP  406 LOAD_CONST(None)  408 RETURN_VALUE
```

#### `DrainTest.test_surge`

```text
 18   def test_surge(self):
      0 RESUME(0)
 19   agent = Agent()
      2 LOAD_GLOBAL(Agent + NULL)  12 CALL(0)  20 STORE_FAST(agent)
 20   key = ("api", 0)
      22 LOAD_CONST(('api', 0))  24 STORE_FAST(key)
 21   old = Mock()
      26 LOAD_GLOBAL(Mock + NULL)  36 CALL(0)  44 STORE_FAST(old)
 22   old.spec = dict(replicas=1, version="v1")
      46 LOAD_GLOBAL(dict + NULL)  56 LOAD_SMALL_INT(1)  58 LOAD_CONST('v1')  60 LOAD_CONST(('replicas', 'version'))
      62 CALL_KW(2)  70 LOAD_FAST_BORROW(old)  72 STORE_ATTR(spec)
 23   agent.workers[key] = old
      82 LOAD_FAST_BORROW_LOAD_FAST_BORROW(old, agent)  84 LOAD_ATTR(workers)  104 LOAD_FAST_BORROW(key)
      106 STORE_SUBSCR
 24   agent.launch = Mock()
      110 LOAD_GLOBAL(Mock + NULL)  120 CALL(0)  128 LOAD_FAST_BORROW(agent)  130 STORE_ATTR(launch)
 25   agent.roll({"api": dict(old.spec, replicas=2)}, {key: 0})
      140 LOAD_FAST_BORROW(agent)  142 LOAD_ATTR(roll + NULL|self)  162 LOAD_CONST('api')
      164 LOAD_GLOBAL(dict + NULL)  174 LOAD_FAST_BORROW(old)  176 LOAD_ATTR(spec)
      196 LOAD_SMALL_INT(2)  198 LOAD_CONST(('replicas',))  200 CALL_KW(2)  208 BUILD_MAP(1)
      210 LOAD_FAST_BORROW(key)  212 LOAD_SMALL_INT(0)  214 BUILD_MAP(1)  216 CALL(2)
      224 POP_TOP
 26   agent.launch.assert_not_called()
      226 LOAD_FAST_BORROW(agent)  228 LOAD_ATTR(launch)  248 LOAD_ATTR(assert_not_called + NULL|self)
      268 CALL(0)  276 POP_TOP
 27   agent.roll({"api": dict(old.spec, version="v2")}, {key: 0})
      278 LOAD_FAST_BORROW(agent)  280 LOAD_ATTR(roll + NULL|self)  300 LOAD_CONST('api')
      302 LOAD_GLOBAL(dict + NULL)  312 LOAD_FAST_BORROW(old)  314 LOAD_ATTR(spec)
      334 LOAD_CONST('v2')  336 LOAD_CONST(('version',))  338 CALL_KW(2)  346 BUILD_MAP(1)
      348 LOAD_FAST_BORROW(key)  350 LOAD_SMALL_INT(0)  352 BUILD_MAP(1)  354 CALL(2)
      362 POP_TOP
 28   agent.launch.assert_called_once()
      364 LOAD_FAST_BORROW(agent)  366 LOAD_ATTR(launch)  386 LOAD_ATTR(assert_called_once + NULL|self)
      406 CALL(0)  414 POP_TOP
 29   self.assertIs(agent.workers[key], old)
      416 LOAD_FAST_BORROW(self)  418 LOAD_ATTR(assertIs + NULL|self)  438 LOAD_FAST_BORROW(agent)
      440 LOAD_ATTR(workers)  460 LOAD_FAST_BORROW(key)  462 BINARY_OP([])  474 LOAD_FAST_BORROW(old)
      476 CALL(2)  484 POP_TOP  486 LOAD_CONST(None)  488 RETURN_VALUE
```
