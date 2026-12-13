# 041 — Wake the agent on child exit without reaping in signal handlers

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `1997070`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/041-perf-events.md`.

- `minikube_py/agent/events.py` at blob `526dd599cd840d7341b43cb5569ffb2804bc4e34`
- `minikube_py/agent/run.py` at blob `764cefd2b7803281e71fec28aa68ffaffd6b390e`
- `test_process.py` at blob `7bc733c5825f8c9be5a3510f89325a95a3de1670`

`python3 -m unittest -v test_cluster test_process` passed eight tests. The real crash was observed after 4.62 ms in this run. A signal setup, launch, wake and reap cycle averaged 1.49 ms.

Each repeated test creates a pipe, launches /usr/bin/true, waits, reaps
and restores process state. The parent can sleep in select while the child
runs. Two descriptors are held for the event channel and released each
cycle. The test includes startup and is not a direct measurement of kernel
signal latency. One live detection time cannot establish a general speedup.

[Step-by-step explanation](041-explain-events.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 30 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 30 -s 'from test_process import ProcessTest; test=ProcessTest()' 'test.test_wakeup()'
```

Batch times in ns were 46339059, 45779778, 44637351, 42737870, 45877093, 46602767, 45216272, 43162215, 41586557.

- Mean = 401,938,962 / 270 = **1,488,662.82 ns/op**.
- Idealized local target = fastest batch / 30 = **1,386,218.57 ns/op**.
  Gap = 102,444.26 ns/op or 7.39%.
- Practical target = third fastest batch / 30 = **1,438,740.50 ns/op**.
  Gap = 49,922.32 ns/op or 3.47%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/agent/events.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)
  2   import select
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(select)  16 STORE_NAME(select)
  3   import signal
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(signal)  24 STORE_NAME(signal)
  4   from contextlib import contextmanager
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('contextmanager',))  30 IMPORT_NAME(contextlib)
      32 IMPORT_FROM(contextmanager)  34 STORE_NAME(contextmanager)  36 POP_TOP
  7   @contextmanager
      38 LOAD_NAME(contextmanager)
  8   def child_events():
      40 LOAD_CONST(child_events)  42 MAKE_FUNCTION
  7   @contextmanager
      44 CALL(0)
  8   def child_events():
      52 STORE_NAME(child_events)  54 LOAD_CONST(None)  56 RETURN_VALUE
```

#### `child_events`

```text
  -   (compiler-generated)
      0 MAKE_CELL(reader)
  7   @contextmanager
      2 RETURN_GENERATOR  4 POP_TOP  6 RESUME(0)
 10   reader, writer = os.pipe2(os.O_NONBLOCK | os.O_CLOEXEC)
      8 LOAD_GLOBAL(os)  18 LOAD_ATTR(pipe2)  38 PUSH_NULL  40 LOAD_GLOBAL(os)  50 LOAD_ATTR(O_NONBLOCK)
      70 LOAD_GLOBAL(os)  80 LOAD_ATTR(O_CLOEXEC)  100 BINARY_OP(|)  112 CALL(1)  120 UNPACK_SEQUENCE(2)
      124 STORE_DEREF(reader)  126 STORE_FAST(writer)
 11   previous = signal.signal(signal.SIGCHLD, lambda *_: None)
      128 LOAD_GLOBAL(signal)  138 LOAD_ATTR(signal)  158 PUSH_NULL  160 LOAD_GLOBAL(signal)
      170 LOAD_ATTR(SIGCHLD)  190 LOAD_CONST(<lambda>)  192 MAKE_FUNCTION  194 CALL(2)
      202 STORE_FAST(previous)
 12   old_fd = signal.set_wakeup_fd(writer, warn_on_full_buffer=False)
      204 LOAD_GLOBAL(signal)  214 LOAD_ATTR(set_wakeup_fd)  234 PUSH_NULL  236 LOAD_FAST_BORROW(writer)
      238 LOAD_CONST(False)  240 LOAD_CONST(('warn_on_full_buffer',))  242 CALL_KW(2)
      250 STORE_FAST(old_fd)
 14   def wait(seconds):
      252 LOAD_FAST_BORROW(reader)  254 BUILD_TUPLE(1)  256 LOAD_CONST(wait)  258 MAKE_FUNCTION
      260 SET_FUNCTION_ATTRIBUTE(closure)  262 STORE_FAST(wait)
 20   try:
      264 NOP
 21   yield wait
      266 LOAD_FAST_BORROW(wait)  268 YIELD_VALUE(0)  270 RESUME(1)  272 POP_TOP
 23   signal.set_wakeup_fd(old_fd)
      274 LOAD_GLOBAL(signal)  284 LOAD_ATTR(set_wakeup_fd)  304 PUSH_NULL  306 LOAD_FAST_BORROW(old_fd)
      308 CALL(1)  316 POP_TOP
 24   signal.signal(signal.SIGCHLD, previous)
      318 LOAD_GLOBAL(signal)  328 LOAD_ATTR(signal)  348 PUSH_NULL  350 LOAD_GLOBAL(signal)
      360 LOAD_ATTR(SIGCHLD)  380 LOAD_FAST_BORROW(previous)  382 CALL(2)  390 POP_TOP
 25   os.close(writer)
      392 LOAD_GLOBAL(os)  402 LOAD_ATTR(close)  422 PUSH_NULL  424 LOAD_FAST_BORROW(writer)
      426 CALL(1)  434 POP_TOP
 26   os.close(reader)
      436 LOAD_GLOBAL(os)  446 LOAD_ATTR(close)  466 PUSH_NULL  468 LOAD_DEREF(reader)
      470 CALL(1)  478 POP_TOP  480 LOAD_CONST(None)  482 RETURN_VALUE
  -   (compiler-generated)
      484 PUSH_EXC_INFO
 23   signal.set_wakeup_fd(old_fd)
      486 LOAD_GLOBAL(signal)  496 LOAD_ATTR(set_wakeup_fd)  516 PUSH_NULL  518 LOAD_FAST(old_fd)
      520 CALL(1)  528 POP_TOP
 24   signal.signal(signal.SIGCHLD, previous)
      530 LOAD_GLOBAL(signal)  540 LOAD_ATTR(signal)  560 PUSH_NULL  562 LOAD_GLOBAL(signal)
      572 LOAD_ATTR(SIGCHLD)  592 LOAD_FAST(previous)  594 CALL(2)  602 POP_TOP
 25   os.close(writer)
      604 LOAD_GLOBAL(os)  614 LOAD_ATTR(close)  634 PUSH_NULL  636 LOAD_FAST(writer)
      638 CALL(1)  646 POP_TOP
 26   os.close(reader)
      648 LOAD_GLOBAL(os)  658 LOAD_ATTR(close)  678 PUSH_NULL  680 LOAD_DEREF(reader)
      682 CALL(1)  690 POP_TOP  692 RERAISE(0)
  -   (compiler-generated)
      694 COPY(3)  696 POP_EXCEPT  698 RERAISE(1)  700 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      702 RERAISE(1)
