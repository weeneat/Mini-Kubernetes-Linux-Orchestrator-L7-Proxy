# 036 — Launch optional namespace workers through a reaping init process

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `ae13ada`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/036-perf-namespace-launch.md`.

- `minikube_py/isolation/launch.py` at blob `7ec3af846c714fd7003c12ac5ddb16e2958be630`
- `minikube_py/agent/node.py` at blob `da9127c9c98eda26f256df7f84a8784071ccf19d`
- `minikube_py/agent/replica.py` at blob `09283e9ee78836cfbbad764f22ae4b904a8ac163`
- `minikube_py/agent/run.py` at blob `379831d3d6007c02306b37e1f52ff5459cb758ae`

`python3 -m minikube_py.isolation.launch /usr/bin/true` requires a host permitting user maps. EACCES prevented the real exec. With only namespace entry mocked, 90 timed supervisor cycles averaged 3.50 ms. Three additional cycles left the descriptor count unchanged.

On this Linux host writing setgroups failed before UID mapping. The
namespace launcher never reached the test application. The timing below
mocks only enter and exercises the two forks, pipe, prctl, exec and waits
with /usr/bin/true. It omits namespace setup. Each iteration retains a
bounded number of processes and file descriptors. CPU and task scheduling
are combined here. No successful kernel namespace timing is available.

[Step-by-step explanation](036-explain-namespace-launch.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 10 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 10 -s 'from unittest.mock import Mock; from minikube_py.isolation import launch; launch.enter=Mock()' 'assert launch.main(["/usr/bin/true"])==0'
```

Batch times in ns were 34693090, 32818783, 34644678, 37516458, 38811375, 37515447, 33055124, 31332055, 34199006.

- Mean = 314,586,016 / 90 = **3,495,400.18 ns/op**.
- Idealized local target = fastest batch / 10 = **3,133,205.50 ns/op**.
  Gap = 362,194.68 ns/op or 11.56%.
- Practical target = third fastest batch / 10 = **3,305,512.40 ns/op**.
  Gap = 189,887.78 ns/op or 5.74%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/isolation/launch.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)
  2   import signal
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(signal)  16 STORE_NAME(signal)
  3   import sys
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(sys)  24 STORE_NAME(sys)
  5   from minikube_py.isolation.namespaces import LIBC, enter
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('LIBC', 'enter'))  30 IMPORT_NAME(minikube_py.isolation.namespaces)
      32 IMPORT_FROM(LIBC)  34 STORE_NAME(LIBC)  36 IMPORT_FROM(enter)  38 STORE_NAME(enter)
      40 POP_TOP
  7   def supervise(child):
      42 LOAD_CONST(supervise)  44 MAKE_FUNCTION  46 STORE_NAME(supervise)
 14   def main(command):
      48 LOAD_CONST(main)  50 MAKE_FUNCTION  52 STORE_NAME(main)
 38   if __name__ == "__main__":
      54 LOAD_NAME(__name__)  56 LOAD_CONST('__main__')  58 COMPARE_OP(bool(==))  62 POP_JUMP_IF_FALSE(to 130)
      66 NOT_TAKEN
 39   raise SystemExit(main(sys.argv[1:]))
      68 LOAD_NAME(SystemExit)  70 PUSH_NULL  72 LOAD_NAME(main)  74 PUSH_NULL  76 LOAD_NAME(sys)
      78 LOAD_ATTR(argv)  98 LOAD_CONST(slice(1, None, None))  100 BINARY_OP([])  112 CALL(1)
      120 CALL(1)  128 RAISE_VARARGS(1)
 38   if __name__ == "__main__":
      130 LOAD_CONST(None)  132 RETURN_VALUE
```

#### `supervise`

```text
  -   (compiler-generated)
      0 MAKE_CELL(child)
  7   def supervise(child):
      2 RESUME(0)
  8   signal.signal(signal.SIGTERM, lambda *_: os.kill(child, signal.SIGTERM))
      4 LOAD_GLOBAL(signal)  14 LOAD_ATTR(signal)  34 PUSH_NULL  36 LOAD_GLOBAL(signal)
      46 LOAD_ATTR(SIGTERM)  66 LOAD_FAST_BORROW(child)  68 BUILD_TUPLE(1)  70 LOAD_CONST(<lambda>)
      72 MAKE_FUNCTION  74 SET_FUNCTION_ATTRIBUTE(closure)  76 CALL(2)  84 POP_TOP
  9   while True:
      86 NOP
 10   pid, status = os.waitpid(-1, 0)
      88 LOAD_GLOBAL(os)  98 LOAD_ATTR(waitpid)  118 PUSH_NULL  120 LOAD_CONST(-1)  122 LOAD_SMALL_INT(0)
      124 CALL(2)  132 UNPACK_SEQUENCE(2)  136 STORE_FAST_STORE_FAST(pid, status)
 11   if pid == child:
      138 LOAD_FAST_BORROW(pid)  140 LOAD_DEREF(child)  142 COMPARE_OP(bool(==))  146 POP_JUMP_IF_TRUE(to 156)
      150 NOT_TAKEN  152 JUMP_BACKWARD(to 86)
 12   return os.waitstatus_to_exitcode(status)
      156 LOAD_GLOBAL(os)  166 LOAD_ATTR(waitstatus_to_exitcode)  186 PUSH_NULL  188 LOAD_FAST_BORROW(status)
      190 CALL(1)  198 RETURN_VALUE
```

#### `supervise.<locals>.<lambda>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
  8   signal.signal(signal.SIGTERM, lambda *_: os.kill(child, signal.SIGTERM))
      2 RESUME(0)  4 LOAD_GLOBAL(os)  14 LOAD_ATTR(kill)  34 PUSH_NULL  36 LOAD_DEREF(child)
      38 LOAD_GLOBAL(signal)  48 LOAD_ATTR(SIGTERM)  68 CALL(2)  76 RETURN_VALUE
```

#### `main`

```text
 14   def main(command):
      0 RESUME(0)
 15   enter()
      2 LOAD_GLOBAL(enter + NULL)  12 CALL(0)  20 POP_TOP
 16   reader, writer = os.pipe()
      22 LOAD_GLOBAL(os)  32 LOAD_ATTR(pipe)  52 PUSH_NULL  54 CALL(0)  62 UNPACK_SEQUENCE(2)
      66 STORE_FAST_STORE_FAST(reader, writer)
 17   init = os.fork()
      68 LOAD_GLOBAL(os)  78 LOAD_ATTR(fork)  98 PUSH_NULL  100 CALL(0)  108 STORE_FAST(init)
 18   if init:
      110 LOAD_FAST_BORROW(init)  112 TO_BOOL  120 POP_JUMP_IF_FALSE(to 240)  124 NOT_TAKEN
 19   os.close(reader)
      126 LOAD_GLOBAL(os)  136 LOAD_ATTR(close)  156 PUSH_NULL  158 LOAD_FAST_BORROW(reader)
      160 CALL(1)  168 POP_TOP
 20   code = supervise(init)
      170 LOAD_GLOBAL(supervise + NULL)  180 LOAD_FAST_BORROW(init)  182 CALL(1)  190 STORE_FAST(code)
 21   os.close(writer)
      192 LOAD_GLOBAL(os)  202 LOAD_ATTR(close)  222 PUSH_NULL  224 LOAD_FAST_BORROW(writer)
      226 CALL(1)  234 POP_TOP
 22   return code
      236 LOAD_FAST_BORROW(code)  238 RETURN_VALUE
 23   os.close(writer)
      240 LOAD_GLOBAL(os)  250 LOAD_ATTR(close)  270 PUSH_NULL  272 LOAD_FAST_BORROW(writer)
      274 CALL(1)  282 POP_TOP
 24   if LIBC.prctl(1, signal.SIGKILL, 0, 0, 0) != 0:
      284 LOAD_GLOBAL(LIBC)  294 LOAD_ATTR(prctl)  314 PUSH_NULL  316 LOAD_SMALL_INT(1)
      318 LOAD_GLOBAL(signal)  328 LOAD_ATTR(SIGKILL)  348 LOAD_SMALL_INT(0)  350 LOAD_SMALL_INT(0)
      352 LOAD_SMALL_INT(0)  354 CALL(5)  362 LOAD_SMALL_INT(0)  364 COMPARE_OP(bool(!=))
      368 POP_JUMP_IF_FALSE(to 418)  372 NOT_TAKEN
 25   os._exit(125)
      374 LOAD_GLOBAL(os)  384 LOAD_ATTR(_exit)  404 PUSH_NULL  406 LOAD_SMALL_INT(125)
      408 CALL(1)  416 POP_TOP
 26   os.set_blocking(reader, False)
      418 LOAD_GLOBAL(os)  428 LOAD_ATTR(set_blocking)  448 PUSH_NULL  450 LOAD_FAST_BORROW(reader)
      452 LOAD_CONST(False)  454 CALL(2)  462 POP_TOP
 27   try:
      464 NOP
 28   if not os.read(reader, 1):
      466 LOAD_GLOBAL(os)  476 LOAD_ATTR(read)  496 PUSH_NULL  498 LOAD_FAST_BORROW(reader)
      500 LOAD_SMALL_INT(1)  502 CALL(2)  510 TO_BOOL  518 POP_JUMP_IF_TRUE(to 568)
      522 NOT_TAKEN
 29   os._exit(125)
      524 LOAD_GLOBAL(os)  534 LOAD_ATTR(_exit)  554 PUSH_NULL  556 LOAD_SMALL_INT(125)
      558 CALL(1)  566 POP_TOP
 32   os.close(reader)
      568 LOAD_GLOBAL(os)  578 LOAD_ATTR(close)  598 PUSH_NULL  600 LOAD_FAST(reader)
      602 CALL(1)  610 POP_TOP
 33   child = os.fork()
      612 LOAD_GLOBAL(os)  622 LOAD_ATTR(fork)  642 PUSH_NULL  644 CALL(0)  652 STORE_FAST(child)
 34   if child == 0:
      654 LOAD_FAST(child)  656 LOAD_SMALL_INT(0)  658 COMPARE_OP(bool(==))  662 POP_JUMP_IF_FALSE(to 728)
      666 NOT_TAKEN
 35   os.execvp(command[0], command)
      668 LOAD_GLOBAL(os)  678 LOAD_ATTR(execvp)  698 PUSH_NULL  700 LOAD_FAST(command)
      702 LOAD_SMALL_INT(0)  704 BINARY_OP([])  716 LOAD_FAST(command)  718 CALL(2)
      726 POP_TOP
 36   os._exit(supervise(child))
      728 LOAD_GLOBAL(os)  738 LOAD_ATTR(_exit)  758 PUSH_NULL  760 LOAD_GLOBAL(supervise + NULL)
      770 LOAD_FAST(child)  772 CALL(1)  780 CALL(1)  788 POP_TOP  790 LOAD_CONST(None)
      792 RETURN_VALUE
  -   (compiler-generated)
      794 PUSH_EXC_INFO
 30   except BlockingIOError:
      796 LOAD_GLOBAL(BlockingIOError)  806 CHECK_EXC_MATCH  808 POP_JUMP_IF_FALSE(to 820)
      812 NOT_TAKEN  814 POP_TOP
 31   pass  # The outer supervisor still holds its write end.
      816 POP_EXCEPT  818 JUMP_BACKWARD_NO_INTERRUPT(to 568)
 30   except BlockingIOError:
      820 RERAISE(0)
  -   (compiler-generated)
      822 COPY(3)  824 POP_EXCEPT  826 RERAISE(1)
