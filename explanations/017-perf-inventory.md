# 017 — Publish the running inventory

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `89c2470`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/017-perf-inventory.md`.

- `minikube_py/agent/run.py` at blob `2c087beee71a499b0dc2f10ea685d102ce107974`

`python3 -m minikube_py.agent.run --db PATH` with the CLI sequence below reported three, one and zero ready workers. PID 3271685 kept port 35289 until scale-to-zero. An in-memory three-slot snapshot averaged 15.42 µs.

Apply demo.json, start the agent on the same file and wait for
`SELECT data FROM inventory` to show three ready entries. Repeat after
`scale demo 1` and `scale demo 0`, then send TERM to the agent. The host
test exited cleanly. No cgroups were requested for this run.

Timing below covers building and publishing three entries before startup,
using SQLite in memory. JSON encoding and memory grow with the slot count.
A file-backed database adds locking, journal writes and synchronization.
Health probes, the polling sleep and child launch are excluded.

[Step-by-step explanation](017-explain-inventory.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 1,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 1000 -s 'from minikube_py.agent.run import connect,Agent,publish; db=connect(":memory:"); db.execute("CREATE TABLE inventory(id INTEGER PRIMARY KEY,updated REAL,data TEXT)"); agent=Agent(); plan={("demo",i):i for i in range(3)}' 'publish(db,agent,plan)'
```

Batch times in ns were 12925645, 14982497, 19024176, 19106967, 13578290, 14493121, 14773637, 15203020, 14689887.

- Mean = 138,777,240 / 9,000 = **15,419.69 ns/op**.
- Idealized local target = fastest batch / 1,000 = **12,925.65 ns/op**.
  Gap = 2,494.05 ns/op or 19.30%.
- Practical target = third fastest batch / 1,000 = **14,493.12 ns/op**.
  Gap = 926.57 ns/op or 6.39%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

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
 10   from minikube_py.controlplane.scheduler import place
      82 LOAD_SMALL_INT(0)  84 LOAD_CONST(('place',))  86 IMPORT_NAME(minikube_py.controlplane.scheduler)
      88 IMPORT_FROM(place)  90 STORE_NAME(place)  92 POP_TOP
 11   from minikube_py.isolation.cgroup import delegated_root
      94 LOAD_SMALL_INT(0)  96 LOAD_CONST(('delegated_root',))  98 IMPORT_NAME(minikube_py.isolation.cgroup)
      100 IMPORT_FROM(delegated_root)  102 STORE_NAME(delegated_root)  104 POP_TOP
 13   def publish(db, agent, plan):
      106 LOAD_CONST(publish)  108 MAKE_FUNCTION  110 STORE_NAME(publish)
 25   def main():
      112 LOAD_CONST(main)  114 MAKE_FUNCTION  116 STORE_NAME(main)
 48   if __name__ == "__main__":
      118 LOAD_NAME(__name__)  120 LOAD_CONST('__main__')  122 COMPARE_OP(bool(==))
      126 POP_JUMP_IF_FALSE(to 150)  130 NOT_TAKEN
 49   main()
      132 LOAD_NAME(main)  134 PUSH_NULL  136 CALL(0)  144 POP_TOP  146 LOAD_CONST(None)
      148 RETURN_VALUE
 48   if __name__ == "__main__":
      150 LOAD_CONST(None)  152 RETURN_VALUE