```

#### `child_events.<locals>.<lambda>`

```text
 11   previous = signal.signal(signal.SIGCHLD, lambda *_: None)
      0 RESUME(0)  2 LOAD_CONST(None)  4 RETURN_VALUE
```

#### `child_events.<locals>.wait`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 14   def wait(seconds):
      2 RESUME(0)
 15   if select.select([reader], [], [], seconds)[0]:
      4 LOAD_GLOBAL(select)  14 LOAD_ATTR(select)  34 PUSH_NULL  36 LOAD_DEREF(reader)
      38 BUILD_LIST(1)  40 BUILD_LIST(0)  42 BUILD_LIST(0)  44 LOAD_FAST_BORROW(seconds)
      46 CALL(4)  54 LOAD_SMALL_INT(0)  56 BINARY_OP([])  68 TO_BOOL  76 POP_JUMP_IF_FALSE(to 132)
      80 NOT_TAKEN
 16   os.read(reader, 65536)
      82 LOAD_GLOBAL(os)  92 LOAD_ATTR(read)  112 PUSH_NULL  114 LOAD_DEREF(reader)
      116 LOAD_CONST(65536)  118 CALL(2)  126 POP_TOP
 17   return True
      128 LOAD_CONST(True)  130 RETURN_VALUE
 18   return False
      132 LOAD_CONST(False)  134 RETURN_VALUE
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
 10   from minikube_py.agent.events import child_events
      70 LOAD_SMALL_INT(0)  72 LOAD_CONST(('child_events',))  74 IMPORT_NAME(minikube_py.agent.events)
      76 IMPORT_FROM(child_events)  78 STORE_NAME(child_events)  80 POP_TOP
 11   from minikube_py.agent.node import Agent
      82 LOAD_SMALL_INT(0)  84 LOAD_CONST(('Agent',))  86 IMPORT_NAME(minikube_py.agent.node)
      88 IMPORT_FROM(Agent)  90 STORE_NAME(Agent)  92 POP_TOP
 12   from minikube_py.cli import connect, specs
      94 LOAD_SMALL_INT(0)  96 LOAD_CONST(('connect', 'specs'))  98 IMPORT_NAME(minikube_py.cli)
      100 IMPORT_FROM(connect)  102 STORE_NAME(connect)  104 IMPORT_FROM(specs)  106 STORE_NAME(specs)
      108 POP_TOP
 13   from minikube_py.controlplane.decision import initialize, read
      110 LOAD_SMALL_INT(0)  112 LOAD_CONST(('initialize', 'read'))  114 IMPORT_NAME(minikube_py.controlplane.decision)
      116 IMPORT_FROM(initialize)  118 STORE_NAME(initialize)  120 IMPORT_FROM(read)
      122 STORE_NAME(read)  124 POP_TOP
 14   from minikube_py.controlplane.scheduler import place
      126 LOAD_SMALL_INT(0)  128 LOAD_CONST(('place',))  130 IMPORT_NAME(minikube_py.controlplane.scheduler)
      132 IMPORT_FROM(place)  134 STORE_NAME(place)  136 POP_TOP
 15   from minikube_py.isolation.cgroup import delegated_root
      138 LOAD_SMALL_INT(0)  140 LOAD_CONST(('delegated_root',))  142 IMPORT_NAME(minikube_py.isolation.cgroup)
      144 IMPORT_FROM(delegated_root)  146 STORE_NAME(delegated_root)  148 POP_TOP
 17   def publish(db, agent, plan):
      150 LOAD_CONST(publish)  152 MAKE_FUNCTION  154 STORE_NAME(publish)
 29   def main():
      156 LOAD_CONST(main)  158 MAKE_FUNCTION  160 STORE_NAME(main)
 65   if __name__ == "__main__":
      162 LOAD_NAME(__name__)  164 LOAD_CONST('__main__')  166 COMPARE_OP(bool(==))
      170 POP_JUMP_IF_FALSE(to 194)  174 NOT_TAKEN
 66   main()
      176 LOAD_NAME(main)  178 PUSH_NULL  180 CALL(0)  188 POP_TOP  190 LOAD_CONST(None)
      192 RETURN_VALUE
 65   if __name__ == "__main__":
      194 LOAD_CONST(None)  196 RETURN_VALUE
```

#### `publish`