```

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
  9   def __init__(self, root=None, namespaces=False):
      20 LOAD_CONST((None, False))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION  26 SET_FUNCTION_ATTRIBUTE(defaults)
      28 STORE_NAME(__init__)
 18   def launch(self, spec, bucket):
      30 LOAD_CONST(launch)  32 MAKE_FUNCTION  34 STORE_NAME(launch)
 29   def reconcile(self, services, plan):
      36 LOAD_CONST(reconcile)  38 MAKE_FUNCTION  40 STORE_NAME(reconcile)
 52   def roll(self, services, plan):
      42 LOAD_CONST(roll)  44 MAKE_FUNCTION  46 STORE_NAME(roll)
 79   def retire(self, name, worker):
      48 LOAD_CONST(retire)  50 MAKE_FUNCTION  52 STORE_NAME(retire)
 82   def drain(self, traffic):
      54 LOAD_CONST(drain)  56 MAKE_FUNCTION  58 STORE_NAME(drain)
 92   def close(self):
      60 LOAD_CONST(close)  62 MAKE_FUNCTION  64 STORE_NAME(close)  66 LOAD_CONST(('candidate', 'health', 'namespaces', 'retiring', 'roll_health', 'root', 'workers'))
      68 STORE_NAME(__static_attributes__)  70 LOAD_FAST_BORROW(__classdict__)  72 STORE_NAME(__classdictcell__)
      74 LOAD_CONST(None)  76 RETURN_VALUE
```

#### `Agent.__init__`

```text
  9   def __init__(self, root=None, namespaces=False):
      0 RESUME(0)
 10   self.namespaces = namespaces
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(namespaces, self)  4 STORE_ATTR(namespaces)
 11   self.root = root
      14 LOAD_FAST_BORROW_LOAD_FAST_BORROW(root, self)  16 STORE_ATTR(root)
 12   self.workers = {}
      26 BUILD_MAP(0)  28 LOAD_FAST_BORROW(self)  30 STORE_ATTR(workers)
 13   self.health = {}
      40 BUILD_MAP(0)  42 LOAD_FAST_BORROW(self)  44 STORE_ATTR(health)
 14   self.retiring = {}
      54 BUILD_MAP(0)  56 LOAD_FAST_BORROW(self)  58 STORE_ATTR(retiring)
 15   self.candidate = None
      68 LOAD_CONST(None)  70 LOAD_FAST_BORROW(self)  72 STORE_ATTR(candidate)
 16   self.roll_health = Health()
      82 LOAD_GLOBAL(Health + NULL)  92 CALL(0)  100 LOAD_FAST_BORROW(self)  102 STORE_ATTR(roll_health)
      112 LOAD_CONST(None)  114 RETURN_VALUE
```

#### `Agent.launch`

```text
 18   def launch(self, spec, bucket):
      0 RESUME(0)
 19   group = None
      2 LOAD_CONST(None)  4 STORE_FAST(group)
 20   if self.root:
      6 LOAD_FAST_BORROW(self)  8 LOAD_ATTR(root)  28 TO_BOOL  36 POP_JUMP_IF_FALSE(to 118)
      40 NOT_TAKEN
 21   group = create(self.root, spec["cpu_pct"], spec["mem_mb"], 32)
      42 LOAD_GLOBAL(create + NULL)  52 LOAD_FAST_BORROW(self)  54 LOAD_ATTR(root)
      74 LOAD_FAST_BORROW(spec)  76 LOAD_CONST('cpu_pct')  78 BINARY_OP([])  90 LOAD_FAST_BORROW(spec)
      92 LOAD_CONST('mem_mb')  94 BINARY_OP([])  106 LOAD_SMALL_INT(32)  108 CALL(4)
      116 STORE_FAST(group)
 22   try:
      118 NOP
 23   return Replica(spec, bucket, group, self.namespaces)
      120 LOAD_GLOBAL(Replica + NULL)  130 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, bucket)
      132 LOAD_FAST_BORROW_LOAD_FAST_BORROW(group, self)  134 LOAD_ATTR(namespaces)
      154 CALL(4)  162 RETURN_VALUE
  -   (compiler-generated)
      164 PUSH_EXC_INFO
 24   except OSError:
      166 LOAD_GLOBAL(OSError)  176 CHECK_EXC_MATCH  178 POP_JUMP_IF_FALSE(to 236)
      182 NOT_TAKEN  184 POP_TOP
 25   if group:
      186 LOAD_FAST(group)  188 TO_BOOL  196 POP_JUMP_IF_FALSE(to 234)  200 NOT_TAKEN
 26   group.rmdir()
      202 LOAD_FAST(group)  204 LOAD_ATTR(rmdir + NULL|self)  224 CALL(0)  232 POP_TOP
 27   raise
      234 RAISE_VARARGS(0)
 24   except OSError:
      236 RERAISE(0)
  -   (compiler-generated)
      238 COPY(3)  240 POP_EXCEPT  242 RERAISE(1)
```

#### `Agent.reconcile`

