# 016 — Reconcile live workers with assigned slots

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `fdebef3`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/016-perf-agent.md`.

- `minikube_py/agent/node.py` at blob `362dbbe1acae544ad93490137ccee2a2f8e10b43`

The loopback recovery command in the report passed ten crash and scale-down cycles. Nine measured replacements averaged 1.185 s, including the first one-second backoff. Both healthy PIDs survived each crash.

Each trial starts three real workers, kills one, waits for three successful
readiness probes and scales down. Only the interval from signal to observed
readiness is timed. A one-second first backoff gives the ideal lower bound.
The excess includes polling every 50 ms, fork, exec, startup and probes.
Storage is linear in slots and retained log bytes. Sorting missing slots
takes O(R log R) in the worst case. Blocking HTTP probes run serially in
this agent. Slow probes can delay its next iteration. The proxy was absent
and cgroup enforcement disabled during this run.

[Step-by-step explanation](016-explain-agent.md)

### Reproduce the measurement

```sh
python3 - <<'PY'
from minikube_py.agent.node import Agent
from minikube_py.controlplane.scheduler import place
from test_spec import DEMO
import os, signal, time
a = Agent()
services = {"demo": DEMO.copy()}
def converge(n):
    services["demo"]["replicas"] = n
    plan = place(services, [(100,256)]*3)
    limit = time.monotonic()+6
    while time.monotonic()<limit:
        a.reconcile(services,plan)
        ready = {w.pid for w in a.workers.values() if w.ready}
        if len(ready)==n and len(a.workers)==n:
            return ready
        time.sleep(.05)
    raise TimeoutError
try:
    for _ in range(10):
        pids = converge(3)
        victim = min(pids)
        start = time.monotonic_ns()
        os.kill(victim,signal.SIGKILL)
        new = converge(3)
        assert pids-new == {victim}
        print(time.monotonic_ns()-start)
        pids = new
        assert converge(1) < pids
        assert not converge(0)
finally:
    a.close()
PY
```

Batch times in nanoseconds, including one initial warm-up excluded from the calculations, were 1182128257, 1181726781, 1181831526, 1181859299, 1181914938, 1192504233, 1182191126, 1185414084, 1191461337, 1189094035. Each batch ran 1 operation(s).

- Mean = 10667997359 / 9 = **1185333039.89 ns/op**.
- Ideal floor imposed by the workload = 1000000000.00 ns/op. Gap = 185333039.89 ns/op (18.53%).
- Practical third-fastest batch = 1181859299 / 1 = 1181859299.00 ns/op. Gap = 3473740.89 ns/op (0.29%).

Each percentage is (mean / target − 1) × 100. Three batches reached the practical target. The ideal ignores all execution overhead.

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
 14   def launch(self, spec, bucket):
      30 LOAD_CONST(launch)  32 MAKE_FUNCTION  34 STORE_NAME(launch)
 25   def reconcile(self, services, plan):
      36 LOAD_CONST(reconcile)  38 MAKE_FUNCTION  40 STORE_NAME(reconcile)
 46   def close(self):
      42 LOAD_CONST(close)  44 MAKE_FUNCTION  46 STORE_NAME(close)  48 LOAD_CONST(('health', 'root', 'workers'))
      50 STORE_NAME(__static_attributes__)  52 LOAD_FAST_BORROW(__classdict__)  54 STORE_NAME(__classdictcell__)
      56 LOAD_CONST(None)  58 RETURN_VALUE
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
      28 BUILD_MAP(0)  30 LOAD_FAST_BORROW(self)  32 STORE_ATTR(health)  42 LOAD_CONST(None)
      44 RETURN_VALUE
```

#### `Agent.launch`