```text
 17   def publish(db, agent, plan):
      0 RESUME(0)
 18   rows = []
      2 BUILD_LIST(0)  4 STORE_FAST(rows)
 19   for key, bucket in plan.items():
      6 LOAD_FAST_BORROW(plan)  8 LOAD_ATTR(items + NULL|self)  28 CALL(0)  36 GET_ITER
 19   for key, bucket in plan.items():
      38 FOR_ITER(to 350)  42 UNPACK_SEQUENCE(2)  46 STORE_FAST_STORE_FAST(key, bucket)
 20   worker = agent.workers.get(key)
      48 LOAD_FAST_BORROW(agent)  50 LOAD_ATTR(workers)  70 LOAD_ATTR(get + NULL|self)
      90 LOAD_FAST_BORROW(key)  92 CALL(1)  100 STORE_FAST(worker)
 21   info = dict(name=key[0], slot=key[1], bucket=bucket, ready=False)
      102 LOAD_GLOBAL(dict + NULL)  112 LOAD_FAST_BORROW(key)  114 LOAD_SMALL_INT(0)
      116 BINARY_OP([])  128 LOAD_FAST_BORROW(key)  130 LOAD_SMALL_INT(1)  132 BINARY_OP([])
      144 LOAD_FAST_BORROW(bucket)  146 LOAD_CONST(False)  148 LOAD_CONST(('name', 'slot', 'bucket', 'ready'))
      150 CALL_KW(4)  158 STORE_FAST(info)
 22   if worker:
      160 LOAD_FAST_BORROW(worker)  162 TO_BOOL  170 POP_JUMP_IF_FALSE(to 312)  174 NOT_TAKEN
 23   info.update(pid=worker.pid, port=worker.port, version=worker.spec["version"],
      176 LOAD_FAST_BORROW(info)  178 LOAD_ATTR(update + NULL|self)  198 LOAD_FAST_BORROW(worker)
      200 LOAD_ATTR(pid)  220 LOAD_FAST_BORROW(worker)  222 LOAD_ATTR(port)  242 LOAD_FAST_BORROW(worker)
      244 LOAD_ATTR(spec)  264 LOAD_CONST('version')  266 BINARY_OP([])
 24   ready=worker.ready)
      278 LOAD_FAST_BORROW(worker)  280 LOAD_ATTR(ready)
 23   info.update(pid=worker.pid, port=worker.port, version=worker.spec["version"],
      300 LOAD_CONST(('pid', 'port', 'version', 'ready'))  302 CALL_KW(4)  310 POP_TOP
 25   rows.append(info)
      312 LOAD_FAST_BORROW(rows)  314 LOAD_ATTR(append + NULL|self)  334 LOAD_FAST_BORROW(info)
      336 CALL(1)  344 POP_TOP  346 JUMP_BACKWARD(to 38)
 19   for key, bucket in plan.items():
      350 END_FOR  352 POP_ITER
 26   with db:
      354 LOAD_FAST_BORROW(db)  356 COPY(1)  358 LOAD_SPECIAL(__exit__)  360 SWAP(2)
      362 SWAP(3)  364 LOAD_SPECIAL(__enter__)  366 CALL(0)  374 POP_TOP
 27   db.execute("REPLACE INTO inventory VALUES (1,?,?)", (time.time(), json.dumps(rows)))
      376 LOAD_FAST_BORROW(db)  378 LOAD_ATTR(execute + NULL|self)  398 LOAD_CONST('REPLACE INTO inventory VALUES (1,?,?)')
      400 LOAD_GLOBAL(time)  410 LOAD_ATTR(time)  430 PUSH_NULL  432 CALL(0)  440 LOAD_GLOBAL(json)
      450 LOAD_ATTR(dumps)  470 PUSH_NULL  472 LOAD_FAST_BORROW(rows)  474 CALL(1)  482 BUILD_TUPLE(2)
      484 CALL(2)  492 POP_TOP
 26   with db:
      494 LOAD_CONST(None)  496 LOAD_CONST(None)  498 LOAD_CONST(None)  500 CALL(3)
      508 POP_TOP  510 LOAD_CONST(None)  512 RETURN_VALUE  514 PUSH_EXC_INFO  516 WITH_EXCEPT_START
      518 TO_BOOL  526 POP_JUMP_IF_TRUE(to 534)  530 NOT_TAKEN  532 RERAISE(2)
 26   with db:
      534 POP_TOP  536 POP_EXCEPT  538 POP_TOP  540 POP_TOP  542 POP_TOP  544 LOAD_CONST(None)
      546 RETURN_VALUE
  -   (compiler-generated)
      548 COPY(3)  550 POP_EXCEPT  552 RERAISE(1)
```

#### `main`