```text
 29   def reconcile(self, services, plan):
      0 RESUME(0)
 30   desired = {key for key, bucket in plan.items() if bucket is not None}
      2 LOAD_FAST_BORROW(plan)  4 LOAD_ATTR(items + NULL|self)  24 CALL(0)  32 GET_ITER
      34 LOAD_FAST_AND_CLEAR(key)  36 LOAD_FAST_AND_CLEAR(bucket)  38 SWAP(3)  40 BUILD_SET(0)
      42 SWAP(2)
 30   desired = {key for key, bucket in plan.items() if bucket is not None}
      44 FOR_ITER(to 74)  48 UNPACK_SEQUENCE(2)  52 STORE_FAST_STORE_FAST(key, bucket)
      54 LOAD_FAST_BORROW(bucket)  56 POP_JUMP_IF_NOT_NONE(to 66)  60 NOT_TAKEN  62 JUMP_BACKWARD(to 44)
 30   desired = {key for key, bucket in plan.items() if bucket is not None}
      66 LOAD_FAST_BORROW(key)  68 SET_ADD(2)  70 JUMP_BACKWARD(to 44)
 30   desired = {key for key, bucket in plan.items() if bucket is not None}
      74 END_FOR  76 POP_ITER  78 STORE_FAST(desired)  80 STORE_FAST(key)  82 STORE_FAST(bucket)
 31   for key, worker in list(self.workers.items()):
      84 LOAD_GLOBAL(list + NULL)  94 LOAD_FAST_BORROW(self)  96 LOAD_ATTR(workers)
      116 LOAD_ATTR(items + NULL|self)  136 CALL(0)  144 CALL(1)  152 GET_ITER
 31   for key, worker in list(self.workers.items()):
      154 FOR_ITER(to 482)  158 UNPACK_SEQUENCE(2)  162 STORE_FAST_STORE_FAST(key, worker)
 32   record = self.health[key]
      164 LOAD_FAST_BORROW(self)  166 LOAD_ATTR(health)  186 LOAD_FAST_BORROW(key)
      188 BINARY_OP([])  200 STORE_FAST(record)
 33   if worker.poll() is not None:
      202 LOAD_FAST_BORROW(worker)  204 LOAD_ATTR(poll + NULL|self)  224 CALL(0)  232 POP_JUMP_IF_NONE(to 272)
      236 NOT_TAKEN
 34   record.crashed()
      238 LOAD_FAST_BORROW(record)  240 LOAD_ATTR(crashed + NULL|self)  260 CALL(0)
      268 POP_TOP  270 JUMP_FORWARD(to 452)
 35   elif key not in desired:
      272 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, desired)  274 CONTAINS_OP(not in)
      278 POP_JUMP_IF_FALSE(to 336)  282 NOT_TAKEN
 36   self.retire(key[0], worker)
      284 LOAD_FAST_BORROW(self)  286 LOAD_ATTR(retire + NULL|self)  306 LOAD_FAST_BORROW(key)
      308 LOAD_SMALL_INT(0)  310 BINARY_OP([])  322 LOAD_FAST_BORROW(worker)  324 CALL(2)
      332 POP_TOP  334 JUMP_FORWARD(to 452)
 37   elif record.check(worker):
      336 LOAD_FAST_BORROW(record)  338 LOAD_ATTR(check + NULL|self)  358 LOAD_FAST_BORROW(worker)
      360 CALL(1)  368 TO_BOOL  376 POP_JUMP_IF_FALSE(to 448)  380 NOT_TAKEN
 38   worker.terminate()
      382 LOAD_FAST_BORROW(worker)  384 LOAD_ATTR(terminate + NULL|self)  404 CALL(0)
      412 POP_TOP
 39   record.crashed()
      414 LOAD_FAST_BORROW(record)  416 LOAD_ATTR(crashed + NULL|self)  436 CALL(0)
      444 POP_TOP  446 JUMP_FORWARD(to 452)
 41   continue
      448 JUMP_BACKWARD(to 154)
 42   del self.workers[key]
      452 LOAD_FAST_BORROW(self)  454 LOAD_ATTR(workers)  474 LOAD_FAST_BORROW(key)
      476 DELETE_SUBSCR  478 JUMP_BACKWARD(to 154)
 31   for key, worker in list(self.workers.items()):
      482 END_FOR  484 POP_ITER
 43   for key in self.health.keys() - desired:
      486 LOAD_FAST_BORROW(self)  488 LOAD_ATTR(health)  508 LOAD_ATTR(keys + NULL|self)
      528 CALL(0)  536 LOAD_FAST_BORROW(desired)  538 BINARY_OP(-)  550 GET_ITER
 43   for key in self.health.keys() - desired:
      552 FOR_ITER(to 588)  556 STORE_FAST(key)
 44   del self.health[key]
      558 LOAD_FAST_BORROW(self)  560 LOAD_ATTR(health)  580 LOAD_FAST_BORROW(key)
      582 DELETE_SUBSCR  584 JUMP_BACKWARD(to 552)
 43   for key in self.health.keys() - desired:
      588 END_FOR  590 POP_ITER
 45   for key in sorted(desired - self.workers.keys()):
      592 LOAD_GLOBAL(sorted + NULL)  602 LOAD_FAST_BORROW_LOAD_FAST_BORROW(desired, self)
      604 LOAD_ATTR(workers)  624 LOAD_ATTR(keys + NULL|self)  644 CALL(0)  652 BINARY_OP(-)
      664 CALL(1)  672 GET_ITER
 45   for key in sorted(desired - self.workers.keys()):
      674 FOR_ITER(to 932)  678 STORE_FAST(key)
 46   record = self.health.setdefault(key, Health())
      680 LOAD_FAST_BORROW(self)  682 LOAD_ATTR(health)  702 LOAD_ATTR(setdefault + NULL|self)
      722 LOAD_FAST_BORROW(key)  724 LOAD_GLOBAL(Health + NULL)  734 CALL(0)  742 CALL(2)
      750 STORE_FAST(record)
 47   if time.monotonic() >= record.retry_at:
      752 LOAD_GLOBAL(time)  762 LOAD_ATTR(monotonic)  782 PUSH_NULL  784 CALL(0)  792 LOAD_FAST_BORROW(record)
      794 LOAD_ATTR(retry_at)  814 COMPARE_OP(bool(>=))  818 POP_JUMP_IF_TRUE(to 828)
      822 NOT_TAKEN  824 JUMP_BACKWARD(to 674)
 48   self.workers[key] = self.launch(services[key[0]], plan[key])
      828 LOAD_FAST_BORROW(self)  830 LOAD_ATTR(launch + NULL|self)  850 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)
      852 LOAD_SMALL_INT(0)  854 BINARY_OP([])  866 BINARY_OP([])  878 LOAD_FAST_BORROW_LOAD_FAST_BORROW(plan, key)
      880 BINARY_OP([])  892 CALL(2)  900 LOAD_FAST_BORROW(self)  902 LOAD_ATTR(workers)
      922 LOAD_FAST_BORROW(key)  924 STORE_SUBSCR  928 JUMP_BACKWARD(to 674)
 45   for key in sorted(desired - self.workers.keys()):
      932 END_FOR  934 POP_ITER
 50   self.roll(services, plan)
      936 LOAD_FAST_BORROW(self)  938 LOAD_ATTR(roll + NULL|self)  958 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      960 CALL(2)  968 POP_TOP  970 LOAD_CONST(None)  972 RETURN_VALUE
  -   (compiler-generated)
      974 SWAP(2)  976 POP_TOP
 30   desired = {key for key, bucket in plan.items() if bucket is not None}
      978 SWAP(3)  980 STORE_FAST(bucket)  982 STORE_FAST(key)  984 RERAISE(0)
```

#### `Agent.roll`

