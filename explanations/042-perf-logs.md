# 042 — Persist the last 64 KiB per worker slot and protect port discovery

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `289cbb5`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/042-perf-logs.md`.

- `minikube_py/agent/node.py` at blob `095b085f1d9f417a198cde0093cb5bd823cd1e38`
- `minikube_py/agent/replica.py` at blob `ce500846031adb80598e694d52ad156ebaec0831`
- `minikube_py/agent/run.py` at blob `5cf71bbbfd6cb308bc51191d5270091ec924b8a5`
- `test_logs.py` at blob `7be0af48234376cc72aaea59ddf4f37cebf906b5`

`python3 -m unittest -v test_cluster test_logs test_drain` passed eight checks, including two complete buffer turnovers. A 64 KiB snapshot averaged 156 µs on temporary storage.

Each sample creates a private temporary directory, writes the full
64 KiB buffer, replaces a file and removes the directory. Copy cost scales
up to the log limit. The previous and new contents briefly coexist. No
fsync is requested, so this measures local cached writes and metadata
work. Ordinary log polling also performs pipe reads and can incur disk waits.

[Step-by-step explanation](042-explain-logs.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 100 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 100 -s 'from minikube_py.agent.replica import Replica; from tempfile import TemporaryDirectory; from pathlib import Path; tmp=TemporaryDirectory(); w=Replica.__new__(Replica); w.log_path=Path(tmp.name)/"worker.log"; w.log=bytearray(65536)' 'w.save_log()'
```

Batch times in ns were 15784798, 16135727, 15626710, 16255185, 15871685, 15296203, 15381130, 15317813, 14719894.

- Mean = 140,389,145 / 900 = **155,987.94 ns/op**.
- Idealized local target = fastest batch / 100 = **147,198.94 ns/op**.
  Gap = 8,789.00 ns/op or 5.97%.
- Practical target = third fastest batch / 100 = **153,178.13 ns/op**.
  Gap = 2,809.81 ns/op or 1.83%.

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
 10   def __init__(self, root=None, namespaces=False, logs=None):
      20 LOAD_CONST((None, False, None))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION
      26 SET_FUNCTION_ATTRIBUTE(defaults)  28 STORE_NAME(__init__)
 20   def launch(self, key, spec, bucket):
      30 LOAD_CONST(launch)  32 MAKE_FUNCTION  34 STORE_NAME(launch)
 34   def reconcile(self, services, plan):
      36 LOAD_CONST(reconcile)  38 MAKE_FUNCTION  40 STORE_NAME(reconcile)
 58   def roll(self, services, plan):
      42 LOAD_CONST(roll)  44 MAKE_FUNCTION  46 STORE_NAME(roll)
 85   def retire(self, name, worker):
      48 LOAD_CONST(retire)  50 MAKE_FUNCTION  52 STORE_NAME(retire)
 88   def drain(self, traffic):
      54 LOAD_CONST(drain)  56 MAKE_FUNCTION  58 STORE_NAME(drain)
 98   def close(self):
      60 LOAD_CONST(close)  62 MAKE_FUNCTION  64 STORE_NAME(close)  66 LOAD_CONST(('candidate', 'health', 'logs', 'namespaces', 'retiring', 'roll_health', 'root', 'workers'))
      68 STORE_NAME(__static_attributes__)  70 LOAD_FAST_BORROW(__classdict__)  72 STORE_NAME(__classdictcell__)
      74 LOAD_CONST(None)  76 RETURN_VALUE
```

#### `Agent.__init__`

```text
 10   def __init__(self, root=None, namespaces=False, logs=None):
      0 RESUME(0)
 11   self.logs = logs
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(logs, self)  4 STORE_ATTR(logs)
 12   self.namespaces = namespaces
      14 LOAD_FAST_BORROW_LOAD_FAST_BORROW(namespaces, self)  16 STORE_ATTR(namespaces)
 13   self.root = root
      26 LOAD_FAST_BORROW_LOAD_FAST_BORROW(root, self)  28 STORE_ATTR(root)
 14   self.workers = {}
      38 BUILD_MAP(0)  40 LOAD_FAST_BORROW(self)  42 STORE_ATTR(workers)
 15   self.health = {}
      52 BUILD_MAP(0)  54 LOAD_FAST_BORROW(self)  56 STORE_ATTR(health)
 16   self.retiring = {}
      66 BUILD_MAP(0)  68 LOAD_FAST_BORROW(self)  70 STORE_ATTR(retiring)
 17   self.candidate = None
      80 LOAD_CONST(None)  82 LOAD_FAST_BORROW(self)  84 STORE_ATTR(candidate)
 18   self.roll_health = Health()
      94 LOAD_GLOBAL(Health + NULL)  104 CALL(0)  112 LOAD_FAST_BORROW(self)  114 STORE_ATTR(roll_health)
      124 LOAD_CONST(None)  126 RETURN_VALUE
```

#### `Agent.launch`

```text
 20   def launch(self, key, spec, bucket):
      0 RESUME(0)
 21   group = None
      2 LOAD_CONST(None)  4 STORE_FAST(group)
 22   if self.root:
      6 LOAD_FAST_BORROW(self)  8 LOAD_ATTR(root)  28 TO_BOOL  36 POP_JUMP_IF_FALSE(to 118)
      40 NOT_TAKEN
 23   group = create(self.root, spec["cpu_pct"], spec["mem_mb"], 32)
      42 LOAD_GLOBAL(create + NULL)  52 LOAD_FAST_BORROW(self)  54 LOAD_ATTR(root)
      74 LOAD_FAST_BORROW(spec)  76 LOAD_CONST('cpu_pct')  78 BINARY_OP([])  90 LOAD_FAST_BORROW(spec)
      92 LOAD_CONST('mem_mb')  94 BINARY_OP([])  106 LOAD_SMALL_INT(32)  108 CALL(4)
      116 STORE_FAST(group)
 24   try:
      118 NOP
 25   worker = Replica(spec, bucket, group, self.namespaces)
      120 LOAD_GLOBAL(Replica + NULL)  130 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, bucket)
      132 LOAD_FAST_BORROW_LOAD_FAST_BORROW(group, self)  134 LOAD_ATTR(namespaces)
      154 CALL(4)  162 STORE_FAST(worker)
 26   if self.logs:
      164 LOAD_FAST_BORROW(self)  166 LOAD_ATTR(logs)  186 TO_BOOL  194 POP_JUMP_IF_FALSE(to 288)
      198 NOT_TAKEN
 27   worker.log_path = self.logs / f"{key[0]}-{key[1]}.log"
      200 LOAD_FAST_BORROW(self)  202 LOAD_ATTR(logs)  222 LOAD_FAST_BORROW(key)  224 LOAD_SMALL_INT(0)
      226 BINARY_OP([])  238 FORMAT_SIMPLE  240 LOAD_CONST('-')  242 LOAD_FAST_BORROW(key)
      244 LOAD_SMALL_INT(1)  246 BINARY_OP([])  258 FORMAT_SIMPLE  260 LOAD_CONST('.log')
      262 BUILD_STRING(4)  264 BINARY_OP(/)  276 LOAD_FAST_BORROW(worker)  278 STORE_ATTR(log_path)
 28   return worker
      288 LOAD_FAST_BORROW(worker)  290 RETURN_VALUE
  -   (compiler-generated)
      292 PUSH_EXC_INFO
 29   except OSError:
      294 LOAD_GLOBAL(OSError)  304 CHECK_EXC_MATCH  306 POP_JUMP_IF_FALSE(to 364)
      310 NOT_TAKEN  312 POP_TOP
 30   if group:
      314 LOAD_FAST(group)  316 TO_BOOL  324 POP_JUMP_IF_FALSE(to 362)  328 NOT_TAKEN
 31   group.rmdir()
      330 LOAD_FAST(group)  332 LOAD_ATTR(rmdir + NULL|self)  352 CALL(0)  360 POP_TOP
 32   raise
      362 RAISE_VARARGS(0)
 29   except OSError:
      364 RERAISE(0)
  -   (compiler-generated)
      366 COPY(3)  368 POP_EXCEPT  370 RERAISE(1)