```text
  -   (compiler-generated)
      0 MAKE_CELL(stopped)
 29   def main():
      2 RESUME(0)
 30   parser = argparse.ArgumentParser()
      4 LOAD_GLOBAL(argparse)  14 LOAD_ATTR(ArgumentParser)  34 PUSH_NULL  36 CALL(0)
      44 STORE_FAST(parser)
 31   parser.add_argument("--db", default="cluster.db")
      46 LOAD_FAST_BORROW(parser)  48 LOAD_ATTR(add_argument + NULL|self)  68 LOAD_CONST('--db')
      70 LOAD_CONST('cluster.db')  72 LOAD_CONST(('default',))  74 CALL_KW(2)  82 POP_TOP
 32   parser.add_argument("--cgroups", action="store_true")
      84 LOAD_FAST_BORROW(parser)  86 LOAD_ATTR(add_argument + NULL|self)  106 LOAD_CONST('--cgroups')
      108 LOAD_CONST('store_true')  110 LOAD_CONST(('action',))  112 CALL_KW(2)  120 POP_TOP
 33   parser.add_argument("--controlled", action="store_true")
      122 LOAD_FAST_BORROW(parser)  124 LOAD_ATTR(add_argument + NULL|self)  144 LOAD_CONST('--controlled')
      146 LOAD_CONST('store_true')  148 LOAD_CONST(('action',))  150 CALL_KW(2)  158 POP_TOP
 34   parser.add_argument("--namespaces", action="store_true")
      160 LOAD_FAST_BORROW(parser)  162 LOAD_ATTR(add_argument + NULL|self)  182 LOAD_CONST('--namespaces')
      184 LOAD_CONST('store_true')  186 LOAD_CONST(('action',))  188 CALL_KW(2)  196 POP_TOP
 35   args = parser.parse_args()
      198 LOAD_FAST_BORROW(parser)  200 LOAD_ATTR(parse_args + NULL|self)  220 CALL(0)
      228 STORE_FAST(args)
 36   if args.namespaces:
      230 LOAD_FAST_BORROW(args)  232 LOAD_ATTR(namespaces)  252 TO_BOOL  260 POP_JUMP_IF_FALSE(to 414)
      264 NOT_TAKEN
 37   probe = subprocess.run([sys.executable, "-m", "minikube_py.isolation.namespaces"])
      266 LOAD_GLOBAL(subprocess)  276 LOAD_ATTR(run)  296 PUSH_NULL  298 LOAD_GLOBAL(sys)
      308 LOAD_ATTR(executable)  328 LOAD_CONST('-m')  330 LOAD_CONST('minikube_py.isolation.namespaces')
      332 BUILD_LIST(3)  334 CALL(1)  342 STORE_FAST(probe)
 38   if probe.returncode:
      344 LOAD_FAST_BORROW(probe)  346 LOAD_ATTR(returncode)  366 TO_BOOL  374 POP_JUMP_IF_FALSE(to 414)
      378 NOT_TAKEN
 39   parser.error("namespace setup failed before worker startup")
      380 LOAD_FAST_BORROW(parser)  382 LOAD_ATTR(error + NULL|self)  402 LOAD_CONST('namespace setup failed before worker startup')
      404 CALL(1)  412 POP_TOP
 40   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      414 LOAD_GLOBAL(open + NULL)  424 LOAD_FAST_BORROW(args)  426 LOAD_ATTR(db)
      446 LOAD_CONST('.lock')  448 BINARY_OP(+)  460 LOAD_CONST('a')  462 CALL(2)  470 COPY(1)
      472 LOAD_SPECIAL(__exit__)  474 SWAP(2)  476 SWAP(3)  478 LOAD_SPECIAL(__enter__)
      480 CALL(0)  488 STORE_FAST(lock)  490 LOAD_GLOBAL(closing + NULL)  500 LOAD_GLOBAL(connect + NULL)
      510 LOAD_FAST_BORROW(args)  512 LOAD_ATTR(db)  532 CALL(1)  540 CALL(1)  548 COPY(1)
      550 LOAD_SPECIAL(__exit__)  552 SWAP(2)  554 SWAP(3)  556 LOAD_SPECIAL(__enter__)
      558 CALL(0)  566 STORE_FAST(db)
 41   fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
      568 LOAD_GLOBAL(fcntl)  578 LOAD_ATTR(flock)  598 PUSH_NULL  600 LOAD_FAST_BORROW(lock)
      602 LOAD_GLOBAL(fcntl)  612 LOAD_ATTR(LOCK_EX)  632 LOAD_GLOBAL(fcntl)  642 LOAD_ATTR(LOCK_NB)
      662 BINARY_OP(|)  674 CALL(2)  682 POP_TOP
 42   initialize(db)
      684 LOAD_GLOBAL(initialize + NULL)  694 LOAD_FAST_BORROW(db)  696 CALL(1)  704 POP_TOP
 43   accepted = ({}, {})
      706 BUILD_MAP(0)  708 BUILD_MAP(0)  710 BUILD_TUPLE(2)  712 STORE_FAST(accepted)
 44   delegation = delegated_root() if args.cgroups else None
      714 LOAD_FAST_BORROW(args)  716 LOAD_ATTR(cgroups)  736 TO_BOOL  744 POP_JUMP_IF_FALSE(to 770)
      748 NOT_TAKEN  750 LOAD_GLOBAL(delegated_root + NULL)  760 CALL(0)  768 JUMP_FORWARD(to 772)
 44   delegation = delegated_root() if args.cgroups else None
      770 LOAD_CONST(None)
 44   delegation = delegated_root() if args.cgroups else None
      772 STORE_FAST(delegation)
 45   stopped = []
      774 BUILD_LIST(0)  776 STORE_DEREF(stopped)
 46   for sig in (signal.SIGTERM, signal.SIGINT):
      778 LOAD_GLOBAL(signal)  788 LOAD_ATTR(SIGTERM)  808 LOAD_GLOBAL(signal)  818 LOAD_ATTR(SIGINT)
      838 BUILD_TUPLE(2)  840 GET_ITER
 46   for sig in (signal.SIGTERM, signal.SIGINT):
      842 FOR_ITER(to 906)  846 STORE_FAST(sig)
 47   signal.signal(sig, lambda *_: stopped.append(True))
      848 LOAD_GLOBAL(signal)  858 LOAD_ATTR(signal)  878 PUSH_NULL  880 LOAD_FAST_BORROW(sig)
      882 LOAD_FAST_BORROW(stopped)  884 BUILD_TUPLE(1)  886 LOAD_CONST(<lambda>)
      888 MAKE_FUNCTION  890 SET_FUNCTION_ATTRIBUTE(closure)  892 CALL(2)  900 POP_TOP
      902 JUMP_BACKWARD(to 842)
 46   for sig in (signal.SIGTERM, signal.SIGINT):
      906 END_FOR  908 POP_ITER
 48   with child_events() as wait, closing(Agent(delegation, args.namespaces)) as agent:
      910 LOAD_GLOBAL(child_events + NULL)  920 CALL(0)  928 COPY(1)  930 LOAD_SPECIAL(__exit__)
      932 SWAP(2)  934 SWAP(3)  936 LOAD_SPECIAL(__enter__)  938 CALL(0)  946 STORE_FAST(wait)
      948 LOAD_GLOBAL(closing + NULL)  958 LOAD_GLOBAL(Agent + NULL)  968 LOAD_FAST_BORROW_LOAD_FAST_BORROW(delegation, args)
      970 LOAD_ATTR(namespaces)  990 CALL(2)  998 CALL(1)  1006 COPY(1)  1008 LOAD_SPECIAL(__exit__)
      1010 SWAP(2)  1012 SWAP(3)  1014 LOAD_SPECIAL(__enter__)  1016 CALL(0)  1024 STORE_FAST(agent)
 49   try:
      1026 NOP
 50   while not stopped:
      1028 LOAD_DEREF(stopped)  1030 TO_BOOL  1038 POP_JUMP_IF_TRUE(to 1430)  1042 NOT_TAKEN
 51   if args.controlled:
      1044 LOAD_FAST_BORROW(args)  1046 LOAD_ATTR(controlled)  1066 TO_BOOL  1074 POP_JUMP_IF_FALSE(to 1132)
      1078 NOT_TAKEN
 52   accepted = read(db) or accepted
      1080 LOAD_GLOBAL(read + NULL)  1090 LOAD_FAST_BORROW(db)  1092 CALL(1)  1100 COPY(1)
      1102 TO_BOOL  1110 POP_JUMP_IF_TRUE(to 1120)  1114 NOT_TAKEN  1116 POP_TOP  1118 LOAD_FAST(accepted)
 52   accepted = read(db) or accepted
      1120 STORE_FAST(accepted)
 53   services, plan = accepted
      1122 LOAD_FAST_BORROW(accepted)  1124 UNPACK_SEQUENCE(2)  1128 STORE_FAST_STORE_FAST(services, plan)
      1130 JUMP_FORWARD(to 1194)
 55   services = specs(db)
      1132 LOAD_GLOBAL(specs + NULL)  1142 LOAD_FAST_BORROW(db)  1144 CALL(1)  1152 STORE_FAST(services)
 56   plan = place(services, [(100, 256)] * 10)
      1154 LOAD_GLOBAL(place + NULL)  1164 LOAD_FAST_BORROW(services)  1166 LOAD_CONST((100, 256))
      1168 BUILD_LIST(1)  1170 LOAD_SMALL_INT(10)  1172 BINARY_OP(*)  1184 CALL(2)  1192 STORE_FAST(plan)
 57   rows = db.execute("SELECT name,seen,ports FROM traffic")
      1194 LOAD_FAST_BORROW(db)  1196 LOAD_ATTR(execute + NULL|self)  1216 LOAD_CONST('SELECT name,seen,ports FROM traffic')
      1218 CALL(1)  1226 STORE_FAST(rows)
 58   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1228 LOAD_FAST(agent)  1230 LOAD_ATTR(drain + NULL|self)  1250 LOAD_FAST_BORROW(rows)
      1252 GET_ITER  1254 LOAD_FAST_AND_CLEAR(n)  1256 LOAD_FAST_AND_CLEAR(seen)  1258 LOAD_FAST_AND_CLEAR(ports)
      1260 SWAP(4)  1262 BUILD_MAP(0)  1264 SWAP(2)
 58   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1266 FOR_ITER(to 1330)  1270 UNPACK_SEQUENCE(3)  1274 STORE_FAST_STORE_FAST(n, seen)
      1276 STORE_FAST_LOAD_FAST(ports, n)  1278 LOAD_FAST_BORROW(seen)  1280 LOAD_GLOBAL(json)
      1290 LOAD_ATTR(loads)  1310 PUSH_NULL  1312 LOAD_FAST_BORROW(ports)  1314 CALL(1)
      1322 BUILD_TUPLE(2)  1324 MAP_ADD(2)  1326 JUMP_BACKWARD(to 1266)
 58   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1330 END_FOR  1332 POP_ITER  1334 SWAP(4)  1336 STORE_FAST(ports)  1338 STORE_FAST(seen)
      1340 STORE_FAST(n)  1342 CALL(1)  1350 POP_TOP
 59   agent.reconcile(services, plan)
      1352 LOAD_FAST_BORROW(agent)  1354 LOAD_ATTR(reconcile + NULL|self)  1374 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      1376 CALL(2)  1384 POP_TOP
 60   publish(db, agent, plan)
      1386 LOAD_GLOBAL(publish + NULL)  1396 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      1398 LOAD_FAST_BORROW(plan)  1400 CALL(3)  1408 POP_TOP
 61   wait(0.2)
      1410 LOAD_FAST_BORROW(wait)  1412 PUSH_NULL  1414 LOAD_CONST(0.2)  1416 CALL(1)
      1424 POP_TOP  1426 JUMP_BACKWARD(to 1028)
 50   while not stopped:
      1430 NOP
 63   publish(db, agent, {})
      1432 LOAD_GLOBAL(publish + NULL)  1442 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      1444 BUILD_MAP(0)  1446 CALL(3)  1454 POP_TOP  1456 NOP
 48   with child_events() as wait, closing(Agent(delegation, args.namespaces)) as agent:
      1458 LOAD_CONST(None)  1460 LOAD_CONST(None)  1462 LOAD_CONST(None)  1464 CALL(3)
      1472 POP_TOP
 48   with child_events() as wait, closing(Agent(delegation, args.namespaces)) as agent:
      1474 LOAD_CONST(None)  1476 LOAD_CONST(None)  1478 LOAD_CONST(None)  1480 CALL(3)
      1488 POP_TOP
 40   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1490 LOAD_CONST(None)  1492 LOAD_CONST(None)  1494 LOAD_CONST(None)  1496 CALL(3)
      1504 POP_TOP
 40   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1506 LOAD_CONST(None)  1508 LOAD_CONST(None)  1510 LOAD_CONST(None)  1512 CALL(3)
      1520 POP_TOP  1522 LOAD_CONST(None)  1524 RETURN_VALUE
  -   (compiler-generated)
      1526 SWAP(2)  1528 POP_TOP
 58   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1530 SWAP(4)  1532 STORE_FAST(ports)  1534 STORE_FAST(seen)  1536 STORE_FAST(n)
      1538 RERAISE(0)
  -   (compiler-generated)
      1540 PUSH_EXC_INFO
 63   publish(db, agent, {})
      1542 LOAD_GLOBAL(publish + NULL)  1552 LOAD_FAST_LOAD_FAST(db, agent)  1554 BUILD_MAP(0)
      1556 CALL(3)  1564 POP_TOP  1566 RERAISE(0)
  -   (compiler-generated)
      1568 COPY(3)  1570 POP_EXCEPT  1572 RERAISE(1)
 48   with child_events() as wait, closing(Agent(delegation, args.namespaces)) as agent:
      1574 PUSH_EXC_INFO  1576 WITH_EXCEPT_START  1578 TO_BOOL  1586 POP_JUMP_IF_TRUE(to 1594)
      1590 NOT_TAKEN  1592 RERAISE(2)
 48   with child_events() as wait, closing(Agent(delegation, args.namespaces)) as agent:
      1594 POP_TOP  1596 POP_EXCEPT  1598 POP_TOP  1600 POP_TOP  1602 POP_TOP  1604 JUMP_BACKWARD_NO_INTERRUPT(to 1474)
  -   (compiler-generated)
      1606 COPY(3)  1608 POP_EXCEPT  1610 RERAISE(1)
 48   with child_events() as wait, closing(Agent(delegation, args.namespaces)) as agent:
      1612 PUSH_EXC_INFO  1614 WITH_EXCEPT_START  1616 TO_BOOL  1624 POP_JUMP_IF_TRUE(to 1632)
      1628 NOT_TAKEN  1630 RERAISE(2)
 48   with child_events() as wait, closing(Agent(delegation, args.namespaces)) as agent:
      1632 POP_TOP  1634 POP_EXCEPT  1636 POP_TOP  1638 POP_TOP  1640 POP_TOP  1642 JUMP_BACKWARD_NO_INTERRUPT(to 1490)
  -   (compiler-generated)
      1644 COPY(3)  1646 POP_EXCEPT  1648 RERAISE(1)
 40   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1650 PUSH_EXC_INFO  1652 WITH_EXCEPT_START  1654 TO_BOOL  1662 POP_JUMP_IF_TRUE(to 1670)
      1666 NOT_TAKEN  1668 RERAISE(2)
 40   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1670 POP_TOP  1672 POP_EXCEPT  1674 POP_TOP  1676 POP_TOP  1678 POP_TOP  1680 JUMP_BACKWARD_NO_INTERRUPT(to 1506)
  -   (compiler-generated)
      1682 COPY(3)  1684 POP_EXCEPT  1686 RERAISE(1)
 40   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1688 PUSH_EXC_INFO  1690 WITH_EXCEPT_START  1692 TO_BOOL  1700 POP_JUMP_IF_TRUE(to 1708)
      1704 NOT_TAKEN  1706 RERAISE(2)
 40   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1708 POP_TOP  1710 POP_EXCEPT  1712 POP_TOP  1714 POP_TOP  1716 POP_TOP  1718 LOAD_CONST(None)
      1720 RETURN_VALUE
  -   (compiler-generated)
      1722 COPY(3)  1724 POP_EXCEPT  1726 RERAISE(1)
```