```text
 52   def roll(self, services, plan):
      0 RESUME(0)
 53   if self.candidate:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(candidate)  24 TO_BOOL  32 EXTENDED_ARG(1)
      34 POP_JUMP_IF_FALSE(to 768)  38 NOT_TAKEN
 54   key, new = self.candidate
      40 LOAD_FAST_BORROW(self)  42 LOAD_ATTR(candidate)  62 UNPACK_SEQUENCE(2)  66 STORE_FAST_STORE_FAST(key, new)
 55   if new.poll() is not None:
      68 LOAD_FAST_BORROW(new)  70 LOAD_ATTR(poll + NULL|self)  90 CALL(0)  98 POP_JUMP_IF_NONE(to 160)
      102 NOT_TAKEN
 56   self.roll_health.crashed()
      104 LOAD_FAST_BORROW(self)  106 LOAD_ATTR(roll_health)  126 LOAD_ATTR(crashed + NULL|self)
      146 CALL(0)  154 POP_TOP  156 EXTENDED_ARG(1)  158 JUMP_FORWARD(to 754)
 57   elif key not in self.workers or new.spec != services[key[0]]:
      160 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, self)  162 LOAD_ATTR(workers)  182 CONTAINS_OP(not in)
      186 POP_JUMP_IF_TRUE(to 252)  190 NOT_TAKEN  192 LOAD_FAST_BORROW(new)  194 LOAD_ATTR(spec)
      214 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)  216 LOAD_SMALL_INT(0)
      218 BINARY_OP([])  230 BINARY_OP([])  242 COMPARE_OP(bool(!=))  246 POP_JUMP_IF_FALSE(to 286)
      250 NOT_TAKEN
 58   new.terminate()
      252 LOAD_FAST_BORROW(new)  254 LOAD_ATTR(terminate + NULL|self)  274 CALL(0)
      282 POP_TOP  284 JUMP_FORWARD(to 754)
 59   elif self.roll_health.check(new) or time.monotonic() - new.started > 15:
      286 LOAD_FAST_BORROW(self)  288 LOAD_ATTR(roll_health)  308 LOAD_ATTR(check + NULL|self)
      328 LOAD_FAST_BORROW(new)  330 CALL(1)  338 TO_BOOL  346 POP_JUMP_IF_TRUE(to 438)
      350 NOT_TAKEN  352 LOAD_GLOBAL(time)  362 LOAD_ATTR(monotonic)  382 PUSH_NULL
      384 CALL(0)  392 LOAD_FAST_BORROW(new)  394 LOAD_ATTR(started)  414 BINARY_OP(-)
      426 LOAD_SMALL_INT(15)  428 COMPARE_OP(bool(>))  432 POP_JUMP_IF_FALSE(to 524)
      436 NOT_TAKEN
 60   new.terminate()
      438 LOAD_FAST_BORROW(new)  440 LOAD_ATTR(terminate + NULL|self)  460 CALL(0)
      468 POP_TOP
 61   self.roll_health.crashed()
      470 LOAD_FAST_BORROW(self)  472 LOAD_ATTR(roll_health)  492 LOAD_ATTR(crashed + NULL|self)
      512 CALL(0)  520 POP_TOP  522 JUMP_FORWARD(to 754)
 62   elif new.ready:
      524 LOAD_FAST_BORROW(new)  526 LOAD_ATTR(ready)  546 TO_BOOL  554 POP_JUMP_IF_FALSE(to 750)
      558 NOT_TAKEN
 63   self.retire(key[0], self.workers[key])
      560 LOAD_FAST_BORROW(self)  562 LOAD_ATTR(retire + NULL|self)  582 LOAD_FAST_BORROW(key)
      584 LOAD_SMALL_INT(0)  586 BINARY_OP([])  598 LOAD_FAST_BORROW(self)  600 LOAD_ATTR(workers)
      620 LOAD_FAST_BORROW(key)  622 BINARY_OP([])  634 CALL(2)  642 POP_TOP
 64   self.workers[key] = new
      644 LOAD_FAST_BORROW_LOAD_FAST_BORROW(new, self)  646 LOAD_ATTR(workers)  666 LOAD_FAST_BORROW(key)
      668 STORE_SUBSCR
 65   self.health[key] = Health()
      672 LOAD_GLOBAL(Health + NULL)  682 CALL(0)  690 LOAD_FAST_BORROW(self)  692 LOAD_ATTR(health)
      712 LOAD_FAST_BORROW(key)  714 STORE_SUBSCR
 66   self.roll_health = Health()
      718 LOAD_GLOBAL(Health + NULL)  728 CALL(0)  736 LOAD_FAST_BORROW(self)  738 STORE_ATTR(roll_health)
      748 JUMP_FORWARD(to 754)
 68   return
      750 LOAD_CONST(None)  752 RETURN_VALUE
 69   self.candidate = None
      754 LOAD_CONST(None)  756 LOAD_FAST_BORROW(self)  758 STORE_ATTR(candidate)
 70   if self.retiring or time.monotonic() < self.roll_health.retry_at:
      768 LOAD_FAST_BORROW(self)  770 LOAD_ATTR(retiring)  790 TO_BOOL  798 POP_JUMP_IF_TRUE(to 896)
      802 NOT_TAKEN  804 LOAD_GLOBAL(time)  814 LOAD_ATTR(monotonic)  834 PUSH_NULL
      836 CALL(0)  844 LOAD_FAST_BORROW(self)  846 LOAD_ATTR(roll_health)  866 LOAD_ATTR(retry_at)
      886 COMPARE_OP(bool(<))  890 POP_JUMP_IF_FALSE(to 900)  894 NOT_TAKEN
 71   return
      896 LOAD_CONST(None)  898 RETURN_VALUE
 72   for key, current in self.workers.items():
      900 LOAD_FAST_BORROW(self)  902 LOAD_ATTR(workers)  922 LOAD_ATTR(items + NULL|self)
      942 CALL(0)  950 GET_ITER
 72   for key, current in self.workers.items():
      952 FOR_ITER(to 1176)  956 UNPACK_SEQUENCE(2)  960 STORE_FAST_STORE_FAST(key, current)
 73   spec = services[key[0]]
      962 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)  964 LOAD_SMALL_INT(0)
      966 BINARY_OP([])  978 BINARY_OP([])  990 STORE_FAST(spec)
 74   current.bucket = plan[key]
      992 LOAD_FAST_BORROW_LOAD_FAST_BORROW(plan, key)  994 BINARY_OP([])  1006 LOAD_FAST_BORROW(current)
      1008 STORE_ATTR(bucket)
 75   if current.spec != dict(spec, replicas=current.spec["replicas"]):
      1018 LOAD_FAST_BORROW(current)  1020 LOAD_ATTR(spec)  1040 LOAD_GLOBAL(dict + NULL)
      1050 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, current)  1052 LOAD_ATTR(spec)
      1072 LOAD_CONST('replicas')  1074 BINARY_OP([])  1086 LOAD_CONST(('replicas',))
      1088 CALL_KW(2)  1096 COMPARE_OP(bool(!=))  1100 POP_JUMP_IF_TRUE(to 1110)  1104 NOT_TAKEN
      1106 JUMP_BACKWARD(to 952)
 76   self.candidate = key, self.launch(spec, plan[key])
      1110 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, self)  1112 LOAD_ATTR(launch + NULL|self)
      1132 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, plan)  1134 LOAD_FAST_BORROW(key)
      1136 BINARY_OP([])  1148 CALL(2)  1156 BUILD_TUPLE(2)  1158 LOAD_FAST_BORROW(self)
      1160 STORE_ATTR(candidate)
 77   return
      1170 POP_TOP  1172 LOAD_CONST(None)  1174 RETURN_VALUE
 72   for key, current in self.workers.items():
      1176 END_FOR  1178 POP_ITER  1180 LOAD_CONST(None)  1182 RETURN_VALUE
```

#### `Agent.retire`

```text
 79   def retire(self, name, worker):
      0 RESUME(0)
 80   self.retiring[worker.pid] = (name, worker, time.monotonic())
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(name, worker)  4 LOAD_GLOBAL(time)  14 LOAD_ATTR(monotonic)
      34 PUSH_NULL  36 CALL(0)  44 BUILD_TUPLE(3)  46 LOAD_FAST_BORROW(self)  48 LOAD_ATTR(retiring)
      68 LOAD_FAST_BORROW(worker)  70 LOAD_ATTR(pid)  90 STORE_SUBSCR  94 LOAD_CONST(None)
      96 RETURN_VALUE
```

#### `Agent.drain`

```text
 82   def drain(self, traffic):
      0 RESUME(0)
 83   for pid, (name, worker, since) in list(self.retiring.items()):
      2 LOAD_GLOBAL(list + NULL)  12 LOAD_FAST_BORROW(self)  14 LOAD_ATTR(retiring)
      34 LOAD_ATTR(items + NULL|self)  54 CALL(0)  62 CALL(1)  70 GET_ITER
 83   for pid, (name, worker, since) in list(self.retiring.items()):
      72 FOR_ITER(to 444)  76 UNPACK_SEQUENCE(2)  80 STORE_FAST(pid)  82 UNPACK_SEQUENCE(3)
      86 STORE_FAST_STORE_FAST(name, worker)  88 STORE_FAST(since)
 84   seen, held = traffic.get(name, (0, []))
      90 LOAD_FAST_BORROW(traffic)  92 LOAD_ATTR(get + NULL|self)  112 LOAD_FAST_BORROW(name)
      114 LOAD_SMALL_INT(0)  116 BUILD_LIST(0)  118 BUILD_TUPLE(2)  120 CALL(2)  128 UNPACK_SEQUENCE(2)
      132 STORE_FAST_STORE_FAST(seen, held)
 85   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      134 LOAD_FAST_LOAD_FAST(since, seen)  136 SWAP(2)  138 COPY(2)  140 COMPARE_OP(<=)
      144 COPY(1)  146 TO_BOOL  154 POP_JUMP_IF_FALSE(to 208)  158 NOT_TAKEN  160 POP_TOP
      162 LOAD_GLOBAL(time)  172 LOAD_ATTR(monotonic)  192 PUSH_NULL  194 CALL(0)  202 COMPARE_OP(<=)
      206 JUMP_FORWARD(to 212)
 85   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      208 SWAP(2)  210 POP_TOP
 85   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      212 COPY(1)  214 TO_BOOL  222 POP_JUMP_IF_FALSE(to 258)  226 NOT_TAKEN  228 POP_TOP
      230 LOAD_FAST_BORROW(worker)  232 LOAD_ATTR(port)  252 LOAD_FAST_BORROW(held)
      254 CONTAINS_OP(not in)
 85   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      258 STORE_FAST(acknowledged)
 86   if worker.poll() is None:
      260 LOAD_FAST_BORROW(worker)  262 LOAD_ATTR(poll + NULL|self)  282 CALL(0)  290 POP_JUMP_IF_NOT_NONE(to 414)
      294 NOT_TAKEN
 87   if not acknowledged and time.monotonic() - since < 9:
      296 LOAD_FAST_BORROW(acknowledged)  298 TO_BOOL  306 POP_JUMP_IF_TRUE(to 382)
      310 NOT_TAKEN  312 LOAD_GLOBAL(time)  322 LOAD_ATTR(monotonic)  342 PUSH_NULL
      344 CALL(0)  352 LOAD_FAST_BORROW(since)  354 BINARY_OP(-)  366 LOAD_SMALL_INT(9)
      368 COMPARE_OP(bool(<))  372 POP_JUMP_IF_FALSE(to 382)  376 NOT_TAKEN
 88   continue
      378 JUMP_BACKWARD(to 72)
 89   worker.terminate()
      382 LOAD_FAST_BORROW(worker)  384 LOAD_ATTR(terminate + NULL|self)  404 CALL(0)
      412 POP_TOP
 90   del self.retiring[pid]
      414 LOAD_FAST_BORROW(self)  416 LOAD_ATTR(retiring)  436 LOAD_FAST_BORROW(pid)
      438 DELETE_SUBSCR  440 JUMP_BACKWARD(to 72)
 83   for pid, (name, worker, since) in list(self.retiring.items()):
      444 END_FOR  446 POP_ITER  448 LOAD_CONST(None)  450 RETURN_VALUE
```