```

#### `publish`

```text
 13   def publish(db, agent, plan):
      0 RESUME(0)
 14   rows = []
      2 BUILD_LIST(0)  4 STORE_FAST(rows)
 15   for key, bucket in plan.items():
      6 LOAD_FAST_BORROW(plan)  8 LOAD_ATTR(items + NULL|self)  28 CALL(0)  36 GET_ITER
 15   for key, bucket in plan.items():
      38 FOR_ITER(to 350)  42 UNPACK_SEQUENCE(2)  46 STORE_FAST_STORE_FAST(key, bucket)
 16   worker = agent.workers.get(key)
      48 LOAD_FAST_BORROW(agent)  50 LOAD_ATTR(workers)  70 LOAD_ATTR(get + NULL|self)
      90 LOAD_FAST_BORROW(key)  92 CALL(1)  100 STORE_FAST(worker)
 17   info = dict(name=key[0], slot=key[1], bucket=bucket, ready=False)
      102 LOAD_GLOBAL(dict + NULL)  112 LOAD_FAST_BORROW(key)  114 LOAD_SMALL_INT(0)
      116 BINARY_OP([])  128 LOAD_FAST_BORROW(key)  130 LOAD_SMALL_INT(1)  132 BINARY_OP([])
      144 LOAD_FAST_BORROW(bucket)  146 LOAD_CONST(False)  148 LOAD_CONST(('name', 'slot', 'bucket', 'ready'))
      150 CALL_KW(4)  158 STORE_FAST(info)
 18   if worker:
      160 LOAD_FAST_BORROW(worker)  162 TO_BOOL  170 POP_JUMP_IF_FALSE(to 312)  174 NOT_TAKEN
 19   info.update(pid=worker.pid, port=worker.port, version=worker.spec["version"],
      176 LOAD_FAST_BORROW(info)  178 LOAD_ATTR(update + NULL|self)  198 LOAD_FAST_BORROW(worker)
      200 LOAD_ATTR(pid)  220 LOAD_FAST_BORROW(worker)  222 LOAD_ATTR(port)  242 LOAD_FAST_BORROW(worker)
      244 LOAD_ATTR(spec)  264 LOAD_CONST('version')  266 BINARY_OP([])
 20   ready=worker.ready)
      278 LOAD_FAST_BORROW(worker)  280 LOAD_ATTR(ready)
 19   info.update(pid=worker.pid, port=worker.port, version=worker.spec["version"],
      300 LOAD_CONST(('pid', 'port', 'version', 'ready'))  302 CALL_KW(4)  310 POP_TOP
 21   rows.append(info)
      312 LOAD_FAST_BORROW(rows)  314 LOAD_ATTR(append + NULL|self)  334 LOAD_FAST_BORROW(info)
      336 CALL(1)  344 POP_TOP  346 JUMP_BACKWARD(to 38)
 15   for key, bucket in plan.items():
      350 END_FOR  352 POP_ITER
 22   with db:
      354 LOAD_FAST_BORROW(db)  356 COPY(1)  358 LOAD_SPECIAL(__exit__)  360 SWAP(2)
      362 SWAP(3)  364 LOAD_SPECIAL(__enter__)  366 CALL(0)  374 POP_TOP
 23   db.execute("REPLACE INTO inventory VALUES (1,?,?)", (time.time(), json.dumps(rows)))
      376 LOAD_FAST_BORROW(db)  378 LOAD_ATTR(execute + NULL|self)  398 LOAD_CONST('REPLACE INTO inventory VALUES (1,?,?)')
      400 LOAD_GLOBAL(time)  410 LOAD_ATTR(time)  430 PUSH_NULL  432 CALL(0)  440 LOAD_GLOBAL(json)
      450 LOAD_ATTR(dumps)  470 PUSH_NULL  472 LOAD_FAST_BORROW(rows)  474 CALL(1)  482 BUILD_TUPLE(2)
      484 CALL(2)  492 POP_TOP
 22   with db:
      494 LOAD_CONST(None)  496 LOAD_CONST(None)  498 LOAD_CONST(None)  500 CALL(3)
      508 POP_TOP  510 LOAD_CONST(None)  512 RETURN_VALUE  514 PUSH_EXC_INFO  516 WITH_EXCEPT_START
      518 TO_BOOL  526 POP_JUMP_IF_TRUE(to 534)  530 NOT_TAKEN  532 RERAISE(2)
 22   with db:
      534 POP_TOP  536 POP_EXCEPT  538 POP_TOP  540 POP_TOP  542 POP_TOP  544 LOAD_CONST(None)
      546 RETURN_VALUE
  -   (compiler-generated)
      548 COPY(3)  550 POP_EXCEPT  552 RERAISE(1)
```

#### `main`

```text
  -   (compiler-generated)
      0 MAKE_CELL(stopped)
 25   def main():
      2 RESUME(0)
 26   parser = argparse.ArgumentParser()
      4 LOAD_GLOBAL(argparse)  14 LOAD_ATTR(ArgumentParser)  34 PUSH_NULL  36 CALL(0)
      44 STORE_FAST(parser)
 27   parser.add_argument("--db", default="cluster.db")
      46 LOAD_FAST_BORROW(parser)  48 LOAD_ATTR(add_argument + NULL|self)  68 LOAD_CONST('--db')
      70 LOAD_CONST('cluster.db')  72 LOAD_CONST(('default',))  74 CALL_KW(2)  82 POP_TOP
 28   parser.add_argument("--cgroups", action="store_true")
      84 LOAD_FAST_BORROW(parser)  86 LOAD_ATTR(add_argument + NULL|self)  106 LOAD_CONST('--cgroups')
      108 LOAD_CONST('store_true')  110 LOAD_CONST(('action',))  112 CALL_KW(2)  120 POP_TOP
 29   args = parser.parse_args()
      122 LOAD_FAST_BORROW(parser)  124 LOAD_ATTR(parse_args + NULL|self)  144 CALL(0)
      152 STORE_FAST(args)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      154 LOAD_GLOBAL(open + NULL)  164 LOAD_FAST_BORROW(args)  166 LOAD_ATTR(db)
      186 LOAD_CONST('.lock')  188 BINARY_OP(+)  200 LOAD_CONST('a')  202 CALL(2)  210 COPY(1)
      212 LOAD_SPECIAL(__exit__)  214 SWAP(2)  216 SWAP(3)  218 LOAD_SPECIAL(__enter__)
      220 CALL(0)  228 STORE_FAST(lock)  230 LOAD_GLOBAL(closing + NULL)  240 LOAD_GLOBAL(connect + NULL)
      250 LOAD_FAST_BORROW(args)  252 LOAD_ATTR(db)  272 CALL(1)  280 CALL(1)  288 COPY(1)
      290 LOAD_SPECIAL(__exit__)  292 SWAP(2)  294 SWAP(3)  296 LOAD_SPECIAL(__enter__)
      298 CALL(0)  306 STORE_FAST(db)
 31   fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
      308 LOAD_GLOBAL(fcntl)  318 LOAD_ATTR(flock)  338 PUSH_NULL  340 LOAD_FAST_BORROW(lock)
      342 LOAD_GLOBAL(fcntl)  352 LOAD_ATTR(LOCK_EX)  372 LOAD_GLOBAL(fcntl)  382 LOAD_ATTR(LOCK_NB)
      402 BINARY_OP(|)  414 CALL(2)  422 POP_TOP
 32   db.execute("CREATE TABLE IF NOT EXISTS inventory(id INTEGER PRIMARY KEY, updated REAL, data TEXT)")
      424 LOAD_FAST_BORROW(db)  426 LOAD_ATTR(execute + NULL|self)  446 LOAD_CONST('CREATE TABLE IF NOT EXISTS inventory(id INTEGER PRIMARY KEY, updated REAL, data TEXT)')
      448 CALL(1)  456 POP_TOP
 33   delegation = delegated_root() if args.cgroups else None
      458 LOAD_FAST_BORROW(args)  460 LOAD_ATTR(cgroups)  480 TO_BOOL  488 POP_JUMP_IF_FALSE(to 514)
      492 NOT_TAKEN  494 LOAD_GLOBAL(delegated_root + NULL)  504 CALL(0)  512 JUMP_FORWARD(to 516)
 33   delegation = delegated_root() if args.cgroups else None
      514 LOAD_CONST(None)
 33   delegation = delegated_root() if args.cgroups else None
      516 STORE_FAST(delegation)
 34   stopped = []
      518 BUILD_LIST(0)  520 STORE_DEREF(stopped)
 35   for sig in (signal.SIGTERM, signal.SIGINT):
      522 LOAD_GLOBAL(signal)  532 LOAD_ATTR(SIGTERM)  552 LOAD_GLOBAL(signal)  562 LOAD_ATTR(SIGINT)
      582 BUILD_TUPLE(2)  584 GET_ITER
 35   for sig in (signal.SIGTERM, signal.SIGINT):
      586 FOR_ITER(to 650)  590 STORE_FAST(sig)
 36   signal.signal(sig, lambda *_: stopped.append(True))
      592 LOAD_GLOBAL(signal)  602 LOAD_ATTR(signal)  622 PUSH_NULL  624 LOAD_FAST_BORROW(sig)
      626 LOAD_FAST_BORROW(stopped)  628 BUILD_TUPLE(1)  630 LOAD_CONST(<lambda>)
      632 MAKE_FUNCTION  634 SET_FUNCTION_ATTRIBUTE(closure)  636 CALL(2)  644 POP_TOP
      646 JUMP_BACKWARD(to 586)
 35   for sig in (signal.SIGTERM, signal.SIGINT):
      650 END_FOR  652 POP_ITER
 37   with closing(Agent(delegation)) as agent:
      654 LOAD_GLOBAL(closing + NULL)  664 LOAD_GLOBAL(Agent + NULL)  674 LOAD_FAST_BORROW(delegation)
      676 CALL(1)  684 CALL(1)  692 COPY(1)  694 LOAD_SPECIAL(__exit__)  696 SWAP(2)  698 SWAP(3)
      700 LOAD_SPECIAL(__enter__)  702 CALL(0)  710 STORE_FAST(agent)
 38   try:
      712 NOP
 39   while not stopped:
      714 LOAD_DEREF(stopped)  716 TO_BOOL  724 POP_JUMP_IF_TRUE(to 898)  728 NOT_TAKEN
 40   services = specs(db)
      730 LOAD_GLOBAL(specs + NULL)  740 LOAD_FAST_BORROW(db)  742 CALL(1)  750 STORE_FAST(services)
 41   plan = place(services, [(100, 256)] * 10)
      752 LOAD_GLOBAL(place + NULL)  762 LOAD_FAST_BORROW(services)  764 LOAD_CONST((100, 256))
      766 BUILD_LIST(1)  768 LOAD_SMALL_INT(10)  770 BINARY_OP(*)  782 CALL(2)  790 STORE_FAST(plan)
 42   agent.reconcile(services, plan)
      792 LOAD_FAST_BORROW(agent)  794 LOAD_ATTR(reconcile + NULL|self)  814 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      816 CALL(2)  824 POP_TOP
 43   publish(db, agent, plan)
      826 LOAD_GLOBAL(publish + NULL)  836 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      838 LOAD_FAST_BORROW(plan)  840 CALL(3)  848 POP_TOP
 44   time.sleep(0.2)
      850 LOAD_GLOBAL(time)  860 LOAD_ATTR(sleep)  880 PUSH_NULL  882 LOAD_CONST(0.2)
      884 CALL(1)  892 POP_TOP  894 JUMP_BACKWARD(to 714)
 39   while not stopped:
      898 NOP
 46   publish(db, agent, {})
      900 LOAD_GLOBAL(publish + NULL)  910 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      912 BUILD_MAP(0)  914 CALL(3)  922 POP_TOP  924 NOP
 37   with closing(Agent(delegation)) as agent:
      926 LOAD_CONST(None)  928 LOAD_CONST(None)  930 LOAD_CONST(None)  932 CALL(3)
      940 POP_TOP
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      942 LOAD_CONST(None)  944 LOAD_CONST(None)  946 LOAD_CONST(None)  948 CALL(3)
      956 POP_TOP
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      958 LOAD_CONST(None)  960 LOAD_CONST(None)  962 LOAD_CONST(None)  964 CALL(3)
      972 POP_TOP  974 LOAD_CONST(None)  976 RETURN_VALUE
  -   (compiler-generated)
      978 PUSH_EXC_INFO
 46   publish(db, agent, {})
      980 LOAD_GLOBAL(publish + NULL)  990 LOAD_FAST_LOAD_FAST(db, agent)  992 BUILD_MAP(0)
      994 CALL(3)  1002 POP_TOP  1004 RERAISE(0)
  -   (compiler-generated)
      1006 COPY(3)  1008 POP_EXCEPT  1010 RERAISE(1)
 37   with closing(Agent(delegation)) as agent:
      1012 PUSH_EXC_INFO  1014 WITH_EXCEPT_START  1016 TO_BOOL  1024 POP_JUMP_IF_TRUE(to 1032)
      1028 NOT_TAKEN  1030 RERAISE(2)
 37   with closing(Agent(delegation)) as agent:
      1032 POP_TOP  1034 POP_EXCEPT  1036 POP_TOP  1038 POP_TOP  1040 POP_TOP  1042 JUMP_BACKWARD_NO_INTERRUPT(to 942)
  -   (compiler-generated)
      1044 COPY(3)  1046 POP_EXCEPT  1048 RERAISE(1)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1050 PUSH_EXC_INFO  1052 WITH_EXCEPT_START  1054 TO_BOOL  1062 POP_JUMP_IF_TRUE(to 1070)
      1066 NOT_TAKEN  1068 RERAISE(2)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1070 POP_TOP  1072 POP_EXCEPT  1074 POP_TOP  1076 POP_TOP  1078 POP_TOP  1080 JUMP_BACKWARD_NO_INTERRUPT(to 958)
  -   (compiler-generated)
      1082 COPY(3)  1084 POP_EXCEPT  1086 RERAISE(1)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1088 PUSH_EXC_INFO  1090 WITH_EXCEPT_START  1092 TO_BOOL  1100 POP_JUMP_IF_TRUE(to 1108)
      1104 NOT_TAKEN  1106 RERAISE(2)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1108 POP_TOP  1110 POP_EXCEPT  1112 POP_TOP  1114 POP_TOP  1116 POP_TOP  1118 LOAD_CONST(None)
      1120 RETURN_VALUE
  -   (compiler-generated)
      1122 COPY(3)  1124 POP_EXCEPT  1126 RERAISE(1)
```

#### `main.<locals>.<lambda>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 36   signal.signal(sig, lambda *_: stopped.append(True))
      2 RESUME(0)  4 LOAD_DEREF(stopped)  6 LOAD_ATTR(append + NULL|self)  26 LOAD_CONST(True)
      28 CALL(1)  36 RETURN_VALUE
```