```

#### `Agent.reconcile`

```text
 34   def reconcile(self, services, plan):
      0 RESUME(0)
 35   desired = {key for key, bucket in plan.items() if bucket is not None}
      2 LOAD_FAST_BORROW(plan)  4 LOAD_ATTR(items + NULL|self)  24 CALL(0)  32 GET_ITER
      34 LOAD_FAST_AND_CLEAR(key)  36 LOAD_FAST_AND_CLEAR(bucket)  38 SWAP(3)  40 BUILD_SET(0)
      42 SWAP(2)
 35   desired = {key for key, bucket in plan.items() if bucket is not None}
      44 FOR_ITER(to 74)  48 UNPACK_SEQUENCE(2)  52 STORE_FAST_STORE_FAST(key, bucket)
      54 LOAD_FAST_BORROW(bucket)  56 POP_JUMP_IF_NOT_NONE(to 66)  60 NOT_TAKEN  62 JUMP_BACKWARD(to 44)
 35   desired = {key for key, bucket in plan.items() if bucket is not None}
      66 LOAD_FAST_BORROW(key)  68 SET_ADD(2)  70 JUMP_BACKWARD(to 44)
 35   desired = {key for key, bucket in plan.items() if bucket is not None}
      74 END_FOR  76 POP_ITER  78 STORE_FAST(desired)  80 STORE_FAST(key)  82 STORE_FAST(bucket)
 36   for key, worker in list(self.workers.items()):
      84 LOAD_GLOBAL(list + NULL)  94 LOAD_FAST_BORROW(self)  96 LOAD_ATTR(workers)
      116 LOAD_ATTR(items + NULL|self)  136 CALL(0)  144 CALL(1)  152 GET_ITER
 36   for key, worker in list(self.workers.items()):
      154 FOR_ITER(to 370)  158 UNPACK_SEQUENCE(2)  162 STORE_FAST_STORE_FAST(key, worker)
 37   record = self.health[key]
      164 LOAD_FAST_BORROW(self)  166 LOAD_ATTR(health)  186 LOAD_FAST_BORROW(key)
      188 BINARY_OP([])  200 STORE_FAST(record)
 38   if worker.poll() is not None:
      202 LOAD_FAST_BORROW(worker)  204 LOAD_ATTR(poll + NULL|self)  224 CALL(0)  232 POP_JUMP_IF_NONE(to 272)
      236 NOT_TAKEN
 39   record.crashed()
      238 LOAD_FAST_BORROW(record)  240 LOAD_ATTR(crashed + NULL|self)  260 CALL(0)
      268 POP_TOP  270 JUMP_FORWARD(to 340)
 40   elif key not in desired:
      272 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, desired)  274 CONTAINS_OP(not in)
      278 POP_JUMP_IF_FALSE(to 336)  282 NOT_TAKEN
 41   self.retire(key[0], worker)
      284 LOAD_FAST_BORROW(self)  286 LOAD_ATTR(retire + NULL|self)  306 LOAD_FAST_BORROW(key)
      308 LOAD_SMALL_INT(0)  310 BINARY_OP([])  322 LOAD_FAST_BORROW(worker)  324 CALL(2)
      332 POP_TOP  334 JUMP_FORWARD(to 340)
 43   continue
      336 JUMP_BACKWARD(to 154)
 44   del self.workers[key]
      340 LOAD_FAST_BORROW(self)  342 LOAD_ATTR(workers)  362 LOAD_FAST_BORROW(key)
      364 DELETE_SUBSCR  366 JUMP_BACKWARD(to 154)
 36   for key, worker in list(self.workers.items()):
      370 END_FOR  372 POP_ITER
 45   if self.workers:
      374 LOAD_FAST_BORROW(self)  376 LOAD_ATTR(workers)  396 TO_BOOL  404 POP_JUMP_IF_FALSE(to 676)
      408 NOT_TAKEN
 46   for key in asyncio.run(unhealthy(self.workers, self.health)):
      410 LOAD_GLOBAL(asyncio)  420 LOAD_ATTR(run)  440 PUSH_NULL  442 LOAD_GLOBAL(unhealthy + NULL)
      452 LOAD_FAST_BORROW(self)  454 LOAD_ATTR(workers)  474 LOAD_FAST_BORROW(self)
      476 LOAD_ATTR(health)  496 CALL(2)  504 CALL(1)  512 GET_ITER
 46   for key in asyncio.run(unhealthy(self.workers, self.health)):
      514 FOR_ITER(to 672)  518 STORE_FAST(key)
 47   self.workers.pop(key).terminate()
      520 LOAD_FAST_BORROW(self)  522 LOAD_ATTR(workers)  542 LOAD_ATTR(pop + NULL|self)
      562 LOAD_FAST_BORROW(key)  564 CALL(1)  572 LOAD_ATTR(terminate + NULL|self)
      592 CALL(0)  600 POP_TOP
 48   self.health[key].crashed()
      602 LOAD_FAST_BORROW(self)  604 LOAD_ATTR(health)  624 LOAD_FAST_BORROW(key)
      626 BINARY_OP([])  638 LOAD_ATTR(crashed + NULL|self)  658 CALL(0)  666 POP_TOP
      668 JUMP_BACKWARD(to 514)
 46   for key in asyncio.run(unhealthy(self.workers, self.health)):
      672 END_FOR  674 POP_ITER
 49   for key in self.health.keys() - desired:
      676 LOAD_FAST_BORROW(self)  678 LOAD_ATTR(health)  698 LOAD_ATTR(keys + NULL|self)
      718 CALL(0)  726 LOAD_FAST_BORROW(desired)  728 BINARY_OP(-)  740 GET_ITER
 49   for key in self.health.keys() - desired:
      742 FOR_ITER(to 778)  746 STORE_FAST(key)
 50   del self.health[key]
      748 LOAD_FAST_BORROW(self)  750 LOAD_ATTR(health)  770 LOAD_FAST_BORROW(key)
      772 DELETE_SUBSCR  774 JUMP_BACKWARD(to 742)
 49   for key in self.health.keys() - desired:
      778 END_FOR  780 POP_ITER
 51   for key in sorted(desired - self.workers.keys()):
      782 LOAD_GLOBAL(sorted + NULL)  792 LOAD_FAST_BORROW_LOAD_FAST_BORROW(desired, self)
      794 LOAD_ATTR(workers)  814 LOAD_ATTR(keys + NULL|self)  834 CALL(0)  842 BINARY_OP(-)
      854 CALL(1)  862 GET_ITER
 51   for key in sorted(desired - self.workers.keys()):
      864 FOR_ITER(to 1124)  868 STORE_FAST(key)
 52   record = self.health.setdefault(key, Health())
      870 LOAD_FAST_BORROW(self)  872 LOAD_ATTR(health)  892 LOAD_ATTR(setdefault + NULL|self)
      912 LOAD_FAST_BORROW(key)  914 LOAD_GLOBAL(Health + NULL)  924 CALL(0)  932 CALL(2)
      940 STORE_FAST(record)
 53   if time.monotonic() >= record.retry_at:
      942 LOAD_GLOBAL(time)  952 LOAD_ATTR(monotonic)  972 PUSH_NULL  974 CALL(0)  982 LOAD_FAST_BORROW(record)
      984 LOAD_ATTR(retry_at)  1004 COMPARE_OP(bool(>=))  1008 POP_JUMP_IF_TRUE(to 1018)
      1012 NOT_TAKEN  1014 JUMP_BACKWARD(to 864)
 54   self.workers[key] = self.launch(key, services[key[0]], plan[key])
      1018 LOAD_FAST_BORROW(self)  1020 LOAD_ATTR(launch + NULL|self)  1040 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, services)
      1042 LOAD_FAST_BORROW(key)  1044 LOAD_SMALL_INT(0)  1046 BINARY_OP([])  1058 BINARY_OP([])
      1070 LOAD_FAST_BORROW_LOAD_FAST_BORROW(plan, key)  1072 BINARY_OP([])  1084 CALL(3)
      1092 LOAD_FAST_BORROW(self)  1094 LOAD_ATTR(workers)  1114 LOAD_FAST_BORROW(key)
      1116 STORE_SUBSCR  1120 JUMP_BACKWARD(to 864)
 51   for key in sorted(desired - self.workers.keys()):
      1124 END_FOR  1126 POP_ITER
 56   self.roll(services, plan)
      1128 LOAD_FAST_BORROW(self)  1130 LOAD_ATTR(roll + NULL|self)  1150 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      1152 CALL(2)  1160 POP_TOP  1162 LOAD_CONST(None)  1164 RETURN_VALUE
  -   (compiler-generated)
      1166 SWAP(2)  1168 POP_TOP
 35   desired = {key for key, bucket in plan.items() if bucket is not None}
      1170 SWAP(3)  1172 STORE_FAST(bucket)  1174 STORE_FAST(key)  1176 RERAISE(0)