#### `Agent.close`

```text
 92   def close(self):
      0 RESUME(0)
 93   self.reconcile({}, {})
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(reconcile + NULL|self)  24 BUILD_MAP(0)
      26 BUILD_MAP(0)  28 CALL(2)  36 POP_TOP
 94   for _, worker, _ in self.retiring.values():
      38 LOAD_FAST_BORROW(self)  40 LOAD_ATTR(retiring)  60 LOAD_ATTR(values + NULL|self)
      80 CALL(0)  88 GET_ITER
 94   for _, worker, _ in self.retiring.values():
      90 FOR_ITER(to 138)  94 UNPACK_SEQUENCE(3)  98 STORE_FAST_STORE_FAST(_, worker)
      100 STORE_FAST(_)
 95   worker.terminate()
      102 LOAD_FAST_BORROW(worker)  104 LOAD_ATTR(terminate + NULL|self)  124 CALL(0)
      132 POP_TOP  134 JUMP_BACKWARD(to 90)
 94   for _, worker, _ in self.retiring.values():
      138 END_FOR  140 POP_ITER
 96   self.retiring.clear()
      142 LOAD_FAST_BORROW(self)  144 LOAD_ATTR(retiring)  164 LOAD_ATTR(clear + NULL|self)
      184 CALL(0)  192 POP_TOP  194 LOAD_CONST(None)  196 RETURN_VALUE
```

### `minikube_py/agent/replica.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import sys
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(sys)  8 STORE_NAME(sys)
  2   import os
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(os)  16 STORE_NAME(os)
  3   import time
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(time)  24 STORE_NAME(time)
  5   from minikube_py.agent.process import spawn, stop
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('spawn', 'stop'))  30 IMPORT_NAME(minikube_py.agent.process)
      32 IMPORT_FROM(spawn)  34 STORE_NAME(spawn)  36 IMPORT_FROM(stop)  38 STORE_NAME(stop)
      40 POP_TOP
  8   class Replica:
      42 LOAD_BUILD_CLASS  44 PUSH_NULL  46 LOAD_CONST(Replica)  48 MAKE_FUNCTION  50 LOAD_CONST('Replica')
      52 CALL(2)  60 STORE_NAME(Replica)  62 LOAD_CONST(None)  64 RETURN_VALUE
```

#### `Replica`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  8   class Replica:
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Replica')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(8)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  9   def __init__(self, spec, bucket, group=None, namespaces=False):
      20 LOAD_CONST((None, False))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION  26 SET_FUNCTION_ATTRIBUTE(defaults)
      28 STORE_NAME(__init__)
 23   def drain(self):
      30 LOAD_CONST(drain)  32 MAKE_FUNCTION  34 STORE_NAME(drain)
 33   def poll(self):
      36 LOAD_CONST(poll)  38 MAKE_FUNCTION  40 STORE_NAME(poll)
 41   def terminate(self):
      42 LOAD_CONST(terminate)  44 MAKE_FUNCTION  46 STORE_NAME(terminate)
 46   def release(self):
      48 LOAD_CONST(release)  50 MAKE_FUNCTION  52 STORE_NAME(release)  54 LOAD_CONST(('bucket', 'group', 'log', 'output', 'pid', 'port', 'ready', 'spec', 'started'))
      56 STORE_NAME(__static_attributes__)  58 LOAD_FAST_BORROW(__classdict__)  60 STORE_NAME(__classdictcell__)
      62 LOAD_CONST(None)  64 RETURN_VALUE
```

#### `Replica.__init__`

```text
  9   def __init__(self, spec, bucket, group=None, namespaces=False):
      0 RESUME(0)
 10   self.spec = spec
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, self)  4 STORE_ATTR(spec)
 11   self.bucket = bucket
      14 LOAD_FAST_BORROW_LOAD_FAST_BORROW(bucket, self)  16 STORE_ATTR(bucket)
 12   self.group = group
      26 LOAD_FAST_BORROW_LOAD_FAST_BORROW(group, self)  28 STORE_ATTR(group)
 13   self.started = time.monotonic()
      38 LOAD_GLOBAL(time)  48 LOAD_ATTR(monotonic)  68 PUSH_NULL  70 CALL(0)  78 LOAD_FAST_BORROW(self)
      80 STORE_ATTR(started)
 14   self.ready = False
      90 LOAD_CONST(False)  92 LOAD_FAST_BORROW(self)  94 STORE_ATTR(ready)
 15   self.port = None
      104 LOAD_CONST(None)  106 LOAD_FAST_BORROW(self)  108 STORE_ATTR(port)
 16   self.log = bytearray()
      118 LOAD_GLOBAL(bytearray + NULL)  128 CALL(0)  136 LOAD_FAST_BORROW(self)  138 STORE_ATTR(log)
 17   command = spec["command"]
      148 LOAD_FAST_BORROW(spec)  150 LOAD_CONST('command')  152 BINARY_OP([])  164 STORE_FAST(command)
 18   if namespaces:
      166 LOAD_FAST_BORROW(namespaces)  168 TO_BOOL  176 POP_JUMP_IF_FALSE(to 224)
      180 NOT_TAKEN
 19   command = [sys.executable, "-m", "minikube_py.isolation.launch", *command]
      182 LOAD_GLOBAL(sys)  192 LOAD_ATTR(executable)  212 LOAD_CONST('-m')  214 LOAD_CONST('minikube_py.isolation.launch')
      216 BUILD_LIST(3)  218 LOAD_FAST_BORROW(command)  220 LIST_EXTEND(1)  222 STORE_FAST(command)
 20   self.pid, self.output = spawn(command, group, merge_stderr=True)
      224 LOAD_GLOBAL(spawn + NULL)  234 LOAD_FAST_BORROW_LOAD_FAST_BORROW(command, group)
      236 LOAD_CONST(True)  238 LOAD_CONST(('merge_stderr',))  240 CALL_KW(3)  248 UNPACK_SEQUENCE(2)
      252 LOAD_FAST_BORROW(self)  254 STORE_ATTR(pid)  264 LOAD_FAST_BORROW(self)
      266 STORE_ATTR(output)
 21   os.set_blocking(self.output.fileno(), False)
      276 LOAD_GLOBAL(os)  286 LOAD_ATTR(set_blocking)  306 PUSH_NULL  308 LOAD_FAST_BORROW(self)
      310 LOAD_ATTR(output)  330 LOAD_ATTR(fileno + NULL|self)  350 CALL(0)  358 LOAD_CONST(False)
      360 CALL(2)  368 POP_TOP  370 LOAD_CONST(None)  372 RETURN_VALUE
```

#### `Replica.drain`