```text
 14   def launch(self, spec, bucket):
      0 RESUME(0)
 15   group = None
      2 LOAD_CONST(None)  4 STORE_FAST(group)
 16   if self.root:
      6 LOAD_FAST_BORROW(self)  8 LOAD_ATTR(root)  28 TO_BOOL  36 POP_JUMP_IF_FALSE(to 118)
      40 NOT_TAKEN
 17   group = create(self.root, spec["cpu_pct"], spec["mem_mb"], 32)
      42 LOAD_GLOBAL(create + NULL)  52 LOAD_FAST_BORROW(self)  54 LOAD_ATTR(root)
      74 LOAD_FAST_BORROW(spec)  76 LOAD_CONST('cpu_pct')  78 BINARY_OP([])  90 LOAD_FAST_BORROW(spec)
      92 LOAD_CONST('mem_mb')  94 BINARY_OP([])  106 LOAD_SMALL_INT(32)  108 CALL(4)
      116 STORE_FAST(group)
 18   try:
      118 NOP
 19   return Replica(spec, bucket, group)
      120 LOAD_GLOBAL(Replica + NULL)  130 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, bucket)
      132 LOAD_FAST_BORROW(group)  134 CALL(3)  142 RETURN_VALUE
  -   (compiler-generated)
      144 PUSH_EXC_INFO
 20   except OSError:
      146 LOAD_GLOBAL(OSError)  156 CHECK_EXC_MATCH  158 POP_JUMP_IF_FALSE(to 216)
      162 NOT_TAKEN  164 POP_TOP
 21   if group:
      166 LOAD_FAST(group)  168 TO_BOOL  176 POP_JUMP_IF_FALSE(to 214)  180 NOT_TAKEN
 22   group.rmdir()
      182 LOAD_FAST(group)  184 LOAD_ATTR(rmdir + NULL|self)  204 CALL(0)  212 POP_TOP
 23   raise
      214 RAISE_VARARGS(0)
 20   except OSError:
      216 RERAISE(0)
  -   (compiler-generated)
      218 COPY(3)  220 POP_EXCEPT  222 RERAISE(1)
```

#### `Agent.reconcile`