```

#### `Agent.roll`

```text
 58   def roll(self, services, plan):
      0 RESUME(0)
 59   if self.candidate:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(candidate)  24 TO_BOOL  32 EXTENDED_ARG(1)
      34 POP_JUMP_IF_FALSE(to 808)  38 NOT_TAKEN
 60   key, new = self.candidate
      40 LOAD_FAST_BORROW(self)  42 LOAD_ATTR(candidate)  62 UNPACK_SEQUENCE(2)  66 STORE_FAST_STORE_FAST(key, new)
 61   if new.poll() is not None:
      68 LOAD_FAST_BORROW(new)  70 LOAD_ATTR(poll + NULL|self)  90 CALL(0)  98 POP_JUMP_IF_NONE(to 160)
      102 NOT_TAKEN
 62   self.roll_health.crashed()
      104 LOAD_FAST_BORROW(self)  106 LOAD_ATTR(roll_health)  126 LOAD_ATTR(crashed + NULL|self)
      146 CALL(0)  154 POP_TOP  156 EXTENDED_ARG(1)  158 JUMP_FORWARD(to 794)
 63   elif key not in self.workers or new.spec != services[key[0]]:
      160 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, self)  162 LOAD_ATTR(workers)  182 CONTAINS_OP(not in)
      186 POP_JUMP_IF_TRUE(to 252)  190 NOT_TAKEN  192 LOAD_FAST_BORROW(new)  194 LOAD_ATTR(spec)
      214 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)  216 LOAD_SMALL_INT(0)
      218 BINARY_OP([])  230 BINARY_OP([])  242 COMPARE_OP(bool(!=))  246 POP_JUMP_IF_FALSE(to 286)
      250 NOT_TAKEN
 64   new.terminate()
      252 LOAD_FAST_BORROW(new)  254 LOAD_ATTR(terminate + NULL|self)  274 CALL(0)
      282 POP_TOP  284 JUMP_FORWARD(to 794)
 65   elif asyncio.run(self.roll_health.check(new)) or time.monotonic() - new.started > 15:
      286 LOAD_GLOBAL(asyncio)  296 LOAD_ATTR(run)  316 PUSH_NULL  318 LOAD_FAST_BORROW(self)
      320 LOAD_ATTR(roll_health)  340 LOAD_ATTR(check + NULL|self)  360 LOAD_FAST_BORROW(new)
      362 CALL(1)  370 CALL(1)  378 TO_BOOL  386 POP_JUMP_IF_TRUE(to 478)  390 NOT_TAKEN
      392 LOAD_GLOBAL(time)  402 LOAD_ATTR(monotonic)  422 PUSH_NULL  424 CALL(0)  432 LOAD_FAST_BORROW(new)
      434 LOAD_ATTR(started)  454 BINARY_OP(-)  466 LOAD_SMALL_INT(15)  468 COMPARE_OP(bool(>))
      472 POP_JUMP_IF_FALSE(to 564)  476 NOT_TAKEN
 66   new.terminate()
      478 LOAD_FAST_BORROW(new)  480 LOAD_ATTR(terminate + NULL|self)  500 CALL(0)
      508 POP_TOP
 67   self.roll_health.crashed()
      510 LOAD_FAST_BORROW(self)  512 LOAD_ATTR(roll_health)  532 LOAD_ATTR(crashed + NULL|self)
      552 CALL(0)  560 POP_TOP  562 JUMP_FORWARD(to 794)
 68   elif new.ready:
      564 LOAD_FAST_BORROW(new)  566 LOAD_ATTR(ready)  586 TO_BOOL  594 POP_JUMP_IF_FALSE(to 790)
      598 NOT_TAKEN
 69   self.retire(key[0], self.workers[key])
      600 LOAD_FAST_BORROW(self)  602 LOAD_ATTR(retire + NULL|self)  622 LOAD_FAST_BORROW(key)
      624 LOAD_SMALL_INT(0)  626 BINARY_OP([])  638 LOAD_FAST_BORROW(self)  640 LOAD_ATTR(workers)
      660 LOAD_FAST_BORROW(key)  662 BINARY_OP([])  674 CALL(2)  682 POP_TOP
 70   self.workers[key] = new
      684 LOAD_FAST_BORROW_LOAD_FAST_BORROW(new, self)  686 LOAD_ATTR(workers)  706 LOAD_FAST_BORROW(key)
      708 STORE_SUBSCR
 71   self.health[key] = Health()
      712 LOAD_GLOBAL(Health + NULL)  722 CALL(0)  730 LOAD_FAST_BORROW(self)  732 LOAD_ATTR(health)
      752 LOAD_FAST_BORROW(key)  754 STORE_SUBSCR
 72   self.roll_health = Health()
      758 LOAD_GLOBAL(Health + NULL)  768 CALL(0)  776 LOAD_FAST_BORROW(self)  778 STORE_ATTR(roll_health)
      788 JUMP_FORWARD(to 794)
 74   return
      790 LOAD_CONST(None)  792 RETURN_VALUE
 75   self.candidate = None
      794 LOAD_CONST(None)  796 LOAD_FAST_BORROW(self)  798 STORE_ATTR(candidate)
 76   if self.retiring or time.monotonic() < self.roll_health.retry_at:
      808 LOAD_FAST_BORROW(self)  810 LOAD_ATTR(retiring)  830 TO_BOOL  838 POP_JUMP_IF_TRUE(to 936)
      842 NOT_TAKEN  844 LOAD_GLOBAL(time)  854 LOAD_ATTR(monotonic)  874 PUSH_NULL
      876 CALL(0)  884 LOAD_FAST_BORROW(self)  886 LOAD_ATTR(roll_health)  906 LOAD_ATTR(retry_at)
      926 COMPARE_OP(bool(<))  930 POP_JUMP_IF_FALSE(to 940)  934 NOT_TAKEN
 77   return
      936 LOAD_CONST(None)  938 RETURN_VALUE
 78   for key, current in self.workers.items():
      940 LOAD_FAST_BORROW(self)  942 LOAD_ATTR(workers)  962 LOAD_ATTR(items + NULL|self)
      982 CALL(0)  990 GET_ITER
 78   for key, current in self.workers.items():
      992 FOR_ITER(to 1216)  996 UNPACK_SEQUENCE(2)  1000 STORE_FAST_STORE_FAST(key, current)
 79   spec = services[key[0]]
      1002 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)  1004 LOAD_SMALL_INT(0)
      1006 BINARY_OP([])  1018 BINARY_OP([])  1030 STORE_FAST(spec)
 80   current.bucket = plan[key]
      1032 LOAD_FAST_BORROW_LOAD_FAST_BORROW(plan, key)  1034 BINARY_OP([])  1046 LOAD_FAST_BORROW(current)
      1048 STORE_ATTR(bucket)
 81   if current.spec != dict(spec, replicas=current.spec["replicas"]):
      1058 LOAD_FAST_BORROW(current)  1060 LOAD_ATTR(spec)  1080 LOAD_GLOBAL(dict + NULL)
      1090 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, current)  1092 LOAD_ATTR(spec)
      1112 LOAD_CONST('replicas')  1114 BINARY_OP([])  1126 LOAD_CONST(('replicas',))
      1128 CALL_KW(2)  1136 COMPARE_OP(bool(!=))  1140 POP_JUMP_IF_TRUE(to 1150)  1144 NOT_TAKEN
      1146 JUMP_BACKWARD(to 992)
 82   self.candidate = key, self.launch(key, spec, plan[key])
      1150 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, self)  1152 LOAD_ATTR(launch + NULL|self)
      1172 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, spec)  1174 LOAD_FAST_BORROW_LOAD_FAST_BORROW(plan, key)
      1176 BINARY_OP([])  1188 CALL(3)  1196 BUILD_TUPLE(2)  1198 LOAD_FAST_BORROW(self)
      1200 STORE_ATTR(candidate)
 83   return
      1210 POP_TOP  1212 LOAD_CONST(None)  1214 RETURN_VALUE
 78   for key, current in self.workers.items():
      1216 END_FOR  1218 POP_ITER  1220 LOAD_CONST(None)  1222 RETURN_VALUE
```

#### `Agent.retire`

```text
 85   def retire(self, name, worker):
      0 RESUME(0)
 86   self.retiring[worker.pid] = (name, worker, time.monotonic())
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(name, worker)  4 LOAD_GLOBAL(time)  14 LOAD_ATTR(monotonic)
      34 PUSH_NULL  36 CALL(0)  44 BUILD_TUPLE(3)  46 LOAD_FAST_BORROW(self)  48 LOAD_ATTR(retiring)
      68 LOAD_FAST_BORROW(worker)  70 LOAD_ATTR(pid)  90 STORE_SUBSCR  94 LOAD_CONST(None)
      96 RETURN_VALUE
```

#### `Agent.drain`

```text
 88   def drain(self, traffic):
      0 RESUME(0)
 89   for pid, (name, worker, since) in list(self.retiring.items()):
      2 LOAD_GLOBAL(list + NULL)  12 LOAD_FAST_BORROW(self)  14 LOAD_ATTR(retiring)
      34 LOAD_ATTR(items + NULL|self)  54 CALL(0)  62 CALL(1)  70 GET_ITER
 89   for pid, (name, worker, since) in list(self.retiring.items()):
      72 FOR_ITER(to 444)  76 UNPACK_SEQUENCE(2)  80 STORE_FAST(pid)  82 UNPACK_SEQUENCE(3)
      86 STORE_FAST_STORE_FAST(name, worker)  88 STORE_FAST(since)
 90   seen, held = traffic.get(name, (0, []))
      90 LOAD_FAST_BORROW(traffic)  92 LOAD_ATTR(get + NULL|self)  112 LOAD_FAST_BORROW(name)
      114 LOAD_SMALL_INT(0)  116 BUILD_LIST(0)  118 BUILD_TUPLE(2)  120 CALL(2)  128 UNPACK_SEQUENCE(2)
      132 STORE_FAST_STORE_FAST(seen, held)
 91   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      134 LOAD_FAST_LOAD_FAST(since, seen)  136 SWAP(2)  138 COPY(2)  140 COMPARE_OP(<=)
      144 COPY(1)  146 TO_BOOL  154 POP_JUMP_IF_FALSE(to 208)  158 NOT_TAKEN  160 POP_TOP
      162 LOAD_GLOBAL(time)  172 LOAD_ATTR(monotonic)  192 PUSH_NULL  194 CALL(0)  202 COMPARE_OP(<=)
      206 JUMP_FORWARD(to 212)
 91   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      208 SWAP(2)  210 POP_TOP
 91   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      212 COPY(1)  214 TO_BOOL  222 POP_JUMP_IF_FALSE(to 258)  226 NOT_TAKEN  228 POP_TOP
      230 LOAD_FAST_BORROW(worker)  232 LOAD_ATTR(port)  252 LOAD_FAST_BORROW(held)
      254 CONTAINS_OP(not in)
 91   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      258 STORE_FAST(acknowledged)
 92   if worker.poll() is None:
      260 LOAD_FAST_BORROW(worker)  262 LOAD_ATTR(poll + NULL|self)  282 CALL(0)  290 POP_JUMP_IF_NOT_NONE(to 414)
      294 NOT_TAKEN
 93   if not acknowledged and time.monotonic() - since < 9:
      296 LOAD_FAST_BORROW(acknowledged)  298 TO_BOOL  306 POP_JUMP_IF_TRUE(to 382)
      310 NOT_TAKEN  312 LOAD_GLOBAL(time)  322 LOAD_ATTR(monotonic)  342 PUSH_NULL
      344 CALL(0)  352 LOAD_FAST_BORROW(since)  354 BINARY_OP(-)  366 LOAD_SMALL_INT(9)
      368 COMPARE_OP(bool(<))  372 POP_JUMP_IF_FALSE(to 382)  376 NOT_TAKEN
 94   continue
      378 JUMP_BACKWARD(to 72)
 95   worker.terminate()
      382 LOAD_FAST_BORROW(worker)  384 LOAD_ATTR(terminate + NULL|self)  404 CALL(0)
      412 POP_TOP
 96   del self.retiring[pid]
      414 LOAD_FAST_BORROW(self)  416 LOAD_ATTR(retiring)  436 LOAD_FAST_BORROW(pid)
      438 DELETE_SUBSCR  440 JUMP_BACKWARD(to 72)
 89   for pid, (name, worker, since) in list(self.retiring.items()):
      444 END_FOR  446 POP_ITER  448 LOAD_CONST(None)  450 RETURN_VALUE
```

#### `Agent.close`

```text
 98   def close(self):
      0 RESUME(0)
 99   self.reconcile({}, {})
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(reconcile + NULL|self)  24 BUILD_MAP(0)
      26 BUILD_MAP(0)  28 CALL(2)  36 POP_TOP
100   for _, worker, _ in self.retiring.values():
      38 LOAD_FAST_BORROW(self)  40 LOAD_ATTR(retiring)  60 LOAD_ATTR(values + NULL|self)
      80 CALL(0)  88 GET_ITER
100   for _, worker, _ in self.retiring.values():
      90 FOR_ITER(to 138)  94 UNPACK_SEQUENCE(3)  98 STORE_FAST_STORE_FAST(_, worker)
      100 STORE_FAST(_)
101   worker.terminate()
      102 LOAD_FAST_BORROW(worker)  104 LOAD_ATTR(terminate + NULL|self)  124 CALL(0)
      132 POP_TOP  134 JUMP_BACKWARD(to 90)
100   for _, worker, _ in self.retiring.values():
      138 END_FOR  140 POP_ITER