```text
 23   def drain(self):
      0 RESUME(0)
 24   data = self.output.read1(65536)
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(output)  24 LOAD_ATTR(read1 + NULL|self)
      44 LOAD_CONST(65536)  46 CALL(1)  54 STORE_FAST(data)
 25   if data:
      56 LOAD_FAST_BORROW(data)  58 TO_BOOL  66 POP_JUMP_IF_FALSE(to 452)  70 NOT_TAKEN
 26   self.log.extend(data)
      72 LOAD_FAST_BORROW(self)  74 LOAD_ATTR(log)  94 LOAD_ATTR(extend + NULL|self)
      114 LOAD_FAST_BORROW(data)  116 CALL(1)  124 POP_TOP
 27   if self.port is None and b"\n" in self.log:
      126 LOAD_FAST_BORROW(self)  128 LOAD_ATTR(port)  148 POP_JUMP_IF_NOT_NONE(to 418)
      152 NOT_TAKEN  154 LOAD_CONST(b'\n')  156 LOAD_FAST_BORROW(self)  158 LOAD_ATTR(log)
      178 CONTAINS_OP(in)  182 POP_JUMP_IF_FALSE(to 418)  186 NOT_TAKEN
 28   line = self.log.partition(b"\n")[0]
      188 LOAD_FAST_BORROW(self)  190 LOAD_ATTR(log)  210 LOAD_ATTR(partition + NULL|self)
      230 LOAD_CONST(b'\n')  232 CALL(1)  240 LOAD_SMALL_INT(0)  242 BINARY_OP([])  254 STORE_FAST(line)
 29   if len(line) <= 5 and line.isdigit() and 0 < int(line) <= 65535:
      256 LOAD_GLOBAL(len + NULL)  266 LOAD_FAST_BORROW(line)  268 CALL(1)  276 LOAD_SMALL_INT(5)
      278 COMPARE_OP(bool(<=))  282 POP_JUMP_IF_FALSE(to 418)  286 NOT_TAKEN  288 LOAD_FAST_BORROW(line)
      290 LOAD_ATTR(isdigit + NULL|self)  310 CALL(0)  318 TO_BOOL  326 POP_JUMP_IF_FALSE(to 418)
      330 NOT_TAKEN  332 LOAD_SMALL_INT(0)  334 LOAD_GLOBAL(int + NULL)  344 LOAD_FAST_BORROW(line)
      346 CALL(1)  354 SWAP(2)  356 COPY(2)  358 COMPARE_OP(bool(<))  362 POP_JUMP_IF_FALSE(to 382)
      366 NOT_TAKEN  368 LOAD_CONST(65535)  370 COMPARE_OP(bool(<=))  374 POP_JUMP_IF_FALSE(to 418)
      378 NOT_TAKEN  380 JUMP_FORWARD(to 386)
 29   if len(line) <= 5 and line.isdigit() and 0 < int(line) <= 65535:
      382 POP_TOP  384 JUMP_FORWARD(to 418)
 30   self.port = int(line)
      386 LOAD_GLOBAL(int + NULL)  396 LOAD_FAST_BORROW(line)  398 CALL(1)  406 LOAD_FAST_BORROW(self)
      408 STORE_ATTR(port)
 31   del self.log[:-65536]
      418 LOAD_FAST_BORROW(self)  420 LOAD_ATTR(log)  440 LOAD_CONST(None)  442 LOAD_CONST(-65536)
      444 BUILD_SLICE(2)  446 DELETE_SUBSCR  448 LOAD_CONST(None)  450 RETURN_VALUE
 25   if data:
      452 LOAD_CONST(None)  454 RETURN_VALUE
```

#### `Replica.poll`

```text
 33   def poll(self):
      0 RESUME(0)
 34   self.drain()
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(drain + NULL|self)  24 CALL(0)  32 POP_TOP
 35   pid, status = os.waitpid(self.pid, os.WNOHANG)
      34 LOAD_GLOBAL(os)  44 LOAD_ATTR(waitpid)  64 PUSH_NULL  66 LOAD_FAST_BORROW(self)
      68 LOAD_ATTR(pid)  88 LOAD_GLOBAL(os)  98 LOAD_ATTR(WNOHANG)  118 CALL(2)  126 UNPACK_SEQUENCE(2)
      130 STORE_FAST_STORE_FAST(pid, status)
 36   if pid:
      132 LOAD_FAST_BORROW(pid)  134 TO_BOOL  142 POP_JUMP_IF_FALSE(to 256)  146 NOT_TAKEN
 37   self.drain()
      148 LOAD_FAST_BORROW(self)  150 LOAD_ATTR(drain + NULL|self)  170 CALL(0)  178 POP_TOP
 38   self.release()
      180 LOAD_FAST_BORROW(self)  182 LOAD_ATTR(release + NULL|self)  202 CALL(0)
      210 POP_TOP
 39   return os.waitstatus_to_exitcode(status)
      212 LOAD_GLOBAL(os)  222 LOAD_ATTR(waitstatus_to_exitcode)  242 PUSH_NULL  244 LOAD_FAST_BORROW(status)
      246 CALL(1)  254 RETURN_VALUE
 36   if pid:
      256 LOAD_CONST(None)  258 RETURN_VALUE
```

#### `Replica.terminate`

```text
 41   def terminate(self):
      0 RESUME(0)
 42   code = stop(self.pid)
      2 LOAD_GLOBAL(stop + NULL)  12 LOAD_FAST_BORROW(self)  14 LOAD_ATTR(pid)  34 CALL(1)
      42 STORE_FAST(code)
 43   self.release()
      44 LOAD_FAST_BORROW(self)  46 LOAD_ATTR(release + NULL|self)  66 CALL(0)  74 POP_TOP
 44   return code
      76 LOAD_FAST_BORROW(code)  78 RETURN_VALUE
```

#### `Replica.release`

```text
 46   def release(self):
      0 RESUME(0)
 47   self.output.close()
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(output)  24 LOAD_ATTR(close + NULL|self)
      44 CALL(0)  52 POP_TOP
 48   if self.group:
      54 LOAD_FAST_BORROW(self)  56 LOAD_ATTR(group)  76 TO_BOOL  84 POP_JUMP_IF_FALSE(to 146)
      88 NOT_TAKEN
 49   self.group.rmdir()
      90 LOAD_FAST_BORROW(self)  92 LOAD_ATTR(group)  112 LOAD_ATTR(rmdir + NULL|self)
      132 CALL(0)  140 POP_TOP  142 LOAD_CONST(None)  144 RETURN_VALUE
 48   if self.group:
      146 LOAD_CONST(None)  148 RETURN_VALUE
```

### `minikube_py/agent/run.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import argparse
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(argparse)  8 STORE_NAME(argparse)
  2   import fcntl
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(fcntl)  16 STORE_NAME(fcntl)
  3   import json
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(json)  24 STORE_NAME(json)
  4   import signal
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(signal)  32 STORE_NAME(signal)
  5   import time
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(time)  40 STORE_NAME(time)
  6   from contextlib import closing
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(('closing',))  46 IMPORT_NAME(contextlib)
      48 IMPORT_FROM(closing)  50 STORE_NAME(closing)  52 POP_TOP
  8   from minikube_py.agent.node import Agent
      54 LOAD_SMALL_INT(0)  56 LOAD_CONST(('Agent',))  58 IMPORT_NAME(minikube_py.agent.node)
      60 IMPORT_FROM(Agent)  62 STORE_NAME(Agent)  64 POP_TOP
  9   from minikube_py.cli import connect, specs
      66 LOAD_SMALL_INT(0)  68 LOAD_CONST(('connect', 'specs'))  70 IMPORT_NAME(minikube_py.cli)
      72 IMPORT_FROM(connect)  74 STORE_NAME(connect)  76 IMPORT_FROM(specs)  78 STORE_NAME(specs)
      80 POP_TOP
 10   from minikube_py.controlplane.decision import initialize, read
      82 LOAD_SMALL_INT(0)  84 LOAD_CONST(('initialize', 'read'))  86 IMPORT_NAME(minikube_py.controlplane.decision)
      88 IMPORT_FROM(initialize)  90 STORE_NAME(initialize)  92 IMPORT_FROM(read)
      94 STORE_NAME(read)  96 POP_TOP
 11   from minikube_py.controlplane.scheduler import place
      98 LOAD_SMALL_INT(0)  100 LOAD_CONST(('place',))  102 IMPORT_NAME(minikube_py.controlplane.scheduler)
      104 IMPORT_FROM(place)  106 STORE_NAME(place)  108 POP_TOP
 12   from minikube_py.isolation.cgroup import delegated_root
      110 LOAD_SMALL_INT(0)  112 LOAD_CONST(('delegated_root',))  114 IMPORT_NAME(minikube_py.isolation.cgroup)
      116 IMPORT_FROM(delegated_root)  118 STORE_NAME(delegated_root)  120 POP_TOP
 14   def publish(db, agent, plan):
      122 LOAD_CONST(publish)  124 MAKE_FUNCTION  126 STORE_NAME(publish)
 26   def main():
      128 LOAD_CONST(main)  130 MAKE_FUNCTION  132 STORE_NAME(main)
 58   if __name__ == "__main__":
      134 LOAD_NAME(__name__)  136 LOAD_CONST('__main__')  138 COMPARE_OP(bool(==))
      142 POP_JUMP_IF_FALSE(to 166)  146 NOT_TAKEN
 59   main()
      148 LOAD_NAME(main)  150 PUSH_NULL  152 CALL(0)  160 POP_TOP  162 LOAD_CONST(None)
      164 RETURN_VALUE
 58   if __name__ == "__main__":
      166 LOAD_CONST(None)  168 RETURN_VALUE