```text
 25   def reconcile(self, services, plan):
      0 RESUME(0)
 26   desired = {key for key, bucket in plan.items() if bucket is not None}
      2 LOAD_FAST_BORROW(plan)  4 LOAD_ATTR(items + NULL|self)  24 CALL(0)  32 GET_ITER
      34 LOAD_FAST_AND_CLEAR(key)  36 LOAD_FAST_AND_CLEAR(bucket)  38 SWAP(3)  40 BUILD_SET(0)
      42 SWAP(2)
 26   desired = {key for key, bucket in plan.items() if bucket is not None}
      44 FOR_ITER(to 74)  48 UNPACK_SEQUENCE(2)  52 STORE_FAST_STORE_FAST(key, bucket)
      54 LOAD_FAST_BORROW(bucket)  56 POP_JUMP_IF_NOT_NONE(to 66)  60 NOT_TAKEN  62 JUMP_BACKWARD(to 44)
 26   desired = {key for key, bucket in plan.items() if bucket is not None}
      66 LOAD_FAST_BORROW(key)  68 SET_ADD(2)  70 JUMP_BACKWARD(to 44)
 26   desired = {key for key, bucket in plan.items() if bucket is not None}
      74 END_FOR  76 POP_ITER  78 STORE_FAST(desired)  80 STORE_FAST(key)  82 STORE_FAST(bucket)
 27   for key, worker in list(self.workers.items()):
      84 LOAD_GLOBAL(list + NULL)  94 LOAD_FAST_BORROW(self)  96 LOAD_ATTR(workers)
      116 LOAD_ATTR(items + NULL|self)  136 CALL(0)  144 CALL(1)  152 GET_ITER
 27   for key, worker in list(self.workers.items()):
      154 FOR_ITER(to 464)  158 UNPACK_SEQUENCE(2)  162 STORE_FAST_STORE_FAST(key, worker)
 28   record = self.health[key]
      164 LOAD_FAST_BORROW(self)  166 LOAD_ATTR(health)  186 LOAD_FAST_BORROW(key)
      188 BINARY_OP([])  200 STORE_FAST(record)
 29   if worker.poll() is not None:
      202 LOAD_FAST_BORROW(worker)  204 LOAD_ATTR(poll + NULL|self)  224 CALL(0)  232 POP_JUMP_IF_NONE(to 272)
      236 NOT_TAKEN
 30   record.crashed()
      238 LOAD_FAST_BORROW(record)  240 LOAD_ATTR(crashed + NULL|self)  260 CALL(0)
      268 POP_TOP  270 JUMP_FORWARD(to 434)
 31   elif key not in desired:
      272 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, desired)  274 CONTAINS_OP(not in)
      278 POP_JUMP_IF_FALSE(to 318)  282 NOT_TAKEN
 32   worker.terminate()
      284 LOAD_FAST_BORROW(worker)  286 LOAD_ATTR(terminate + NULL|self)  306 CALL(0)
      314 POP_TOP  316 JUMP_FORWARD(to 434)
 33   elif record.check(worker):
      318 LOAD_FAST_BORROW(record)  320 LOAD_ATTR(check + NULL|self)  340 LOAD_FAST_BORROW(worker)
      342 CALL(1)  350 TO_BOOL  358 POP_JUMP_IF_FALSE(to 430)  362 NOT_TAKEN
 34   worker.terminate()
      364 LOAD_FAST_BORROW(worker)  366 LOAD_ATTR(terminate + NULL|self)  386 CALL(0)
      394 POP_TOP
 35   record.crashed()
      396 LOAD_FAST_BORROW(record)  398 LOAD_ATTR(crashed + NULL|self)  418 CALL(0)
      426 POP_TOP  428 JUMP_FORWARD(to 434)
 37   continue
      430 JUMP_BACKWARD(to 154)
 38   del self.workers[key]
      434 LOAD_FAST_BORROW(self)  436 LOAD_ATTR(workers)  456 LOAD_FAST_BORROW(key)
      458 DELETE_SUBSCR  460 JUMP_BACKWARD(to 154)
 27   for key, worker in list(self.workers.items()):
      464 END_FOR  466 POP_ITER
 39   for key in self.health.keys() - desired:
      468 LOAD_FAST_BORROW(self)  470 LOAD_ATTR(health)  490 LOAD_ATTR(keys + NULL|self)
      510 CALL(0)  518 LOAD_FAST_BORROW(desired)  520 BINARY_OP(-)  532 GET_ITER
 39   for key in self.health.keys() - desired:
      534 FOR_ITER(to 570)  538 STORE_FAST(key)
 40   del self.health[key]
      540 LOAD_FAST_BORROW(self)  542 LOAD_ATTR(health)  562 LOAD_FAST_BORROW(key)
      564 DELETE_SUBSCR  566 JUMP_BACKWARD(to 534)
 39   for key in self.health.keys() - desired:
      570 END_FOR  572 POP_ITER
 41   for key in sorted(desired - self.workers.keys()):
      574 LOAD_GLOBAL(sorted + NULL)  584 LOAD_FAST_BORROW_LOAD_FAST_BORROW(desired, self)
      586 LOAD_ATTR(workers)  606 LOAD_ATTR(keys + NULL|self)  626 CALL(0)  634 BINARY_OP(-)
      646 CALL(1)  654 GET_ITER
 41   for key in sorted(desired - self.workers.keys()):
      656 FOR_ITER(to 914)  660 STORE_FAST(key)
 42   record = self.health.setdefault(key, Health())
      662 LOAD_FAST_BORROW(self)  664 LOAD_ATTR(health)  684 LOAD_ATTR(setdefault + NULL|self)
      704 LOAD_FAST_BORROW(key)  706 LOAD_GLOBAL(Health + NULL)  716 CALL(0)  724 CALL(2)
      732 STORE_FAST(record)
 43   if time.monotonic() >= record.retry_at:
      734 LOAD_GLOBAL(time)  744 LOAD_ATTR(monotonic)  764 PUSH_NULL  766 CALL(0)  774 LOAD_FAST_BORROW(record)
      776 LOAD_ATTR(retry_at)  796 COMPARE_OP(bool(>=))  800 POP_JUMP_IF_TRUE(to 810)
      804 NOT_TAKEN  806 JUMP_BACKWARD(to 656)
 44   self.workers[key] = self.launch(services[key[0]], plan[key])
      810 LOAD_FAST_BORROW(self)  812 LOAD_ATTR(launch + NULL|self)  832 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)
      834 LOAD_SMALL_INT(0)  836 BINARY_OP([])  848 BINARY_OP([])  860 LOAD_FAST_BORROW_LOAD_FAST_BORROW(plan, key)
      862 BINARY_OP([])  874 CALL(2)  882 LOAD_FAST_BORROW(self)  884 LOAD_ATTR(workers)
      904 LOAD_FAST_BORROW(key)  906 STORE_SUBSCR  910 JUMP_BACKWARD(to 656)
 41   for key in sorted(desired - self.workers.keys()):
      914 END_FOR  916 POP_ITER  918 LOAD_CONST(None)  920 RETURN_VALUE
  -   (compiler-generated)
      922 SWAP(2)  924 POP_TOP
 26   desired = {key for key, bucket in plan.items() if bucket is not None}
      926 SWAP(3)  928 STORE_FAST(bucket)  930 STORE_FAST(key)  932 RERAISE(0)
```

#### `Agent.close`

```text
 46   def close(self):
      0 RESUME(0)
 47   self.reconcile({}, {})
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(reconcile + NULL|self)  24 BUILD_MAP(0)
      26 BUILD_MAP(0)  28 CALL(2)  36 POP_TOP  38 LOAD_CONST(None)  40 RETURN_VALUE
```