102   self.retiring.clear()
      142 LOAD_FAST_BORROW(self)  144 LOAD_ATTR(retiring)  164 LOAD_ATTR(clear + NULL|self)
      184 CALL(0)  192 POP_TOP  194 LOAD_CONST(None)  196 RETURN_VALUE
```

### `minikube_py/agent/replica.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)
  2   import sys
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(sys)  16 STORE_NAME(sys)
  3   import tempfile
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(tempfile)  24 STORE_NAME(tempfile)
  4   import time
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(time)  32 STORE_NAME(time)
  5   from pathlib import Path
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(('Path',))  38 IMPORT_NAME(pathlib)  40 IMPORT_FROM(Path)
      42 STORE_NAME(Path)  44 POP_TOP
  7   from minikube_py.agent.process import spawn, stop
      46 LOAD_SMALL_INT(0)  48 LOAD_CONST(('spawn', 'stop'))  50 IMPORT_NAME(minikube_py.agent.process)
      52 IMPORT_FROM(spawn)  54 STORE_NAME(spawn)  56 IMPORT_FROM(stop)  58 STORE_NAME(stop)
      60 POP_TOP
 10   class Replica:
      62 LOAD_BUILD_CLASS  64 PUSH_NULL  66 LOAD_CONST(Replica)  68 MAKE_FUNCTION  70 LOAD_CONST('Replica')
      72 CALL(2)  80 STORE_NAME(Replica)  82 LOAD_CONST(None)  84 RETURN_VALUE
```

#### `Replica`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 10   class Replica:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Replica')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(10)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 11   def __init__(self, spec, bucket, group=None, namespaces=False):
      20 LOAD_CONST((None, False))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION  26 SET_FUNCTION_ATTRIBUTE(defaults)
      28 STORE_NAME(__init__)
 27   def drain(self):
      30 LOAD_CONST(drain)  32 MAKE_FUNCTION  34 STORE_NAME(drain)
 40   def save_log(self):
      36 LOAD_CONST(save_log)  38 MAKE_FUNCTION  40 STORE_NAME(save_log)
 50   def poll(self):
      42 LOAD_CONST(poll)  44 MAKE_FUNCTION  46 STORE_NAME(poll)
 58   def terminate(self):
      48 LOAD_CONST(terminate)  50 MAKE_FUNCTION  52 STORE_NAME(terminate)
 63   def release(self):
      54 LOAD_CONST(release)  56 MAKE_FUNCTION  58 STORE_NAME(release)  60 LOAD_CONST(('announcing', 'bucket', 'group', 'log', 'log_path', 'output', 'pid', 'port', 'ready', 'spec', 'started'))
      62 STORE_NAME(__static_attributes__)  64 LOAD_FAST_BORROW(__classdict__)  66 STORE_NAME(__classdictcell__)
      68 LOAD_CONST(None)  70 RETURN_VALUE
```

#### `Replica.__init__`

```text
 11   def __init__(self, spec, bucket, group=None, namespaces=False):
      0 RESUME(0)
 12   self.spec = spec
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, self)  4 STORE_ATTR(spec)
 13   self.bucket = bucket
      14 LOAD_FAST_BORROW_LOAD_FAST_BORROW(bucket, self)  16 STORE_ATTR(bucket)
 14   self.group = group
      26 LOAD_FAST_BORROW_LOAD_FAST_BORROW(group, self)  28 STORE_ATTR(group)
 15   self.started = time.monotonic()
      38 LOAD_GLOBAL(time)  48 LOAD_ATTR(monotonic)  68 PUSH_NULL  70 CALL(0)  78 LOAD_FAST_BORROW(self)
      80 STORE_ATTR(started)
 16   self.ready = False
      90 LOAD_CONST(False)  92 LOAD_FAST_BORROW(self)  94 STORE_ATTR(ready)
 17   self.port = None
      104 LOAD_CONST(None)  106 LOAD_FAST_BORROW(self)  108 STORE_ATTR(port)
 18   self.log = bytearray()
      118 LOAD_GLOBAL(bytearray + NULL)  128 CALL(0)  136 LOAD_FAST_BORROW(self)  138 STORE_ATTR(log)
 19   self.log_path = None
      148 LOAD_CONST(None)  150 LOAD_FAST_BORROW(self)  152 STORE_ATTR(log_path)
 20   self.announcing = True
      162 LOAD_CONST(True)  164 LOAD_FAST_BORROW(self)  166 STORE_ATTR(announcing)
 21   command = spec["command"]
      176 LOAD_FAST_BORROW(spec)  178 LOAD_CONST('command')  180 BINARY_OP([])  192 STORE_FAST(command)
 22   if namespaces:
      194 LOAD_FAST_BORROW(namespaces)  196 TO_BOOL  204 POP_JUMP_IF_FALSE(to 252)
      208 NOT_TAKEN
 23   command = [sys.executable, "-m", "minikube_py.isolation.launch", *command]
      210 LOAD_GLOBAL(sys)  220 LOAD_ATTR(executable)  240 LOAD_CONST('-m')  242 LOAD_CONST('minikube_py.isolation.launch')
      244 BUILD_LIST(3)  246 LOAD_FAST_BORROW(command)  248 LIST_EXTEND(1)  250 STORE_FAST(command)
 24   self.pid, self.output = spawn(command, group, merge_stderr=True)
      252 LOAD_GLOBAL(spawn + NULL)  262 LOAD_FAST_BORROW_LOAD_FAST_BORROW(command, group)
      264 LOAD_CONST(True)  266 LOAD_CONST(('merge_stderr',))  268 CALL_KW(3)  276 UNPACK_SEQUENCE(2)
      280 LOAD_FAST_BORROW(self)  282 STORE_ATTR(pid)  292 LOAD_FAST_BORROW(self)
      294 STORE_ATTR(output)
 25   os.set_blocking(self.output.fileno(), False)
      304 LOAD_GLOBAL(os)  314 LOAD_ATTR(set_blocking)  334 PUSH_NULL  336 LOAD_FAST_BORROW(self)
      338 LOAD_ATTR(output)  358 LOAD_ATTR(fileno + NULL|self)  378 CALL(0)  386 LOAD_CONST(False)
      388 CALL(2)  396 POP_TOP  398 LOAD_CONST(None)  400 RETURN_VALUE
```

#### `Replica.drain`

```text
 27   def drain(self):
      0 RESUME(0)
 28   data = self.output.read1(65536)
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(output)  24 LOAD_ATTR(read1 + NULL|self)
      44 LOAD_CONST(65536)  46 CALL(1)  54 STORE_FAST(data)
 29   if data:
      56 LOAD_FAST_BORROW(data)  58 TO_BOOL  66 EXTENDED_ARG(1)  68 POP_JUMP_IF_FALSE(to 600)
      72 NOT_TAKEN
 30   self.log.extend(data)
      74 LOAD_FAST_BORROW(self)  76 LOAD_ATTR(log)  96 LOAD_ATTR(extend + NULL|self)
      116 LOAD_FAST_BORROW(data)  118 CALL(1)  126 POP_TOP
 31   if self.announcing and (b"\n" in self.log or len(self.log) > 5):
      128 LOAD_FAST_BORROW(self)  130 LOAD_ATTR(announcing)  150 TO_BOOL  158 POP_JUMP_IF_FALSE(to 494)
      162 NOT_TAKEN  164 LOAD_CONST(b'\n')  166 LOAD_FAST_BORROW(self)  168 LOAD_ATTR(log)
      188 CONTAINS_OP(in)  192 POP_JUMP_IF_TRUE(to 250)  196 NOT_TAKEN  198 LOAD_GLOBAL(len + NULL)
      208 LOAD_FAST_BORROW(self)  210 LOAD_ATTR(log)  230 CALL(1)  238 LOAD_SMALL_INT(5)
      240 COMPARE_OP(bool(>))  244 POP_JUMP_IF_FALSE(to 494)  248 NOT_TAKEN
 32   self.announcing = False
      250 LOAD_CONST(False)  252 LOAD_FAST_BORROW(self)  254 STORE_ATTR(announcing)
 33   line = self.log.partition(b"\n")[0]
      264 LOAD_FAST_BORROW(self)  266 LOAD_ATTR(log)  286 LOAD_ATTR(partition + NULL|self)
      306 LOAD_CONST(b'\n')  308 CALL(1)  316 LOAD_SMALL_INT(0)  318 BINARY_OP([])  330 STORE_FAST(line)
 34   if len(line) <= 5 and line.isdigit() and 0 < int(line) <= 65535:
      332 LOAD_GLOBAL(len + NULL)  342 LOAD_FAST_BORROW(line)  344 CALL(1)  352 LOAD_SMALL_INT(5)
      354 COMPARE_OP(bool(<=))  358 POP_JUMP_IF_FALSE(to 494)  362 NOT_TAKEN  364 LOAD_FAST_BORROW(line)
      366 LOAD_ATTR(isdigit + NULL|self)  386 CALL(0)  394 TO_BOOL  402 POP_JUMP_IF_FALSE(to 494)
      406 NOT_TAKEN  408 LOAD_SMALL_INT(0)  410 LOAD_GLOBAL(int + NULL)  420 LOAD_FAST_BORROW(line)
      422 CALL(1)  430 SWAP(2)  432 COPY(2)  434 COMPARE_OP(bool(<))  438 POP_JUMP_IF_FALSE(to 458)
      442 NOT_TAKEN  444 LOAD_CONST(65535)  446 COMPARE_OP(bool(<=))  450 POP_JUMP_IF_FALSE(to 494)
      454 NOT_TAKEN  456 JUMP_FORWARD(to 462)
 34   if len(line) <= 5 and line.isdigit() and 0 < int(line) <= 65535:
      458 POP_TOP  460 JUMP_FORWARD(to 494)
 35   self.port = int(line)
      462 LOAD_GLOBAL(int + NULL)  472 LOAD_FAST_BORROW(line)  474 CALL(1)  482 LOAD_FAST_BORROW(self)
      484 STORE_ATTR(port)
 36   del self.log[:-65536]
      494 LOAD_FAST_BORROW(self)  496 LOAD_ATTR(log)  516 LOAD_CONST(None)  518 LOAD_CONST(-65536)
      520 BUILD_SLICE(2)  522 DELETE_SUBSCR
 37   if self.log_path:
      524 LOAD_FAST_BORROW(self)  526 LOAD_ATTR(log_path)  546 TO_BOOL  554 POP_JUMP_IF_FALSE(to 596)
      558 NOT_TAKEN
 38   self.save_log()
      560 LOAD_FAST_BORROW(self)  562 LOAD_ATTR(save_log + NULL|self)  582 CALL(0)
      590 POP_TOP  592 LOAD_CONST(None)  594 RETURN_VALUE
 37   if self.log_path:
      596 LOAD_CONST(None)  598 RETURN_VALUE
 29   if data:
      600 LOAD_CONST(None)  602 RETURN_VALUE
```