```

#### `publish`

```text
 14   def publish(db, agent, plan):
      0 RESUME(0)
 15   rows = []
      2 BUILD_LIST(0)  4 STORE_FAST(rows)
 16   for key, bucket in plan.items():
      6 LOAD_FAST_BORROW(plan)  8 LOAD_ATTR(items + NULL|self)  28 CALL(0)  36 GET_ITER
 16   for key, bucket in plan.items():
      38 FOR_ITER(to 350)  42 UNPACK_SEQUENCE(2)  46 STORE_FAST_STORE_FAST(key, bucket)
 17   worker = agent.workers.get(key)
      48 LOAD_FAST_BORROW(agent)  50 LOAD_ATTR(workers)  70 LOAD_ATTR(get + NULL|self)
      90 LOAD_FAST_BORROW(key)  92 CALL(1)  100 STORE_FAST(worker)
 18   info = dict(name=key[0], slot=key[1], bucket=bucket, ready=False)
      102 LOAD_GLOBAL(dict + NULL)  112 LOAD_FAST_BORROW(key)  114 LOAD_SMALL_INT(0)
      116 BINARY_OP([])  128 LOAD_FAST_BORROW(key)  130 LOAD_SMALL_INT(1)  132 BINARY_OP([])
      144 LOAD_FAST_BORROW(bucket)  146 LOAD_CONST(False)  148 LOAD_CONST(('name', 'slot', 'bucket', 'ready'))
      150 CALL_KW(4)  158 STORE_FAST(info)
 19   if worker:
      160 LOAD_FAST_BORROW(worker)  162 TO_BOOL  170 POP_JUMP_IF_FALSE(to 312)  174 NOT_TAKEN
 20   info.update(pid=worker.pid, port=worker.port, version=worker.spec["version"],
      176 LOAD_FAST_BORROW(info)  178 LOAD_ATTR(update + NULL|self)  198 LOAD_FAST_BORROW(worker)
      200 LOAD_ATTR(pid)  220 LOAD_FAST_BORROW(worker)  222 LOAD_ATTR(port)  242 LOAD_FAST_BORROW(worker)
      244 LOAD_ATTR(spec)  264 LOAD_CONST('version')  266 BINARY_OP([])
 21   ready=worker.ready)
      278 LOAD_FAST_BORROW(worker)  280 LOAD_ATTR(ready)
 20   info.update(pid=worker.pid, port=worker.port, version=worker.spec["version"],
      300 LOAD_CONST(('pid', 'port', 'version', 'ready'))  302 CALL_KW(4)  310 POP_TOP
 22   rows.append(info)
      312 LOAD_FAST_BORROW(rows)  314 LOAD_ATTR(append + NULL|self)  334 LOAD_FAST_BORROW(info)
      336 CALL(1)  344 POP_TOP  346 JUMP_BACKWARD(to 38)
 16   for key, bucket in plan.items():
      350 END_FOR  352 POP_ITER
 23   with db:
      354 LOAD_FAST_BORROW(db)  356 COPY(1)  358 LOAD_SPECIAL(__exit__)  360 SWAP(2)
      362 SWAP(3)  364 LOAD_SPECIAL(__enter__)  366 CALL(0)  374 POP_TOP
 24   db.execute("REPLACE INTO inventory VALUES (1,?,?)", (time.time(), json.dumps(rows)))
      376 LOAD_FAST_BORROW(db)  378 LOAD_ATTR(execute + NULL|self)  398 LOAD_CONST('REPLACE INTO inventory VALUES (1,?,?)')
      400 LOAD_GLOBAL(time)  410 LOAD_ATTR(time)  430 PUSH_NULL  432 CALL(0)  440 LOAD_GLOBAL(json)
      450 LOAD_ATTR(dumps)  470 PUSH_NULL  472 LOAD_FAST_BORROW(rows)  474 CALL(1)  482 BUILD_TUPLE(2)
      484 CALL(2)  492 POP_TOP
 23   with db:
      494 LOAD_CONST(None)  496 LOAD_CONST(None)  498 LOAD_CONST(None)  500 CALL(3)
      508 POP_TOP  510 LOAD_CONST(None)  512 RETURN_VALUE  514 PUSH_EXC_INFO  516 WITH_EXCEPT_START
      518 TO_BOOL  526 POP_JUMP_IF_TRUE(to 534)  530 NOT_TAKEN  532 RERAISE(2)
 23   with db:
      534 POP_TOP  536 POP_EXCEPT  538 POP_TOP  540 POP_TOP  542 POP_TOP  544 LOAD_CONST(None)
      546 RETURN_VALUE
  -   (compiler-generated)
      548 COPY(3)  550 POP_EXCEPT  552 RERAISE(1)
```

#### `main`

```text
  -   (compiler-generated)
      0 MAKE_CELL(stopped)
 26   def main():
      2 RESUME(0)
 27   parser = argparse.ArgumentParser()
      4 LOAD_GLOBAL(argparse)  14 LOAD_ATTR(ArgumentParser)  34 PUSH_NULL  36 CALL(0)
      44 STORE_FAST(parser)
 28   parser.add_argument("--db", default="cluster.db")
      46 LOAD_FAST_BORROW(parser)  48 LOAD_ATTR(add_argument + NULL|self)  68 LOAD_CONST('--db')
      70 LOAD_CONST('cluster.db')  72 LOAD_CONST(('default',))  74 CALL_KW(2)  82 POP_TOP
 29   parser.add_argument("--cgroups", action="store_true")
      84 LOAD_FAST_BORROW(parser)  86 LOAD_ATTR(add_argument + NULL|self)  106 LOAD_CONST('--cgroups')
      108 LOAD_CONST('store_true')  110 LOAD_CONST(('action',))  112 CALL_KW(2)  120 POP_TOP
 30   parser.add_argument("--controlled", action="store_true")
      122 LOAD_FAST_BORROW(parser)  124 LOAD_ATTR(add_argument + NULL|self)  144 LOAD_CONST('--controlled')
      146 LOAD_CONST('store_true')  148 LOAD_CONST(('action',))  150 CALL_KW(2)  158 POP_TOP
 31   parser.add_argument("--namespaces", action="store_true")
      160 LOAD_FAST_BORROW(parser)  162 LOAD_ATTR(add_argument + NULL|self)  182 LOAD_CONST('--namespaces')
      184 LOAD_CONST('store_true')  186 LOAD_CONST(('action',))  188 CALL_KW(2)  196 POP_TOP
 32   args = parser.parse_args()
      198 LOAD_FAST_BORROW(parser)  200 LOAD_ATTR(parse_args + NULL|self)  220 CALL(0)
      228 STORE_FAST(args)
 33   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      230 LOAD_GLOBAL(open + NULL)  240 LOAD_FAST_BORROW(args)  242 LOAD_ATTR(db)
      262 LOAD_CONST('.lock')  264 BINARY_OP(+)  276 LOAD_CONST('a')  278 CALL(2)  286 COPY(1)
      288 LOAD_SPECIAL(__exit__)  290 SWAP(2)  292 SWAP(3)  294 LOAD_SPECIAL(__enter__)
      296 CALL(0)  304 STORE_FAST(lock)  306 LOAD_GLOBAL(closing + NULL)  316 LOAD_GLOBAL(connect + NULL)
      326 LOAD_FAST_BORROW(args)  328 LOAD_ATTR(db)  348 CALL(1)  356 CALL(1)  364 COPY(1)
      366 LOAD_SPECIAL(__exit__)  368 SWAP(2)  370 SWAP(3)  372 LOAD_SPECIAL(__enter__)
      374 CALL(0)  382 STORE_FAST(db)
 34   fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
      384 LOAD_GLOBAL(fcntl)  394 LOAD_ATTR(flock)  414 PUSH_NULL  416 LOAD_FAST_BORROW(lock)
      418 LOAD_GLOBAL(fcntl)  428 LOAD_ATTR(LOCK_EX)  448 LOAD_GLOBAL(fcntl)  458 LOAD_ATTR(LOCK_NB)
      478 BINARY_OP(|)  490 CALL(2)  498 POP_TOP
 35   initialize(db)
      500 LOAD_GLOBAL(initialize + NULL)  510 LOAD_FAST_BORROW(db)  512 CALL(1)  520 POP_TOP
 36   accepted = ({}, {})
      522 BUILD_MAP(0)  524 BUILD_MAP(0)  526 BUILD_TUPLE(2)  528 STORE_FAST(accepted)
 37   delegation = delegated_root() if args.cgroups else None
      530 LOAD_FAST_BORROW(args)  532 LOAD_ATTR(cgroups)  552 TO_BOOL  560 POP_JUMP_IF_FALSE(to 586)
      564 NOT_TAKEN  566 LOAD_GLOBAL(delegated_root + NULL)  576 CALL(0)  584 JUMP_FORWARD(to 588)
 37   delegation = delegated_root() if args.cgroups else None
      586 LOAD_CONST(None)
 37   delegation = delegated_root() if args.cgroups else None
      588 STORE_FAST(delegation)
 38   stopped = []
      590 BUILD_LIST(0)  592 STORE_DEREF(stopped)
 39   for sig in (signal.SIGTERM, signal.SIGINT):
      594 LOAD_GLOBAL(signal)  604 LOAD_ATTR(SIGTERM)  624 LOAD_GLOBAL(signal)  634 LOAD_ATTR(SIGINT)
      654 BUILD_TUPLE(2)  656 GET_ITER
 39   for sig in (signal.SIGTERM, signal.SIGINT):
      658 FOR_ITER(to 722)  662 STORE_FAST(sig)
 40   signal.signal(sig, lambda *_: stopped.append(True))
      664 LOAD_GLOBAL(signal)  674 LOAD_ATTR(signal)  694 PUSH_NULL  696 LOAD_FAST_BORROW(sig)
      698 LOAD_FAST_BORROW(stopped)  700 BUILD_TUPLE(1)  702 LOAD_CONST(<lambda>)
      704 MAKE_FUNCTION  706 SET_FUNCTION_ATTRIBUTE(closure)  708 CALL(2)  716 POP_TOP
      718 JUMP_BACKWARD(to 658)
 39   for sig in (signal.SIGTERM, signal.SIGINT):
      722 END_FOR  724 POP_ITER
 41   with closing(Agent(delegation, args.namespaces)) as agent:
      726 LOAD_GLOBAL(closing + NULL)  736 LOAD_GLOBAL(Agent + NULL)  746 LOAD_FAST_BORROW_LOAD_FAST_BORROW(delegation, args)
      748 LOAD_ATTR(namespaces)  768 CALL(2)  776 CALL(1)  784 COPY(1)  786 LOAD_SPECIAL(__exit__)
      788 SWAP(2)  790 SWAP(3)  792 LOAD_SPECIAL(__enter__)  794 CALL(0)  802 STORE_FAST(agent)
 42   try:
      804 NOP
 43   while not stopped:
      806 LOAD_DEREF(stopped)  808 TO_BOOL  816 POP_JUMP_IF_TRUE(to 1236)  820 NOT_TAKEN
 44   if args.controlled:
      822 LOAD_FAST_BORROW(args)  824 LOAD_ATTR(controlled)  844 TO_BOOL  852 POP_JUMP_IF_FALSE(to 910)
      856 NOT_TAKEN
 45   accepted = read(db) or accepted
      858 LOAD_GLOBAL(read + NULL)  868 LOAD_FAST_BORROW(db)  870 CALL(1)  878 COPY(1)
      880 TO_BOOL  888 POP_JUMP_IF_TRUE(to 898)  892 NOT_TAKEN  894 POP_TOP  896 LOAD_FAST(accepted)
 45   accepted = read(db) or accepted
      898 STORE_FAST(accepted)
 46   services, plan = accepted
      900 LOAD_FAST_BORROW(accepted)  902 UNPACK_SEQUENCE(2)  906 STORE_FAST_STORE_FAST(services, plan)
      908 JUMP_FORWARD(to 972)
 48   services = specs(db)
      910 LOAD_GLOBAL(specs + NULL)  920 LOAD_FAST_BORROW(db)  922 CALL(1)  930 STORE_FAST(services)
 49   plan = place(services, [(100, 256)] * 10)
      932 LOAD_GLOBAL(place + NULL)  942 LOAD_FAST_BORROW(services)  944 LOAD_CONST((100, 256))
      946 BUILD_LIST(1)  948 LOAD_SMALL_INT(10)  950 BINARY_OP(*)  962 CALL(2)  970 STORE_FAST(plan)
 50   rows = db.execute("SELECT name,seen,ports FROM traffic")
      972 LOAD_FAST_BORROW(db)  974 LOAD_ATTR(execute + NULL|self)  994 LOAD_CONST('SELECT name,seen,ports FROM traffic')
      996 CALL(1)  1004 STORE_FAST(rows)
 51   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1006 LOAD_FAST(agent)  1008 LOAD_ATTR(drain + NULL|self)  1028 LOAD_FAST_BORROW(rows)
      1030 GET_ITER  1032 LOAD_FAST_AND_CLEAR(n)  1034 LOAD_FAST_AND_CLEAR(seen)  1036 LOAD_FAST_AND_CLEAR(ports)
      1038 SWAP(4)  1040 BUILD_MAP(0)  1042 SWAP(2)
 51   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1044 FOR_ITER(to 1108)  1048 UNPACK_SEQUENCE(3)  1052 STORE_FAST_STORE_FAST(n, seen)
      1054 STORE_FAST_LOAD_FAST(ports, n)  1056 LOAD_FAST_BORROW(seen)  1058 LOAD_GLOBAL(json)
      1068 LOAD_ATTR(loads)  1088 PUSH_NULL  1090 LOAD_FAST_BORROW(ports)  1092 CALL(1)
      1100 BUILD_TUPLE(2)  1102 MAP_ADD(2)  1104 JUMP_BACKWARD(to 1044)
 51   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1108 END_FOR  1110 POP_ITER  1112 SWAP(4)  1114 STORE_FAST(ports)  1116 STORE_FAST(seen)
      1118 STORE_FAST(n)  1120 CALL(1)  1128 POP_TOP
 52   agent.reconcile(services, plan)
      1130 LOAD_FAST_BORROW(agent)  1132 LOAD_ATTR(reconcile + NULL|self)  1152 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      1154 CALL(2)  1162 POP_TOP
 53   publish(db, agent, plan)
      1164 LOAD_GLOBAL(publish + NULL)  1174 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      1176 LOAD_FAST_BORROW(plan)  1178 CALL(3)  1186 POP_TOP
 54   time.sleep(0.2)
      1188 LOAD_GLOBAL(time)  1198 LOAD_ATTR(sleep)  1218 PUSH_NULL  1220 LOAD_CONST(0.2)
      1222 CALL(1)  1230 POP_TOP  1232 JUMP_BACKWARD(to 806)
 43   while not stopped:
      1236 NOP
 56   publish(db, agent, {})
      1238 LOAD_GLOBAL(publish + NULL)  1248 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      1250 BUILD_MAP(0)  1252 CALL(3)  1260 POP_TOP  1262 NOP
 41   with closing(Agent(delegation, args.namespaces)) as agent:
      1264 LOAD_CONST(None)  1266 LOAD_CONST(None)  1268 LOAD_CONST(None)  1270 CALL(3)
      1278 POP_TOP
 33   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1280 LOAD_CONST(None)  1282 LOAD_CONST(None)  1284 LOAD_CONST(None)  1286 CALL(3)
      1294 POP_TOP
 33   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1296 LOAD_CONST(None)  1298 LOAD_CONST(None)  1300 LOAD_CONST(None)  1302 CALL(3)
      1310 POP_TOP  1312 LOAD_CONST(None)  1314 RETURN_VALUE
  -   (compiler-generated)
      1316 SWAP(2)  1318 POP_TOP
 51   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1320 SWAP(4)  1322 STORE_FAST(ports)  1324 STORE_FAST(seen)  1326 STORE_FAST(n)
      1328 RERAISE(0)
  -   (compiler-generated)
      1330 PUSH_EXC_INFO
 56   publish(db, agent, {})
      1332 LOAD_GLOBAL(publish + NULL)  1342 LOAD_FAST_LOAD_FAST(db, agent)  1344 BUILD_MAP(0)
      1346 CALL(3)  1354 POP_TOP  1356 RERAISE(0)
  -   (compiler-generated)
      1358 COPY(3)  1360 POP_EXCEPT  1362 RERAISE(1)
 41   with closing(Agent(delegation, args.namespaces)) as agent:
      1364 PUSH_EXC_INFO  1366 WITH_EXCEPT_START  1368 TO_BOOL  1376 POP_JUMP_IF_TRUE(to 1384)
      1380 NOT_TAKEN  1382 RERAISE(2)
 41   with closing(Agent(delegation, args.namespaces)) as agent:
      1384 POP_TOP  1386 POP_EXCEPT  1388 POP_TOP  1390 POP_TOP  1392 POP_TOP  1394 JUMP_BACKWARD_NO_INTERRUPT(to 1280)
  -   (compiler-generated)
      1396 COPY(3)  1398 POP_EXCEPT  1400 RERAISE(1)
 33   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1402 PUSH_EXC_INFO  1404 WITH_EXCEPT_START  1406 TO_BOOL  1414 POP_JUMP_IF_TRUE(to 1422)
      1418 NOT_TAKEN  1420 RERAISE(2)
 33   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1422 POP_TOP  1424 POP_EXCEPT  1426 POP_TOP  1428 POP_TOP  1430 POP_TOP  1432 JUMP_BACKWARD_NO_INTERRUPT(to 1296)
  -   (compiler-generated)
      1434 COPY(3)  1436 POP_EXCEPT  1438 RERAISE(1)
 33   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1440 PUSH_EXC_INFO  1442 WITH_EXCEPT_START  1444 TO_BOOL  1452 POP_JUMP_IF_TRUE(to 1460)
      1456 NOT_TAKEN  1458 RERAISE(2)
 33   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1460 POP_TOP  1462 POP_EXCEPT  1464 POP_TOP  1466 POP_TOP  1468 POP_TOP  1470 LOAD_CONST(None)
      1472 RETURN_VALUE
  -   (compiler-generated)
      1474 COPY(3)  1476 POP_EXCEPT  1478 RERAISE(1)
```

#### `main.<locals>.<lambda>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 40   signal.signal(sig, lambda *_: stopped.append(True))
      2 RESUME(0)  4 LOAD_DEREF(stopped)  6 LOAD_ATTR(append + NULL|self)  26 LOAD_CONST(True)
      28 CALL(1)  36 RETURN_VALUE
```