#### `main.<locals>.<lambda>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 47   signal.signal(sig, lambda *_: stopped.append(True))
      2 RESUME(0)  4 LOAD_DEREF(stopped)  6 LOAD_ATTR(append + NULL|self)  26 LOAD_CONST(True)
      28 CALL(1)  36 RETURN_VALUE
```

### `test_process.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)
  2   import select
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(select)  16 STORE_NAME(select)
  3   import signal
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(signal)  24 STORE_NAME(signal)
  4   import sys
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(sys)  32 STORE_NAME(sys)
  5   import time
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(time)  40 STORE_NAME(time)
  6   import unittest
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(None)  46 IMPORT_NAME(unittest)  48 STORE_NAME(unittest)
  8   from minikube_py.agent.process import spawn, stop
      50 LOAD_SMALL_INT(0)  52 LOAD_CONST(('spawn', 'stop'))  54 IMPORT_NAME(minikube_py.agent.process)
      56 IMPORT_FROM(spawn)  58 STORE_NAME(spawn)  60 IMPORT_FROM(stop)  62 STORE_NAME(stop)
      64 POP_TOP
 11   class ProcessTest(unittest.TestCase):
      66 LOAD_BUILD_CLASS  68 PUSH_NULL  70 LOAD_CONST(ProcessTest)  72 MAKE_FUNCTION
      74 LOAD_CONST('ProcessTest')  76 LOAD_NAME(unittest)  78 LOAD_ATTR(TestCase)
      98 CALL(3)  106 STORE_NAME(ProcessTest)  108 LOAD_CONST(None)  110 RETURN_VALUE