#### `Replica.save_log`

```text
 40   def save_log(self):
      0 RESUME(0)
 41   try:
      2 NOP
 42   with tempfile.TemporaryDirectory(dir=self.log_path.parent) as directory:
      4 LOAD_GLOBAL(tempfile)  14 LOAD_ATTR(TemporaryDirectory)  34 PUSH_NULL  36 LOAD_FAST_BORROW(self)
      38 LOAD_ATTR(log_path)  58 LOAD_ATTR(parent)  78 LOAD_CONST(('dir',))  80 CALL_KW(1)
      88 COPY(1)  90 LOAD_SPECIAL(__exit__)  92 SWAP(2)  94 SWAP(3)  96 LOAD_SPECIAL(__enter__)
      98 CALL(0)  106 STORE_FAST(directory)
 43   snapshot = Path(directory) / "snapshot"
      108 LOAD_GLOBAL(Path + NULL)  118 LOAD_FAST_BORROW(directory)  120 CALL(1)  128 LOAD_CONST('snapshot')
      130 BINARY_OP(/)  142 STORE_FAST(snapshot)
 44   snapshot.write_bytes(self.log)
      144 LOAD_FAST_BORROW(snapshot)  146 LOAD_ATTR(write_bytes + NULL|self)  166 LOAD_FAST_BORROW(self)
      168 LOAD_ATTR(log)  188 CALL(1)  196 POP_TOP
 45   snapshot.replace(self.log_path)
      198 LOAD_FAST_BORROW(snapshot)  200 LOAD_ATTR(replace + NULL|self)  220 LOAD_FAST_BORROW(self)
      222 LOAD_ATTR(log_path)  242 CALL(1)  250 POP_TOP
 42   with tempfile.TemporaryDirectory(dir=self.log_path.parent) as directory:
      252 LOAD_CONST(None)  254 LOAD_CONST(None)  256 LOAD_CONST(None)  258 CALL(3)
      266 POP_TOP  268 LOAD_CONST(None)  270 RETURN_VALUE  272 PUSH_EXC_INFO  274 WITH_EXCEPT_START
      276 TO_BOOL  284 POP_JUMP_IF_TRUE(to 292)  288 NOT_TAKEN  290 RERAISE(2)
 42   with tempfile.TemporaryDirectory(dir=self.log_path.parent) as directory:
      292 POP_TOP  294 POP_EXCEPT  296 POP_TOP  298 POP_TOP  300 POP_TOP  302 LOAD_CONST(None)
      304 RETURN_VALUE
  -   (compiler-generated)
      306 COPY(3)  308 POP_EXCEPT  310 RERAISE(1)  312 PUSH_EXC_INFO
 46   except OSError as error:
      314 LOAD_GLOBAL(OSError)  324 CHECK_EXC_MATCH  326 POP_JUMP_IF_FALSE(to 454)
      330 NOT_TAKEN  332 STORE_FAST(error)
 47   print(f"log persistence disabled for {self.pid}: {error}", file=sys.stderr)
      334 LOAD_GLOBAL(print + NULL)  344 LOAD_CONST('log persistence disabled for ')
      346 LOAD_FAST(self)  348 LOAD_ATTR(pid)  368 FORMAT_SIMPLE  370 LOAD_CONST(': ')
      372 LOAD_FAST(error)  374 FORMAT_SIMPLE  376 BUILD_STRING(4)  378 LOAD_GLOBAL(sys)
      388 LOAD_ATTR(stderr)  408 LOAD_CONST(('file',))  410 CALL_KW(2)  418 POP_TOP
 48   self.log_path = None
      420 LOAD_CONST(None)  422 LOAD_FAST(self)  424 STORE_ATTR(log_path)  434 POP_EXCEPT
      436 LOAD_CONST(None)  438 STORE_FAST(error)  440 DELETE_FAST(error)  442 LOAD_CONST(None)
      444 RETURN_VALUE
  -   (compiler-generated)
      446 LOAD_CONST(None)  448 STORE_FAST(error)  450 DELETE_FAST(error)  452 RERAISE(1)
 46   except OSError as error:
      454 RERAISE(0)
  -   (compiler-generated)
      456 COPY(3)  458 POP_EXCEPT  460 RERAISE(1)
```

#### `Replica.poll`

```text
 50   def poll(self):
      0 RESUME(0)
 51   self.drain()
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(drain + NULL|self)  24 CALL(0)  32 POP_TOP
 52   pid, status = os.waitpid(self.pid, os.WNOHANG)
      34 LOAD_GLOBAL(os)  44 LOAD_ATTR(waitpid)  64 PUSH_NULL  66 LOAD_FAST_BORROW(self)
      68 LOAD_ATTR(pid)  88 LOAD_GLOBAL(os)  98 LOAD_ATTR(WNOHANG)  118 CALL(2)  126 UNPACK_SEQUENCE(2)
      130 STORE_FAST_STORE_FAST(pid, status)
 53   if pid:
      132 LOAD_FAST_BORROW(pid)  134 TO_BOOL  142 POP_JUMP_IF_FALSE(to 256)  146 NOT_TAKEN
 54   self.drain()
      148 LOAD_FAST_BORROW(self)  150 LOAD_ATTR(drain + NULL|self)  170 CALL(0)  178 POP_TOP
 55   self.release()
      180 LOAD_FAST_BORROW(self)  182 LOAD_ATTR(release + NULL|self)  202 CALL(0)
      210 POP_TOP
 56   return os.waitstatus_to_exitcode(status)
      212 LOAD_GLOBAL(os)  222 LOAD_ATTR(waitstatus_to_exitcode)  242 PUSH_NULL  244 LOAD_FAST_BORROW(status)
      246 CALL(1)  254 RETURN_VALUE
 53   if pid:
      256 LOAD_CONST(None)  258 RETURN_VALUE
```

#### `Replica.terminate`

```text
 58   def terminate(self):
      0 RESUME(0)
 59   code = stop(self.pid)
      2 LOAD_GLOBAL(stop + NULL)  12 LOAD_FAST_BORROW(self)  14 LOAD_ATTR(pid)  34 CALL(1)
      42 STORE_FAST(code)
 60   self.release()
      44 LOAD_FAST_BORROW(self)  46 LOAD_ATTR(release + NULL|self)  66 CALL(0)  74 POP_TOP
 61   return code
      76 LOAD_FAST_BORROW(code)  78 RETURN_VALUE
```

#### `Replica.release`

```text
 63   def release(self):
      0 RESUME(0)
 64   self.output.close()
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(output)  24 LOAD_ATTR(close + NULL|self)
      44 CALL(0)  52 POP_TOP
 65   if self.group:
      54 LOAD_FAST_BORROW(self)  56 LOAD_ATTR(group)  76 TO_BOOL  84 POP_JUMP_IF_FALSE(to 146)
      88 NOT_TAKEN
 66   self.group.rmdir()
      90 LOAD_FAST_BORROW(self)  92 LOAD_ATTR(group)  112 LOAD_ATTR(rmdir + NULL|self)
      132 CALL(0)  140 POP_TOP  142 LOAD_CONST(None)  144 RETURN_VALUE
 65   if self.group:
      146 LOAD_CONST(None)  148 RETURN_VALUE
```

### `minikube_py/agent/run.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import subprocess
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(subprocess)  8 STORE_NAME(subprocess)
  2   import sys
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(sys)  16 STORE_NAME(sys)
  3   import argparse
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(argparse)  24 STORE_NAME(argparse)
  4   import fcntl
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(fcntl)  32 STORE_NAME(fcntl)
  5   import json
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(json)  40 STORE_NAME(json)
  6   import signal
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(None)  46 IMPORT_NAME(signal)  48 STORE_NAME(signal)
  7   import time
      50 LOAD_SMALL_INT(0)  52 LOAD_CONST(None)  54 IMPORT_NAME(time)  56 STORE_NAME(time)
  8   from contextlib import closing
      58 LOAD_SMALL_INT(0)  60 LOAD_CONST(('closing',))  62 IMPORT_NAME(contextlib)
      64 IMPORT_FROM(closing)  66 STORE_NAME(closing)  68 POP_TOP
  9   from pathlib import Path
      70 LOAD_SMALL_INT(0)  72 LOAD_CONST(('Path',))  74 IMPORT_NAME(pathlib)  76 IMPORT_FROM(Path)
      78 STORE_NAME(Path)  80 POP_TOP
 11   from minikube_py.agent.events import child_events
      82 LOAD_SMALL_INT(0)  84 LOAD_CONST(('child_events',))  86 IMPORT_NAME(minikube_py.agent.events)
      88 IMPORT_FROM(child_events)  90 STORE_NAME(child_events)  92 POP_TOP
 12   from minikube_py.agent.node import Agent
      94 LOAD_SMALL_INT(0)  96 LOAD_CONST(('Agent',))  98 IMPORT_NAME(minikube_py.agent.node)
      100 IMPORT_FROM(Agent)  102 STORE_NAME(Agent)  104 POP_TOP
 13   from minikube_py.cli import connect, specs
      106 LOAD_SMALL_INT(0)  108 LOAD_CONST(('connect', 'specs'))  110 IMPORT_NAME(minikube_py.cli)
      112 IMPORT_FROM(connect)  114 STORE_NAME(connect)  116 IMPORT_FROM(specs)  118 STORE_NAME(specs)
      120 POP_TOP
 14   from minikube_py.controlplane.decision import initialize, read
      122 LOAD_SMALL_INT(0)  124 LOAD_CONST(('initialize', 'read'))  126 IMPORT_NAME(minikube_py.controlplane.decision)
      128 IMPORT_FROM(initialize)  130 STORE_NAME(initialize)  132 IMPORT_FROM(read)
      134 STORE_NAME(read)  136 POP_TOP
 15   from minikube_py.controlplane.scheduler import place
      138 LOAD_SMALL_INT(0)  140 LOAD_CONST(('place',))  142 IMPORT_NAME(minikube_py.controlplane.scheduler)
      144 IMPORT_FROM(place)  146 STORE_NAME(place)  148 POP_TOP
 16   from minikube_py.isolation.cgroup import delegated_root
      150 LOAD_SMALL_INT(0)  152 LOAD_CONST(('delegated_root',))  154 IMPORT_NAME(minikube_py.isolation.cgroup)
      156 IMPORT_FROM(delegated_root)  158 STORE_NAME(delegated_root)  160 POP_TOP
 18   def publish(db, agent, plan):
      162 LOAD_CONST(publish)  164 MAKE_FUNCTION  166 STORE_NAME(publish)
 30   def main():
      168 LOAD_CONST(main)  170 MAKE_FUNCTION  172 STORE_NAME(main)
 68   if __name__ == "__main__":
      174 LOAD_NAME(__name__)  176 LOAD_CONST('__main__')  178 COMPARE_OP(bool(==))
      182 POP_JUMP_IF_FALSE(to 206)  186 NOT_TAKEN
 69   main()
      188 LOAD_NAME(main)  190 PUSH_NULL  192 CALL(0)  200 POP_TOP  202 LOAD_CONST(None)
      204 RETURN_VALUE
 68   if __name__ == "__main__":
      206 LOAD_CONST(None)  208 RETURN_VALUE
```

#### `publish`

```text
 18   def publish(db, agent, plan):
      0 RESUME(0)
 19   rows = []
      2 BUILD_LIST(0)  4 STORE_FAST(rows)
 20   for key, bucket in plan.items():
      6 LOAD_FAST_BORROW(plan)  8 LOAD_ATTR(items + NULL|self)  28 CALL(0)  36 GET_ITER
 20   for key, bucket in plan.items():
      38 FOR_ITER(to 350)  42 UNPACK_SEQUENCE(2)  46 STORE_FAST_STORE_FAST(key, bucket)
 21   worker = agent.workers.get(key)
      48 LOAD_FAST_BORROW(agent)  50 LOAD_ATTR(workers)  70 LOAD_ATTR(get + NULL|self)
      90 LOAD_FAST_BORROW(key)  92 CALL(1)  100 STORE_FAST(worker)
 22   info = dict(name=key[0], slot=key[1], bucket=bucket, ready=False)
      102 LOAD_GLOBAL(dict + NULL)  112 LOAD_FAST_BORROW(key)  114 LOAD_SMALL_INT(0)
      116 BINARY_OP([])  128 LOAD_FAST_BORROW(key)  130 LOAD_SMALL_INT(1)  132 BINARY_OP([])
      144 LOAD_FAST_BORROW(bucket)  146 LOAD_CONST(False)  148 LOAD_CONST(('name', 'slot', 'bucket', 'ready'))
      150 CALL_KW(4)  158 STORE_FAST(info)
 23   if worker:
      160 LOAD_FAST_BORROW(worker)  162 TO_BOOL  170 POP_JUMP_IF_FALSE(to 312)  174 NOT_TAKEN
 24   info.update(pid=worker.pid, port=worker.port, version=worker.spec["version"],
      176 LOAD_FAST_BORROW(info)  178 LOAD_ATTR(update + NULL|self)  198 LOAD_FAST_BORROW(worker)
      200 LOAD_ATTR(pid)  220 LOAD_FAST_BORROW(worker)  222 LOAD_ATTR(port)  242 LOAD_FAST_BORROW(worker)
      244 LOAD_ATTR(spec)  264 LOAD_CONST('version')  266 BINARY_OP([])
 25   ready=worker.ready)
      278 LOAD_FAST_BORROW(worker)  280 LOAD_ATTR(ready)
 24   info.update(pid=worker.pid, port=worker.port, version=worker.spec["version"],
      300 LOAD_CONST(('pid', 'port', 'version', 'ready'))  302 CALL_KW(4)  310 POP_TOP
 26   rows.append(info)
      312 LOAD_FAST_BORROW(rows)  314 LOAD_ATTR(append + NULL|self)  334 LOAD_FAST_BORROW(info)
      336 CALL(1)  344 POP_TOP  346 JUMP_BACKWARD(to 38)
 20   for key, bucket in plan.items():
      350 END_FOR  352 POP_ITER
 27   with db:
      354 LOAD_FAST_BORROW(db)  356 COPY(1)  358 LOAD_SPECIAL(__exit__)  360 SWAP(2)
      362 SWAP(3)  364 LOAD_SPECIAL(__enter__)  366 CALL(0)  374 POP_TOP
 28   db.execute("REPLACE INTO inventory VALUES (1,?,?)", (time.time(), json.dumps(rows)))
      376 LOAD_FAST_BORROW(db)  378 LOAD_ATTR(execute + NULL|self)  398 LOAD_CONST('REPLACE INTO inventory VALUES (1,?,?)')
      400 LOAD_GLOBAL(time)  410 LOAD_ATTR(time)  430 PUSH_NULL  432 CALL(0)  440 LOAD_GLOBAL(json)
      450 LOAD_ATTR(dumps)  470 PUSH_NULL  472 LOAD_FAST_BORROW(rows)  474 CALL(1)  482 BUILD_TUPLE(2)
      484 CALL(2)  492 POP_TOP
 27   with db:
      494 LOAD_CONST(None)  496 LOAD_CONST(None)  498 LOAD_CONST(None)  500 CALL(3)
      508 POP_TOP  510 LOAD_CONST(None)  512 RETURN_VALUE  514 PUSH_EXC_INFO  516 WITH_EXCEPT_START
      518 TO_BOOL  526 POP_JUMP_IF_TRUE(to 534)  530 NOT_TAKEN  532 RERAISE(2)
 27   with db:
      534 POP_TOP  536 POP_EXCEPT  538 POP_TOP  540 POP_TOP  542 POP_TOP  544 LOAD_CONST(None)
      546 RETURN_VALUE
  -   (compiler-generated)
      548 COPY(3)  550 POP_EXCEPT  552 RERAISE(1)
```

#### `main`

```text
  -   (compiler-generated)
      0 MAKE_CELL(stopped)
 30   def main():
      2 RESUME(0)
 31   parser = argparse.ArgumentParser()
      4 LOAD_GLOBAL(argparse)  14 LOAD_ATTR(ArgumentParser)  34 PUSH_NULL  36 CALL(0)
      44 STORE_FAST(parser)
 32   parser.add_argument("--db", default="cluster.db")
      46 LOAD_FAST_BORROW(parser)  48 LOAD_ATTR(add_argument + NULL|self)  68 LOAD_CONST('--db')
      70 LOAD_CONST('cluster.db')  72 LOAD_CONST(('default',))  74 CALL_KW(2)  82 POP_TOP
 33   parser.add_argument("--cgroups", action="store_true")
      84 LOAD_FAST_BORROW(parser)  86 LOAD_ATTR(add_argument + NULL|self)  106 LOAD_CONST('--cgroups')
      108 LOAD_CONST('store_true')  110 LOAD_CONST(('action',))  112 CALL_KW(2)  120 POP_TOP
 34   parser.add_argument("--controlled", action="store_true")
      122 LOAD_FAST_BORROW(parser)  124 LOAD_ATTR(add_argument + NULL|self)  144 LOAD_CONST('--controlled')
      146 LOAD_CONST('store_true')  148 LOAD_CONST(('action',))  150 CALL_KW(2)  158 POP_TOP
 35   parser.add_argument("--namespaces", action="store_true")
      160 LOAD_FAST_BORROW(parser)  162 LOAD_ATTR(add_argument + NULL|self)  182 LOAD_CONST('--namespaces')
      184 LOAD_CONST('store_true')  186 LOAD_CONST(('action',))  188 CALL_KW(2)  196 POP_TOP
 36   args = parser.parse_args()
      198 LOAD_FAST_BORROW(parser)  200 LOAD_ATTR(parse_args + NULL|self)  220 CALL(0)
      228 STORE_FAST(args)
 37   if args.namespaces:
      230 LOAD_FAST_BORROW(args)  232 LOAD_ATTR(namespaces)  252 TO_BOOL  260 POP_JUMP_IF_FALSE(to 414)
      264 NOT_TAKEN
 38   probe = subprocess.run([sys.executable, "-m", "minikube_py.isolation.namespaces"])
      266 LOAD_GLOBAL(subprocess)  276 LOAD_ATTR(run)  296 PUSH_NULL  298 LOAD_GLOBAL(sys)
      308 LOAD_ATTR(executable)  328 LOAD_CONST('-m')  330 LOAD_CONST('minikube_py.isolation.namespaces')
      332 BUILD_LIST(3)  334 CALL(1)  342 STORE_FAST(probe)
 39   if probe.returncode:
      344 LOAD_FAST_BORROW(probe)  346 LOAD_ATTR(returncode)  366 TO_BOOL  374 POP_JUMP_IF_FALSE(to 414)
      378 NOT_TAKEN
 40   parser.error("namespace setup failed before worker startup")
      380 LOAD_FAST_BORROW(parser)  382 LOAD_ATTR(error + NULL|self)  402 LOAD_CONST('namespace setup failed before worker startup')
      404 CALL(1)  412 POP_TOP
 41   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      414 LOAD_GLOBAL(open + NULL)  424 LOAD_FAST_BORROW(args)  426 LOAD_ATTR(db)
      446 LOAD_CONST('.lock')  448 BINARY_OP(+)  460 LOAD_CONST('a')  462 CALL(2)  470 COPY(1)
      472 LOAD_SPECIAL(__exit__)  474 SWAP(2)  476 SWAP(3)  478 LOAD_SPECIAL(__enter__)
      480 CALL(0)  488 STORE_FAST(lock)  490 LOAD_GLOBAL(closing + NULL)  500 LOAD_GLOBAL(connect + NULL)
      510 LOAD_FAST_BORROW(args)  512 LOAD_ATTR(db)  532 CALL(1)  540 CALL(1)  548 COPY(1)
      550 LOAD_SPECIAL(__exit__)  552 SWAP(2)  554 SWAP(3)  556 LOAD_SPECIAL(__enter__)
      558 CALL(0)  566 STORE_FAST(db)
 42   fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
      568 LOAD_GLOBAL(fcntl)  578 LOAD_ATTR(flock)  598 PUSH_NULL  600 LOAD_FAST_BORROW(lock)
      602 LOAD_GLOBAL(fcntl)  612 LOAD_ATTR(LOCK_EX)  632 LOAD_GLOBAL(fcntl)  642 LOAD_ATTR(LOCK_NB)
      662 BINARY_OP(|)  674 CALL(2)  682 POP_TOP
 43   initialize(db)
      684 LOAD_GLOBAL(initialize + NULL)  694 LOAD_FAST_BORROW(db)  696 CALL(1)  704 POP_TOP
 44   accepted = ({}, {})
      706 BUILD_MAP(0)  708 BUILD_MAP(0)  710 BUILD_TUPLE(2)  712 STORE_FAST(accepted)
 45   delegation = delegated_root() if args.cgroups else None
      714 LOAD_FAST_BORROW(args)  716 LOAD_ATTR(cgroups)  736 TO_BOOL  744 POP_JUMP_IF_FALSE(to 770)
      748 NOT_TAKEN  750 LOAD_GLOBAL(delegated_root + NULL)  760 CALL(0)  768 JUMP_FORWARD(to 772)
 45   delegation = delegated_root() if args.cgroups else None
      770 LOAD_CONST(None)
 45   delegation = delegated_root() if args.cgroups else None
      772 STORE_FAST(delegation)
 46   logs = Path(args.db + ".logs")
      774 LOAD_GLOBAL(Path + NULL)  784 LOAD_FAST_BORROW(args)  786 LOAD_ATTR(db)
      806 LOAD_CONST('.logs')  808 BINARY_OP(+)  820 CALL(1)  828 STORE_FAST(logs)
 47   logs.mkdir(mode=0o700, exist_ok=True)
      830 LOAD_FAST_BORROW(logs)  832 LOAD_ATTR(mkdir + NULL|self)  852 LOAD_CONST(448)
      854 LOAD_CONST(True)  856 LOAD_CONST(('mode', 'exist_ok'))  858 CALL_KW(2)  866 POP_TOP
 48   stopped = []
      868 BUILD_LIST(0)  870 STORE_DEREF(stopped)
 49   for sig in (signal.SIGTERM, signal.SIGINT):
      872 LOAD_GLOBAL(signal)  882 LOAD_ATTR(SIGTERM)  902 LOAD_GLOBAL(signal)  912 LOAD_ATTR(SIGINT)
      932 BUILD_TUPLE(2)  934 GET_ITER
 49   for sig in (signal.SIGTERM, signal.SIGINT):
      936 FOR_ITER(to 1000)  940 STORE_FAST(sig)
 50   signal.signal(sig, lambda *_: stopped.append(True))
      942 LOAD_GLOBAL(signal)  952 LOAD_ATTR(signal)  972 PUSH_NULL  974 LOAD_FAST_BORROW(sig)
      976 LOAD_FAST_BORROW(stopped)  978 BUILD_TUPLE(1)  980 LOAD_CONST(<lambda>)
      982 MAKE_FUNCTION  984 SET_FUNCTION_ATTRIBUTE(closure)  986 CALL(2)  994 POP_TOP
      996 JUMP_BACKWARD(to 936)
 49   for sig in (signal.SIGTERM, signal.SIGINT):
      1000 END_FOR  1002 POP_ITER
 51   with child_events() as wait, closing(Agent(delegation, args.namespaces, logs)) as agent:
      1004 LOAD_GLOBAL(child_events + NULL)  1014 CALL(0)  1022 COPY(1)  1024 LOAD_SPECIAL(__exit__)
      1026 SWAP(2)  1028 SWAP(3)  1030 LOAD_SPECIAL(__enter__)  1032 CALL(0)  1040 STORE_FAST(wait)
      1042 LOAD_GLOBAL(closing + NULL)  1052 LOAD_GLOBAL(Agent + NULL)  1062 LOAD_FAST_BORROW_LOAD_FAST_BORROW(delegation, args)
      1064 LOAD_ATTR(namespaces)  1084 LOAD_FAST_BORROW(logs)  1086 CALL(3)  1094 CALL(1)
      1102 COPY(1)  1104 LOAD_SPECIAL(__exit__)  1106 SWAP(2)  1108 SWAP(3)  1110 LOAD_SPECIAL(__enter__)
      1112 CALL(0)  1120 STORE_FAST(agent)
 52   try:
      1122 NOP
 53   while not stopped:
      1124 LOAD_DEREF(stopped)  1126 TO_BOOL  1134 POP_JUMP_IF_TRUE(to 1526)  1138 NOT_TAKEN
 54   if args.controlled:
      1140 LOAD_FAST_BORROW(args)  1142 LOAD_ATTR(controlled)  1162 TO_BOOL  1170 POP_JUMP_IF_FALSE(to 1228)
      1174 NOT_TAKEN
 55   accepted = read(db) or accepted
      1176 LOAD_GLOBAL(read + NULL)  1186 LOAD_FAST_BORROW(db)  1188 CALL(1)  1196 COPY(1)
      1198 TO_BOOL  1206 POP_JUMP_IF_TRUE(to 1216)  1210 NOT_TAKEN  1212 POP_TOP  1214 LOAD_FAST(accepted)
 55   accepted = read(db) or accepted
      1216 STORE_FAST(accepted)
 56   services, plan = accepted
      1218 LOAD_FAST_BORROW(accepted)  1220 UNPACK_SEQUENCE(2)  1224 STORE_FAST_STORE_FAST(services, plan)
      1226 JUMP_FORWARD(to 1290)
 58   services = specs(db)
      1228 LOAD_GLOBAL(specs + NULL)  1238 LOAD_FAST_BORROW(db)  1240 CALL(1)  1248 STORE_FAST(services)
 59   plan = place(services, [(100, 256)] * 10)
      1250 LOAD_GLOBAL(place + NULL)  1260 LOAD_FAST_BORROW(services)  1262 LOAD_CONST((100, 256))
      1264 BUILD_LIST(1)  1266 LOAD_SMALL_INT(10)  1268 BINARY_OP(*)  1280 CALL(2)  1288 STORE_FAST(plan)
 60   rows = db.execute("SELECT name,seen,ports FROM traffic")
      1290 LOAD_FAST_BORROW(db)  1292 LOAD_ATTR(execute + NULL|self)  1312 LOAD_CONST('SELECT name,seen,ports FROM traffic')
      1314 CALL(1)  1322 STORE_FAST(rows)
 61   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1324 LOAD_FAST(agent)  1326 LOAD_ATTR(drain + NULL|self)  1346 LOAD_FAST_BORROW(rows)
      1348 GET_ITER  1350 LOAD_FAST_AND_CLEAR(n)  1352 LOAD_FAST_AND_CLEAR(seen)  1354 LOAD_FAST_AND_CLEAR(ports)
      1356 SWAP(4)  1358 BUILD_MAP(0)  1360 SWAP(2)
 61   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1362 FOR_ITER(to 1426)  1366 UNPACK_SEQUENCE(3)  1370 STORE_FAST_STORE_FAST(n, seen)
      1372 STORE_FAST(ports)  1374 LOAD_FAST_BORROW_LOAD_FAST_BORROW(n, seen)  1376 LOAD_GLOBAL(json)
      1386 LOAD_ATTR(loads)  1406 PUSH_NULL  1408 LOAD_FAST_BORROW(ports)  1410 CALL(1)
      1418 BUILD_TUPLE(2)  1420 MAP_ADD(2)  1422 JUMP_BACKWARD(to 1362)
 61   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1426 END_FOR  1428 POP_ITER  1430 SWAP(4)  1432 STORE_FAST(ports)  1434 STORE_FAST(seen)
      1436 STORE_FAST(n)  1438 CALL(1)  1446 POP_TOP
 62   agent.reconcile(services, plan)
      1448 LOAD_FAST_BORROW(agent)  1450 LOAD_ATTR(reconcile + NULL|self)  1470 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      1472 CALL(2)  1480 POP_TOP
 63   publish(db, agent, plan)
      1482 LOAD_GLOBAL(publish + NULL)  1492 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      1494 LOAD_FAST_BORROW(plan)  1496 CALL(3)  1504 POP_TOP
 64   wait(0.2)
      1506 LOAD_FAST_BORROW(wait)  1508 PUSH_NULL  1510 LOAD_CONST(0.2)  1512 CALL(1)
      1520 POP_TOP  1522 JUMP_BACKWARD(to 1124)
 53   while not stopped:
      1526 NOP
 66   publish(db, agent, {})
      1528 LOAD_GLOBAL(publish + NULL)  1538 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      1540 BUILD_MAP(0)  1542 CALL(3)  1550 POP_TOP  1552 NOP
 51   with child_events() as wait, closing(Agent(delegation, args.namespaces, logs)) as agent:
      1554 LOAD_CONST(None)  1556 LOAD_CONST(None)  1558 LOAD_CONST(None)  1560 CALL(3)
      1568 POP_TOP
 51   with child_events() as wait, closing(Agent(delegation, args.namespaces, logs)) as agent:
      1570 LOAD_CONST(None)  1572 LOAD_CONST(None)  1574 LOAD_CONST(None)  1576 CALL(3)
      1584 POP_TOP
 41   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1586 LOAD_CONST(None)  1588 LOAD_CONST(None)  1590 LOAD_CONST(None)  1592 CALL(3)
      1600 POP_TOP
 41   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1602 LOAD_CONST(None)  1604 LOAD_CONST(None)  1606 LOAD_CONST(None)  1608 CALL(3)
      1616 POP_TOP  1618 LOAD_CONST(None)  1620 RETURN_VALUE
  -   (compiler-generated)
      1622 SWAP(2)  1624 POP_TOP
 61   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1626 SWAP(4)  1628 STORE_FAST(ports)  1630 STORE_FAST(seen)  1632 STORE_FAST(n)
      1634 RERAISE(0)
  -   (compiler-generated)
      1636 PUSH_EXC_INFO
 66   publish(db, agent, {})
      1638 LOAD_GLOBAL(publish + NULL)  1648 LOAD_FAST_LOAD_FAST(db, agent)  1650 BUILD_MAP(0)
      1652 CALL(3)  1660 POP_TOP  1662 RERAISE(0)
  -   (compiler-generated)
      1664 COPY(3)  1666 POP_EXCEPT  1668 RERAISE(1)
 51   with child_events() as wait, closing(Agent(delegation, args.namespaces, logs)) as agent:
      1670 PUSH_EXC_INFO  1672 WITH_EXCEPT_START  1674 TO_BOOL  1682 POP_JUMP_IF_TRUE(to 1690)
      1686 NOT_TAKEN  1688 RERAISE(2)
 51   with child_events() as wait, closing(Agent(delegation, args.namespaces, logs)) as agent:
      1690 POP_TOP  1692 POP_EXCEPT  1694 POP_TOP  1696 POP_TOP  1698 POP_TOP  1700 JUMP_BACKWARD_NO_INTERRUPT(to 1570)
  -   (compiler-generated)
      1702 COPY(3)  1704 POP_EXCEPT  1706 RERAISE(1)
 51   with child_events() as wait, closing(Agent(delegation, args.namespaces, logs)) as agent:
      1708 PUSH_EXC_INFO  1710 WITH_EXCEPT_START  1712 TO_BOOL  1720 POP_JUMP_IF_TRUE(to 1728)
      1724 NOT_TAKEN  1726 RERAISE(2)
 51   with child_events() as wait, closing(Agent(delegation, args.namespaces, logs)) as agent:
      1728 POP_TOP  1730 POP_EXCEPT  1732 POP_TOP  1734 POP_TOP  1736 POP_TOP  1738 JUMP_BACKWARD_NO_INTERRUPT(to 1586)
  -   (compiler-generated)
      1740 COPY(3)  1742 POP_EXCEPT  1744 RERAISE(1)
 41   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1746 PUSH_EXC_INFO  1748 WITH_EXCEPT_START  1750 TO_BOOL  1758 POP_JUMP_IF_TRUE(to 1766)
      1762 NOT_TAKEN  1764 RERAISE(2)
 41   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1766 POP_TOP  1768 POP_EXCEPT  1770 POP_TOP  1772 POP_TOP  1774 POP_TOP  1776 JUMP_BACKWARD_NO_INTERRUPT(to 1602)
  -   (compiler-generated)
      1778 COPY(3)  1780 POP_EXCEPT  1782 RERAISE(1)
 41   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1784 PUSH_EXC_INFO  1786 WITH_EXCEPT_START  1788 TO_BOOL  1796 POP_JUMP_IF_TRUE(to 1804)
      1800 NOT_TAKEN  1802 RERAISE(2)
 41   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1804 POP_TOP  1806 POP_EXCEPT  1808 POP_TOP  1810 POP_TOP  1812 POP_TOP  1814 LOAD_CONST(None)
      1816 RETURN_VALUE
  -   (compiler-generated)
      1818 COPY(3)  1820 POP_EXCEPT  1822 RERAISE(1)
```

#### `main.<locals>.<lambda>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 50   signal.signal(sig, lambda *_: stopped.append(True))
      2 RESUME(0)  4 LOAD_DEREF(stopped)  6 LOAD_ATTR(append + NULL|self)  26 LOAD_CONST(True)
      28 CALL(1)  36 RETURN_VALUE
```

### `test_logs.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import io
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(io)  8 STORE_NAME(io)
  2   import tempfile
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(tempfile)  16 STORE_NAME(tempfile)
  3   import unittest
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(unittest)  24 STORE_NAME(unittest)
  4   from pathlib import Path
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('Path',))  30 IMPORT_NAME(pathlib)  32 IMPORT_FROM(Path)
      34 STORE_NAME(Path)  36 POP_TOP
  5   from minikube_py.agent.replica import Replica
      38 LOAD_SMALL_INT(0)  40 LOAD_CONST(('Replica',))  42 IMPORT_NAME(minikube_py.agent.replica)
      44 IMPORT_FROM(Replica)  46 STORE_NAME(Replica)  48 POP_TOP
  6   class LogTest(unittest.TestCase):
      50 LOAD_BUILD_CLASS  52 PUSH_NULL  54 LOAD_CONST(LogTest)  56 MAKE_FUNCTION  58 LOAD_CONST('LogTest')
      60 LOAD_NAME(unittest)  62 LOAD_ATTR(TestCase)  82 CALL(3)  90 STORE_NAME(LogTest)
      92 LOAD_CONST(None)  94 RETURN_VALUE