```

#### `ProcessTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 11   class ProcessTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('ProcessTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(11)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 12   def test_worker(self):
      20 LOAD_CONST(test_worker)  22 MAKE_FUNCTION  24 STORE_NAME(test_worker)
 24   def test_escalation(self):
      26 LOAD_CONST(test_escalation)  28 MAKE_FUNCTION  30 STORE_NAME(test_escalation)
 45   def test_wakeup(self):
      32 LOAD_CONST(test_wakeup)  34 MAKE_FUNCTION  36 STORE_NAME(test_wakeup)  38 LOAD_CONST(())
      40 STORE_NAME(__static_attributes__)  42 LOAD_FAST_BORROW(__classdict__)  44 STORE_NAME(__classdictcell__)
      46 LOAD_CONST(None)  48 RETURN_VALUE
```

#### `ProcessTest.test_worker`

```text
 12   def test_worker(self):
      0 RESUME(0)
 13   pid, output = spawn([sys.executable, "-m", "minikube_py.demo_svc.worker"])
      2 LOAD_GLOBAL(spawn + NULL)  12 LOAD_GLOBAL(sys)  22 LOAD_ATTR(executable)  42 LOAD_CONST('-m')
      44 LOAD_CONST('minikube_py.demo_svc.worker')  46 BUILD_LIST(3)  48 CALL(1)  56 UNPACK_SEQUENCE(2)
      60 STORE_FAST_STORE_FAST(pid, output)
 14   with output:
      62 LOAD_FAST(output)  64 COPY(1)  66 LOAD_SPECIAL(__exit__)  68 SWAP(2)  70 SWAP(3)
      72 LOAD_SPECIAL(__enter__)  74 CALL(0)  82 POP_TOP
 15   try:
      84 NOP
 16   self.assertTrue(select.select([output], [], [], 5)[0])
      86 LOAD_FAST_BORROW(self)  88 LOAD_ATTR(assertTrue + NULL|self)  108 LOAD_GLOBAL(select)
      118 LOAD_ATTR(select)  138 PUSH_NULL  140 LOAD_FAST_BORROW(output)  142 BUILD_LIST(1)
      144 BUILD_LIST(0)  146 BUILD_LIST(0)  148 LOAD_SMALL_INT(5)  150 CALL(4)  158 LOAD_SMALL_INT(0)
      160 BINARY_OP([])  172 CALL(1)  180 POP_TOP
 17   self.assertIn(int(output.readline()), range(1, 65536))
      182 LOAD_FAST_BORROW(self)  184 LOAD_ATTR(assertIn + NULL|self)  204 LOAD_GLOBAL(int + NULL)
      214 LOAD_FAST_BORROW(output)  216 LOAD_ATTR(readline + NULL|self)  236 CALL(0)
      244 CALL(1)  252 LOAD_GLOBAL(range + NULL)  262 LOAD_SMALL_INT(1)  264 LOAD_CONST(65536)
      266 CALL(2)  274 CALL(2)  282 POP_TOP
 19   code = stop(pid)
      284 LOAD_GLOBAL(stop + NULL)  294 LOAD_FAST_BORROW(pid)  296 CALL(1)  304 STORE_FAST(code)
      306 NOP
 14   with output:
      308 LOAD_CONST(None)  310 LOAD_CONST(None)  312 LOAD_CONST(None)  314 CALL(3)
      322 POP_TOP
 20   self.assertEqual(code, -signal.SIGTERM)
      324 LOAD_FAST_BORROW(self)  326 LOAD_ATTR(assertEqual + NULL|self)  346 LOAD_FAST_CHECK(code)
      348 LOAD_GLOBAL(signal)  358 LOAD_ATTR(SIGTERM)  378 UNARY_NEGATIVE  380 CALL(2)
      388 POP_TOP
 21   with self.assertRaises(ChildProcessError):
      390 LOAD_FAST_BORROW(self)  392 LOAD_ATTR(assertRaises + NULL|self)  412 LOAD_GLOBAL(ChildProcessError)
      422 CALL(1)  430 COPY(1)  432 LOAD_SPECIAL(__exit__)  434 SWAP(2)  436 SWAP(3)  438 LOAD_SPECIAL(__enter__)
      440 CALL(0)  448 POP_TOP
 22   os.waitpid(pid, os.WNOHANG)
      450 LOAD_GLOBAL(os)  460 LOAD_ATTR(waitpid)  480 PUSH_NULL  482 LOAD_FAST_BORROW(pid)
      484 LOAD_GLOBAL(os)  494 LOAD_ATTR(WNOHANG)  514 CALL(2)  522 POP_TOP
 21   with self.assertRaises(ChildProcessError):
      524 LOAD_CONST(None)  526 LOAD_CONST(None)  528 LOAD_CONST(None)  530 CALL(3)
      538 POP_TOP  540 LOAD_CONST(None)  542 RETURN_VALUE
  -   (compiler-generated)
      544 PUSH_EXC_INFO
 19   code = stop(pid)
      546 LOAD_GLOBAL(stop + NULL)  556 LOAD_FAST(pid)  558 CALL(1)  566 STORE_FAST(code)
      568 RERAISE(0)
  -   (compiler-generated)
      570 COPY(3)  572 POP_EXCEPT  574 RERAISE(1)
 14   with output:
      576 PUSH_EXC_INFO  578 WITH_EXCEPT_START  580 TO_BOOL  588 POP_JUMP_IF_TRUE(to 596)
      592 NOT_TAKEN  594 RERAISE(2)
 14   with output:
      596 POP_TOP  598 POP_EXCEPT  600 POP_TOP  602 POP_TOP  604 POP_TOP  606 JUMP_BACKWARD_NO_INTERRUPT(to 324)
  -   (compiler-generated)
      608 COPY(3)  610 POP_EXCEPT  612 RERAISE(1)
 21   with self.assertRaises(ChildProcessError):
      614 PUSH_EXC_INFO  616 WITH_EXCEPT_START  618 TO_BOOL  626 POP_JUMP_IF_TRUE(to 634)
      630 NOT_TAKEN  632 RERAISE(2)
 21   with self.assertRaises(ChildProcessError):
      634 POP_TOP  636 POP_EXCEPT  638 POP_TOP  640 POP_TOP  642 POP_TOP  644 LOAD_CONST(None)
      646 RETURN_VALUE
  -   (compiler-generated)
      648 COPY(3)  650 POP_EXCEPT  652 RERAISE(1)
```

#### `ProcessTest.test_escalation`

```text
 24   def test_escalation(self):
      0 RESUME(0)
 25   program = """
      2 LOAD_CONST('\nimport signal\nsignal.signal(signal.SIGTERM, signal.SIG_IGN)\nprint("ready", flush=True)\nsignal.pause()\n')
      4 STORE_FAST(program)
 31   pid, output = spawn([sys.executable, "-c", program])
      6 LOAD_GLOBAL(spawn + NULL)  16 LOAD_GLOBAL(sys)  26 LOAD_ATTR(executable)  46 LOAD_CONST('-c')
      48 LOAD_FAST_BORROW(program)  50 BUILD_LIST(3)  52 CALL(1)  60 UNPACK_SEQUENCE(2)
      64 STORE_FAST_STORE_FAST(pid, output)
 32   with output:
      66 LOAD_FAST(output)  68 COPY(1)  70 LOAD_SPECIAL(__exit__)  72 SWAP(2)  74 SWAP(3)
      76 LOAD_SPECIAL(__enter__)  78 CALL(0)  86 POP_TOP
 33   try:
      88 NOP
 34   self.assertTrue(select.select([output], [], [], 5)[0])
      90 LOAD_FAST_BORROW(self)  92 LOAD_ATTR(assertTrue + NULL|self)  112 LOAD_GLOBAL(select)
      122 LOAD_ATTR(select)  142 PUSH_NULL  144 LOAD_FAST_BORROW(output)  146 BUILD_LIST(1)
      148 BUILD_LIST(0)  150 BUILD_LIST(0)  152 LOAD_SMALL_INT(5)  154 CALL(4)  162 LOAD_SMALL_INT(0)
      164 BINARY_OP([])  176 CALL(1)  184 POP_TOP
 35   self.assertEqual(output.readline(), b"ready\n")
      186 LOAD_FAST_BORROW(self)  188 LOAD_ATTR(assertEqual + NULL|self)  208 LOAD_FAST_BORROW(output)
      210 LOAD_ATTR(readline + NULL|self)  230 CALL(0)  238 LOAD_CONST(b'ready\n')
      240 CALL(2)  248 POP_TOP
 37   start = time.monotonic_ns()
      250 LOAD_GLOBAL(time)  260 LOAD_ATTR(monotonic_ns)  280 PUSH_NULL  282 CALL(0)
      290 STORE_FAST(start)
 38   code = stop(pid, grace=0.03)
      292 LOAD_GLOBAL(stop + NULL)  302 LOAD_FAST_BORROW(pid)  304 LOAD_CONST(0.03)
      306 LOAD_CONST(('grace',))  308 CALL_KW(2)  316 STORE_FAST(code)
 39   elapsed = time.monotonic_ns() - start
      318 LOAD_GLOBAL(time)  328 LOAD_ATTR(monotonic_ns)  348 PUSH_NULL  350 CALL(0)
      358 LOAD_FAST_BORROW(start)  360 BINARY_OP(-)  372 STORE_FAST(elapsed)  374 NOP
 32   with output:
      376 LOAD_CONST(None)  378 LOAD_CONST(None)  380 LOAD_CONST(None)  382 CALL(3)
      390 POP_TOP
 40   self.assertEqual(code, -signal.SIGKILL)
      392 LOAD_FAST_BORROW(self)  394 LOAD_ATTR(assertEqual + NULL|self)  414 LOAD_FAST_CHECK(code)
      416 LOAD_GLOBAL(signal)  426 LOAD_ATTR(SIGKILL)  446 UNARY_NEGATIVE  448 CALL(2)
      456 POP_TOP
 41   self.assertGreaterEqual(elapsed, 30_000_000)
      458 LOAD_FAST_BORROW(self)  460 LOAD_ATTR(assertGreaterEqual + NULL|self)
      480 LOAD_FAST_CHECK(elapsed)  482 LOAD_CONST(30000000)  484 CALL(2)  492 POP_TOP
 42   with self.assertRaises(ChildProcessError):
      494 LOAD_FAST_BORROW(self)  496 LOAD_ATTR(assertRaises + NULL|self)  516 LOAD_GLOBAL(ChildProcessError)
      526 CALL(1)  534 COPY(1)  536 LOAD_SPECIAL(__exit__)  538 SWAP(2)  540 SWAP(3)  542 LOAD_SPECIAL(__enter__)
      544 CALL(0)  552 POP_TOP
 43   os.waitpid(pid, os.WNOHANG)
      554 LOAD_GLOBAL(os)  564 LOAD_ATTR(waitpid)  584 PUSH_NULL  586 LOAD_FAST_BORROW(pid)
      588 LOAD_GLOBAL(os)  598 LOAD_ATTR(WNOHANG)  618 CALL(2)  626 POP_TOP
 42   with self.assertRaises(ChildProcessError):
      628 LOAD_CONST(None)  630 LOAD_CONST(None)  632 LOAD_CONST(None)  634 CALL(3)
      642 POP_TOP  644 LOAD_CONST(None)  646 RETURN_VALUE
  -   (compiler-generated)
      648 PUSH_EXC_INFO
 37   start = time.monotonic_ns()
      650 LOAD_GLOBAL(time)  660 LOAD_ATTR(monotonic_ns)  680 PUSH_NULL  682 CALL(0)
      690 STORE_FAST(start)
 38   code = stop(pid, grace=0.03)
      692 LOAD_GLOBAL(stop + NULL)  702 LOAD_FAST(pid)  704 LOAD_CONST(0.03)  706 LOAD_CONST(('grace',))
      708 CALL_KW(2)  716 STORE_FAST(code)
 39   elapsed = time.monotonic_ns() - start
      718 LOAD_GLOBAL(time)  728 LOAD_ATTR(monotonic_ns)  748 PUSH_NULL  750 CALL(0)
      758 LOAD_FAST(start)  760 BINARY_OP(-)  772 STORE_FAST(elapsed)  774 RERAISE(0)
  -   (compiler-generated)
      776 COPY(3)  778 POP_EXCEPT  780 RERAISE(1)
 32   with output:
      782 PUSH_EXC_INFO  784 WITH_EXCEPT_START  786 TO_BOOL  794 POP_JUMP_IF_TRUE(to 802)
      798 NOT_TAKEN  800 RERAISE(2)
 32   with output:
      802 POP_TOP  804 POP_EXCEPT  806 POP_TOP  808 POP_TOP  810 POP_TOP  812 JUMP_BACKWARD_NO_INTERRUPT(to 392)
  -   (compiler-generated)
      814 COPY(3)  816 POP_EXCEPT  818 RERAISE(1)
 42   with self.assertRaises(ChildProcessError):
      820 PUSH_EXC_INFO  822 WITH_EXCEPT_START  824 TO_BOOL  832 POP_JUMP_IF_TRUE(to 840)
      836 NOT_TAKEN  838 RERAISE(2)
 42   with self.assertRaises(ChildProcessError):
      840 POP_TOP  842 POP_EXCEPT  844 POP_TOP  846 POP_TOP  848 POP_TOP  850 LOAD_CONST(None)
      852 RETURN_VALUE
  -   (compiler-generated)
      854 COPY(3)  856 POP_EXCEPT  858 RERAISE(1)
```

#### `ProcessTest.test_wakeup`

```text
 45   def test_wakeup(self):
      0 RESUME(0)
 46   from minikube_py.agent.events import child_events
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(('child_events',))  6 IMPORT_NAME(minikube_py.agent.events)
      8 IMPORT_FROM(child_events)  10 STORE_FAST(child_events)  12 POP_TOP
 47   from minikube_py.agent.process import reap
      14 LOAD_SMALL_INT(0)  16 LOAD_CONST(('reap',))  18 IMPORT_NAME(minikube_py.agent.process)
      20 IMPORT_FROM(reap)  22 STORE_FAST(reap)  24 POP_TOP
 49   previous = signal.getsignal(signal.SIGCHLD)
      26 LOAD_GLOBAL(signal)  36 LOAD_ATTR(getsignal)  56 PUSH_NULL  58 LOAD_GLOBAL(signal)
      68 LOAD_ATTR(SIGCHLD)  88 CALL(1)  96 STORE_FAST(previous)
 50   with child_events() as wait:
      98 LOAD_FAST_BORROW(child_events)  100 PUSH_NULL  102 CALL(0)  110 COPY(1)  112 LOAD_SPECIAL(__exit__)
      114 SWAP(2)  116 SWAP(3)  118 LOAD_SPECIAL(__enter__)  120 CALL(0)  128 STORE_FAST(wait)
 51   self.assertFalse(wait(0))
      130 LOAD_FAST_BORROW(self)  132 LOAD_ATTR(assertFalse + NULL|self)  152 LOAD_FAST_BORROW(wait)
      154 PUSH_NULL  156 LOAD_SMALL_INT(0)  158 CALL(1)  166 CALL(1)  174 POP_TOP
 52   pid, output = spawn(["/usr/bin/true"])
      176 LOAD_GLOBAL(spawn + NULL)  186 LOAD_CONST('/usr/bin/true')  188 BUILD_LIST(1)
      190 CALL(1)  198 UNPACK_SEQUENCE(2)  202 STORE_FAST_STORE_FAST(pid, output)
 53   output.close()
      204 LOAD_FAST_BORROW(output)  206 LOAD_ATTR(close + NULL|self)  226 CALL(0)
      234 POP_TOP
 54   try:
      236 NOP
 55   self.assertTrue(wait(2))
      238 LOAD_FAST_BORROW(self)  240 LOAD_ATTR(assertTrue + NULL|self)  260 LOAD_FAST_BORROW(wait)
      262 PUSH_NULL  264 LOAD_SMALL_INT(2)  266 CALL(1)  274 CALL(1)  282 POP_TOP
 57   self.assertEqual(reap(pid), 0)
      284 LOAD_FAST_BORROW(self)  286 LOAD_ATTR(assertEqual + NULL|self)  306 LOAD_FAST_BORROW(reap)
      308 PUSH_NULL  310 LOAD_FAST_BORROW(pid)  312 CALL(1)  320 LOAD_SMALL_INT(0)  322 CALL(2)
      330 POP_TOP  332 NOP
 50   with child_events() as wait:
      334 LOAD_CONST(None)  336 LOAD_CONST(None)  338 LOAD_CONST(None)  340 CALL(3)
      348 POP_TOP
 58   self.assertEqual(signal.getsignal(signal.SIGCHLD), previous)
      350 LOAD_FAST_BORROW(self)  352 LOAD_ATTR(assertEqual + NULL|self)  372 LOAD_GLOBAL(signal)
      382 LOAD_ATTR(getsignal)  402 PUSH_NULL  404 LOAD_GLOBAL(signal)  414 LOAD_ATTR(SIGCHLD)
      434 CALL(1)  442 LOAD_FAST_BORROW(previous)  444 CALL(2)  452 POP_TOP  454 LOAD_CONST(None)
      456 RETURN_VALUE
  -   (compiler-generated)
      458 PUSH_EXC_INFO
 57   self.assertEqual(reap(pid), 0)
      460 LOAD_FAST(self)  462 LOAD_ATTR(assertEqual + NULL|self)  482 LOAD_FAST(reap)
      484 PUSH_NULL  486 LOAD_FAST(pid)  488 CALL(1)  496 LOAD_SMALL_INT(0)  498 CALL(2)
      506 POP_TOP  508 RERAISE(0)
  -   (compiler-generated)
      510 COPY(3)  512 POP_EXCEPT  514 RERAISE(1)
 50   with child_events() as wait:
      516 PUSH_EXC_INFO  518 WITH_EXCEPT_START  520 TO_BOOL  528 POP_JUMP_IF_TRUE(to 536)
      532 NOT_TAKEN  534 RERAISE(2)
 50   with child_events() as wait:
      536 POP_TOP  538 POP_EXCEPT  540 POP_TOP  542 POP_TOP  544 POP_TOP  546 JUMP_BACKWARD_NO_INTERRUPT(to 350)
  -   (compiler-generated)
      548 COPY(3)  550 POP_EXCEPT  552 RERAISE(1)
```