```

#### `LogTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  6   class LogTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('LogTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(6)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  7   def test_rotation(self):
      20 LOAD_CONST(test_rotation)  22 MAKE_FUNCTION  24 STORE_NAME(test_rotation)
      26 LOAD_CONST(())  28 STORE_NAME(__static_attributes__)  30 LOAD_FAST_BORROW(__classdict__)
      32 STORE_NAME(__classdictcell__)  34 LOAD_CONST(None)  36 RETURN_VALUE
```

#### `LogTest.test_rotation`

```text
  7   def test_rotation(self):
      0 RESUME(0)
  8   worker = Replica.__new__(Replica)
      2 LOAD_GLOBAL(Replica)  12 LOAD_ATTR(__new__)  32 PUSH_NULL  34 LOAD_GLOBAL(Replica)
      44 CALL(1)  52 STORE_FAST(worker)
  9   worker.announcing, worker.port, worker.log = True, None, bytearray()
      54 LOAD_CONST(True)  56 LOAD_CONST(None)  58 LOAD_GLOBAL(bytearray + NULL)  68 CALL(0)
      76 SWAP(3)  78 LOAD_FAST_BORROW(worker)  80 STORE_ATTR(announcing)  90 LOAD_FAST_BORROW(worker)
      92 STORE_ATTR(port)  102 LOAD_FAST_BORROW(worker)  104 STORE_ATTR(log)
 10   worker.output = io.BytesIO(b"x" * 65536 + b"1234\n" + b"z" * 65531 + b"\n")
      114 LOAD_GLOBAL(io)  124 LOAD_ATTR(BytesIO)  144 PUSH_NULL  146 LOAD_CONST(b'x')
      148 LOAD_CONST(65536)  150 BINARY_OP(*)  162 LOAD_CONST(b'1234\n')  164 BINARY_OP(+)
      176 LOAD_CONST(b'z')  178 LOAD_CONST(65531)  180 BINARY_OP(*)  192 BINARY_OP(+)
      204 LOAD_CONST(b'\n')  206 BINARY_OP(+)  218 CALL(1)  226 LOAD_FAST_BORROW(worker)
      228 STORE_ATTR(output)
 11   with tempfile.TemporaryDirectory() as directory:
      238 LOAD_GLOBAL(tempfile)  248 LOAD_ATTR(TemporaryDirectory)  268 PUSH_NULL
      270 CALL(0)  278 COPY(1)  280 LOAD_SPECIAL(__exit__)  282 SWAP(2)  284 SWAP(3)  286 LOAD_SPECIAL(__enter__)
      288 CALL(0)  296 STORE_FAST(directory)
 12   worker.log_path = Path(directory) / "one.log"
      298 LOAD_GLOBAL(Path + NULL)  308 LOAD_FAST_BORROW(directory)  310 CALL(1)  318 LOAD_CONST('one.log')
      320 BINARY_OP(/)  332 LOAD_FAST_BORROW(worker)  334 STORE_ATTR(log_path)
 13   for _ in range(3):
      344 LOAD_GLOBAL(range + NULL)  354 LOAD_SMALL_INT(3)  356 CALL(1)  364 GET_ITER
 13   for _ in range(3):
      366 FOR_ITER(to 408)  370 STORE_FAST(_)
 14   worker.drain()
      372 LOAD_FAST_BORROW(worker)  374 LOAD_ATTR(drain + NULL|self)  394 CALL(0)
      402 POP_TOP  404 JUMP_BACKWARD(to 366)
 13   for _ in range(3):
      408 END_FOR  410 POP_ITER
 15   self.assertIsNone(worker.port)
      412 LOAD_FAST_BORROW(self)  414 LOAD_ATTR(assertIsNone + NULL|self)  434 LOAD_FAST_BORROW(worker)
      436 LOAD_ATTR(port)  456 CALL(1)  464 POP_TOP
 16   self.assertEqual(worker.log_path.read_bytes(), b"234\n" + b"z" * 65531 + b"\n")
      466 LOAD_FAST_BORROW(self)  468 LOAD_ATTR(assertEqual + NULL|self)  488 LOAD_FAST_BORROW(worker)
      490 LOAD_ATTR(log_path)  510 LOAD_ATTR(read_bytes + NULL|self)  530 CALL(0)
      538 LOAD_CONST(b'234\n')  540 LOAD_CONST(b'z')  542 LOAD_CONST(65531)  544 BINARY_OP(*)
      556 BINARY_OP(+)  568 LOAD_CONST(b'\n')  570 BINARY_OP(+)  582 CALL(2)  590 POP_TOP
 11   with tempfile.TemporaryDirectory() as directory:
      592 LOAD_CONST(None)  594 LOAD_CONST(None)  596 LOAD_CONST(None)  598 CALL(3)
      606 POP_TOP  608 LOAD_CONST(None)  610 RETURN_VALUE  612 PUSH_EXC_INFO  614 WITH_EXCEPT_START
      616 TO_BOOL  624 POP_JUMP_IF_TRUE(to 632)  628 NOT_TAKEN  630 RERAISE(2)
 11   with tempfile.TemporaryDirectory() as directory:
      632 POP_TOP  634 POP_EXCEPT  636 POP_TOP  638 POP_TOP  640 POP_TOP  642 LOAD_CONST(None)
      644 RETURN_VALUE
  -   (compiler-generated)
      646 COPY(3)  648 POP_EXCEPT  650 RERAISE(1)
```
