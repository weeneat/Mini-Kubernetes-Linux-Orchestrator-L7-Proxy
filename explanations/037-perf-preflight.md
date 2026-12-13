# 037 — Check namespace access before starting the agent

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `1d22043`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/037-perf-preflight.md`.

- `minikube_py/agent/run.py` at blob `63efbb0e0c6d76c4e0e9cb2b9ae47ab747d4c2ab`
- `test_namespace.py` at blob `16aac2c3c7b80d787fd6fe7790904db9a6bee75d`

`python3 -m unittest -v test_namespace` passed two regressions. On this host `python3 -m minikube_py.agent.run --namespaces` rejected startup before creating the database. The isolated parent-return check averaged 110.07 ms.

Each measured regression includes creating a Python interpreter, importing
the test helpers, two additional forks and reaping the results. The caller
waits for a bounded amount of captured output. This timing measures the
test itself. It does not establish a cost for creating real namespaces.

[Step-by-step explanation](037-explain-preflight.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 1 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 1 -s 'from test_namespace import NamespaceTest; t=NamespaceTest()' 't.test_only_parent_returns()'
```

Batch times in ns were 107409668, 110189590, 113395110, 109172428, 111234353, 110194270, 108347659, 115922580, 104752415.

- Mean = 990,618,073 / 9 = **110,068,674.78 ns/op**.
- Idealized local target = fastest batch / 1 = **104,752,415.00 ns/op**.
  Gap = 5,316,259.78 ns/op or 5.08%.
- Practical target = third fastest batch / 1 = **108,347,659.00 ns/op**.
  Gap = 1,721,015.78 ns/op or 1.59%.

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
 10   from minikube_py.agent.node import Agent
      70 LOAD_SMALL_INT(0)  72 LOAD_CONST(('Agent',))  74 IMPORT_NAME(minikube_py.agent.node)
      76 IMPORT_FROM(Agent)  78 STORE_NAME(Agent)  80 POP_TOP
 11   from minikube_py.cli import connect, specs
      82 LOAD_SMALL_INT(0)  84 LOAD_CONST(('connect', 'specs'))  86 IMPORT_NAME(minikube_py.cli)
      88 IMPORT_FROM(connect)  90 STORE_NAME(connect)  92 IMPORT_FROM(specs)  94 STORE_NAME(specs)
      96 POP_TOP
 12   from minikube_py.controlplane.decision import initialize, read
      98 LOAD_SMALL_INT(0)  100 LOAD_CONST(('initialize', 'read'))  102 IMPORT_NAME(minikube_py.controlplane.decision)
      104 IMPORT_FROM(initialize)  106 STORE_NAME(initialize)  108 IMPORT_FROM(read)
      110 STORE_NAME(read)  112 POP_TOP
 13   from minikube_py.controlplane.scheduler import place
      114 LOAD_SMALL_INT(0)  116 LOAD_CONST(('place',))  118 IMPORT_NAME(minikube_py.controlplane.scheduler)
      120 IMPORT_FROM(place)  122 STORE_NAME(place)  124 POP_TOP
 14   from minikube_py.isolation.cgroup import delegated_root
      126 LOAD_SMALL_INT(0)  128 LOAD_CONST(('delegated_root',))  130 IMPORT_NAME(minikube_py.isolation.cgroup)
      132 IMPORT_FROM(delegated_root)  134 STORE_NAME(delegated_root)  136 POP_TOP
 16   def publish(db, agent, plan):
      138 LOAD_CONST(publish)  140 MAKE_FUNCTION  142 STORE_NAME(publish)
 28   def main():
      144 LOAD_CONST(main)  146 MAKE_FUNCTION  148 STORE_NAME(main)
 64   if __name__ == "__main__":
      150 LOAD_NAME(__name__)  152 LOAD_CONST('__main__')  154 COMPARE_OP(bool(==))
      158 POP_JUMP_IF_FALSE(to 182)  162 NOT_TAKEN
 65   main()
      164 LOAD_NAME(main)  166 PUSH_NULL  168 CALL(0)  176 POP_TOP  178 LOAD_CONST(None)
      180 RETURN_VALUE
 64   if __name__ == "__main__":
      182 LOAD_CONST(None)  184 RETURN_VALUE
```

#### `publish`

```text
 16   def publish(db, agent, plan):
      0 RESUME(0)
 17   rows = []
      2 BUILD_LIST(0)  4 STORE_FAST(rows)
 18   for key, bucket in plan.items():
      6 LOAD_FAST_BORROW(plan)  8 LOAD_ATTR(items + NULL|self)  28 CALL(0)  36 GET_ITER
 18   for key, bucket in plan.items():
      38 FOR_ITER(to 350)  42 UNPACK_SEQUENCE(2)  46 STORE_FAST_STORE_FAST(key, bucket)
 19   worker = agent.workers.get(key)
      48 LOAD_FAST_BORROW(agent)  50 LOAD_ATTR(workers)  70 LOAD_ATTR(get + NULL|self)
      90 LOAD_FAST_BORROW(key)  92 CALL(1)  100 STORE_FAST(worker)
 20   info = dict(name=key[0], slot=key[1], bucket=bucket, ready=False)
      102 LOAD_GLOBAL(dict + NULL)  112 LOAD_FAST_BORROW(key)  114 LOAD_SMALL_INT(0)
      116 BINARY_OP([])  128 LOAD_FAST_BORROW(key)  130 LOAD_SMALL_INT(1)  132 BINARY_OP([])
      144 LOAD_FAST_BORROW(bucket)  146 LOAD_CONST(False)  148 LOAD_CONST(('name', 'slot', 'bucket', 'ready'))
      150 CALL_KW(4)  158 STORE_FAST(info)
 21   if worker:
      160 LOAD_FAST_BORROW(worker)  162 TO_BOOL  170 POP_JUMP_IF_FALSE(to 312)  174 NOT_TAKEN
 22   info.update(pid=worker.pid, port=worker.port, version=worker.spec["version"],
      176 LOAD_FAST_BORROW(info)  178 LOAD_ATTR(update + NULL|self)  198 LOAD_FAST_BORROW(worker)
      200 LOAD_ATTR(pid)  220 LOAD_FAST_BORROW(worker)  222 LOAD_ATTR(port)  242 LOAD_FAST_BORROW(worker)
      244 LOAD_ATTR(spec)  264 LOAD_CONST('version')  266 BINARY_OP([])
 23   ready=worker.ready)
      278 LOAD_FAST_BORROW(worker)  280 LOAD_ATTR(ready)
 22   info.update(pid=worker.pid, port=worker.port, version=worker.spec["version"],
      300 LOAD_CONST(('pid', 'port', 'version', 'ready'))  302 CALL_KW(4)  310 POP_TOP
 24   rows.append(info)
      312 LOAD_FAST_BORROW(rows)  314 LOAD_ATTR(append + NULL|self)  334 LOAD_FAST_BORROW(info)
      336 CALL(1)  344 POP_TOP  346 JUMP_BACKWARD(to 38)
 18   for key, bucket in plan.items():
      350 END_FOR  352 POP_ITER
 25   with db:
      354 LOAD_FAST_BORROW(db)  356 COPY(1)  358 LOAD_SPECIAL(__exit__)  360 SWAP(2)
      362 SWAP(3)  364 LOAD_SPECIAL(__enter__)  366 CALL(0)  374 POP_TOP
 26   db.execute("REPLACE INTO inventory VALUES (1,?,?)", (time.time(), json.dumps(rows)))
      376 LOAD_FAST_BORROW(db)  378 LOAD_ATTR(execute + NULL|self)  398 LOAD_CONST('REPLACE INTO inventory VALUES (1,?,?)')
      400 LOAD_GLOBAL(time)  410 LOAD_ATTR(time)  430 PUSH_NULL  432 CALL(0)  440 LOAD_GLOBAL(json)
      450 LOAD_ATTR(dumps)  470 PUSH_NULL  472 LOAD_FAST_BORROW(rows)  474 CALL(1)  482 BUILD_TUPLE(2)
      484 CALL(2)  492 POP_TOP
 25   with db:
      494 LOAD_CONST(None)  496 LOAD_CONST(None)  498 LOAD_CONST(None)  500 CALL(3)
      508 POP_TOP  510 LOAD_CONST(None)  512 RETURN_VALUE  514 PUSH_EXC_INFO  516 WITH_EXCEPT_START
      518 TO_BOOL  526 POP_JUMP_IF_TRUE(to 534)  530 NOT_TAKEN  532 RERAISE(2)
 25   with db:
      534 POP_TOP  536 POP_EXCEPT  538 POP_TOP  540 POP_TOP  542 POP_TOP  544 LOAD_CONST(None)
      546 RETURN_VALUE
  -   (compiler-generated)
      548 COPY(3)  550 POP_EXCEPT  552 RERAISE(1)
```

#### `main`

```text
  -   (compiler-generated)
      0 MAKE_CELL(stopped)
 28   def main():
      2 RESUME(0)
 29   parser = argparse.ArgumentParser()
      4 LOAD_GLOBAL(argparse)  14 LOAD_ATTR(ArgumentParser)  34 PUSH_NULL  36 CALL(0)
      44 STORE_FAST(parser)
 30   parser.add_argument("--db", default="cluster.db")
      46 LOAD_FAST_BORROW(parser)  48 LOAD_ATTR(add_argument + NULL|self)  68 LOAD_CONST('--db')
      70 LOAD_CONST('cluster.db')  72 LOAD_CONST(('default',))  74 CALL_KW(2)  82 POP_TOP
 31   parser.add_argument("--cgroups", action="store_true")
      84 LOAD_FAST_BORROW(parser)  86 LOAD_ATTR(add_argument + NULL|self)  106 LOAD_CONST('--cgroups')
      108 LOAD_CONST('store_true')  110 LOAD_CONST(('action',))  112 CALL_KW(2)  120 POP_TOP
 32   parser.add_argument("--controlled", action="store_true")
      122 LOAD_FAST_BORROW(parser)  124 LOAD_ATTR(add_argument + NULL|self)  144 LOAD_CONST('--controlled')
      146 LOAD_CONST('store_true')  148 LOAD_CONST(('action',))  150 CALL_KW(2)  158 POP_TOP
 33   parser.add_argument("--namespaces", action="store_true")
      160 LOAD_FAST_BORROW(parser)  162 LOAD_ATTR(add_argument + NULL|self)  182 LOAD_CONST('--namespaces')
      184 LOAD_CONST('store_true')  186 LOAD_CONST(('action',))  188 CALL_KW(2)  196 POP_TOP
 34   args = parser.parse_args()
      198 LOAD_FAST_BORROW(parser)  200 LOAD_ATTR(parse_args + NULL|self)  220 CALL(0)
      228 STORE_FAST(args)
 35   if args.namespaces:
      230 LOAD_FAST_BORROW(args)  232 LOAD_ATTR(namespaces)  252 TO_BOOL  260 POP_JUMP_IF_FALSE(to 414)
      264 NOT_TAKEN
 36   probe = subprocess.run([sys.executable, "-m", "minikube_py.isolation.namespaces"])
      266 LOAD_GLOBAL(subprocess)  276 LOAD_ATTR(run)  296 PUSH_NULL  298 LOAD_GLOBAL(sys)
      308 LOAD_ATTR(executable)  328 LOAD_CONST('-m')  330 LOAD_CONST('minikube_py.isolation.namespaces')
      332 BUILD_LIST(3)  334 CALL(1)  342 STORE_FAST(probe)
 37   if probe.returncode:
      344 LOAD_FAST_BORROW(probe)  346 LOAD_ATTR(returncode)  366 TO_BOOL  374 POP_JUMP_IF_FALSE(to 414)
      378 NOT_TAKEN
 38   parser.error("namespace setup failed before worker startup")
      380 LOAD_FAST_BORROW(parser)  382 LOAD_ATTR(error + NULL|self)  402 LOAD_CONST('namespace setup failed before worker startup')
      404 CALL(1)  412 POP_TOP
 39   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      414 LOAD_GLOBAL(open + NULL)  424 LOAD_FAST_BORROW(args)  426 LOAD_ATTR(db)
      446 LOAD_CONST('.lock')  448 BINARY_OP(+)  460 LOAD_CONST('a')  462 CALL(2)  470 COPY(1)
      472 LOAD_SPECIAL(__exit__)  474 SWAP(2)  476 SWAP(3)  478 LOAD_SPECIAL(__enter__)
      480 CALL(0)  488 STORE_FAST(lock)  490 LOAD_GLOBAL(closing + NULL)  500 LOAD_GLOBAL(connect + NULL)
      510 LOAD_FAST_BORROW(args)  512 LOAD_ATTR(db)  532 CALL(1)  540 CALL(1)  548 COPY(1)
      550 LOAD_SPECIAL(__exit__)  552 SWAP(2)  554 SWAP(3)  556 LOAD_SPECIAL(__enter__)
      558 CALL(0)  566 STORE_FAST(db)
 40   fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
      568 LOAD_GLOBAL(fcntl)  578 LOAD_ATTR(flock)  598 PUSH_NULL  600 LOAD_FAST_BORROW(lock)
      602 LOAD_GLOBAL(fcntl)  612 LOAD_ATTR(LOCK_EX)  632 LOAD_GLOBAL(fcntl)  642 LOAD_ATTR(LOCK_NB)
      662 BINARY_OP(|)  674 CALL(2)  682 POP_TOP
 41   initialize(db)
      684 LOAD_GLOBAL(initialize + NULL)  694 LOAD_FAST_BORROW(db)  696 CALL(1)  704 POP_TOP
 42   accepted = ({}, {})
      706 BUILD_MAP(0)  708 BUILD_MAP(0)  710 BUILD_TUPLE(2)  712 STORE_FAST(accepted)
 43   delegation = delegated_root() if args.cgroups else None
      714 LOAD_FAST_BORROW(args)  716 LOAD_ATTR(cgroups)  736 TO_BOOL  744 POP_JUMP_IF_FALSE(to 770)
      748 NOT_TAKEN  750 LOAD_GLOBAL(delegated_root + NULL)  760 CALL(0)  768 JUMP_FORWARD(to 772)
 43   delegation = delegated_root() if args.cgroups else None
      770 LOAD_CONST(None)
 43   delegation = delegated_root() if args.cgroups else None
      772 STORE_FAST(delegation)
 44   stopped = []
      774 BUILD_LIST(0)  776 STORE_DEREF(stopped)
 45   for sig in (signal.SIGTERM, signal.SIGINT):
      778 LOAD_GLOBAL(signal)  788 LOAD_ATTR(SIGTERM)  808 LOAD_GLOBAL(signal)  818 LOAD_ATTR(SIGINT)
      838 BUILD_TUPLE(2)  840 GET_ITER
 45   for sig in (signal.SIGTERM, signal.SIGINT):
      842 FOR_ITER(to 906)  846 STORE_FAST(sig)
 46   signal.signal(sig, lambda *_: stopped.append(True))
      848 LOAD_GLOBAL(signal)  858 LOAD_ATTR(signal)  878 PUSH_NULL  880 LOAD_FAST_BORROW(sig)
      882 LOAD_FAST_BORROW(stopped)  884 BUILD_TUPLE(1)  886 LOAD_CONST(<lambda>)
      888 MAKE_FUNCTION  890 SET_FUNCTION_ATTRIBUTE(closure)  892 CALL(2)  900 POP_TOP
      902 JUMP_BACKWARD(to 842)
 45   for sig in (signal.SIGTERM, signal.SIGINT):
      906 END_FOR  908 POP_ITER
 47   with closing(Agent(delegation, args.namespaces)) as agent:
      910 LOAD_GLOBAL(closing + NULL)  920 LOAD_GLOBAL(Agent + NULL)  930 LOAD_FAST_BORROW_LOAD_FAST_BORROW(delegation, args)
      932 LOAD_ATTR(namespaces)  952 CALL(2)  960 CALL(1)  968 COPY(1)  970 LOAD_SPECIAL(__exit__)
      972 SWAP(2)  974 SWAP(3)  976 LOAD_SPECIAL(__enter__)  978 CALL(0)  986 STORE_FAST(agent)
 48   try:
      988 NOP
 49   while not stopped:
      990 LOAD_DEREF(stopped)  992 TO_BOOL  1000 POP_JUMP_IF_TRUE(to 1420)  1004 NOT_TAKEN
 50   if args.controlled:
      1006 LOAD_FAST_BORROW(args)  1008 LOAD_ATTR(controlled)  1028 TO_BOOL  1036 POP_JUMP_IF_FALSE(to 1094)
      1040 NOT_TAKEN
 51   accepted = read(db) or accepted
      1042 LOAD_GLOBAL(read + NULL)  1052 LOAD_FAST_BORROW(db)  1054 CALL(1)  1062 COPY(1)
      1064 TO_BOOL  1072 POP_JUMP_IF_TRUE(to 1082)  1076 NOT_TAKEN  1078 POP_TOP  1080 LOAD_FAST(accepted)
 51   accepted = read(db) or accepted
      1082 STORE_FAST(accepted)
 52   services, plan = accepted
      1084 LOAD_FAST_BORROW(accepted)  1086 UNPACK_SEQUENCE(2)  1090 STORE_FAST_STORE_FAST(services, plan)
      1092 JUMP_FORWARD(to 1156)
 54   services = specs(db)
      1094 LOAD_GLOBAL(specs + NULL)  1104 LOAD_FAST_BORROW(db)  1106 CALL(1)  1114 STORE_FAST(services)
 55   plan = place(services, [(100, 256)] * 10)
      1116 LOAD_GLOBAL(place + NULL)  1126 LOAD_FAST_BORROW(services)  1128 LOAD_CONST((100, 256))
      1130 BUILD_LIST(1)  1132 LOAD_SMALL_INT(10)  1134 BINARY_OP(*)  1146 CALL(2)  1154 STORE_FAST(plan)
 56   rows = db.execute("SELECT name,seen,ports FROM traffic")
      1156 LOAD_FAST_BORROW(db)  1158 LOAD_ATTR(execute + NULL|self)  1178 LOAD_CONST('SELECT name,seen,ports FROM traffic')
      1180 CALL(1)  1188 STORE_FAST(rows)
 57   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1190 LOAD_FAST(agent)  1192 LOAD_ATTR(drain + NULL|self)  1212 LOAD_FAST_BORROW(rows)
      1214 GET_ITER  1216 LOAD_FAST_AND_CLEAR(n)  1218 LOAD_FAST_AND_CLEAR(seen)  1220 LOAD_FAST_AND_CLEAR(ports)
      1222 SWAP(4)  1224 BUILD_MAP(0)  1226 SWAP(2)
 57   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1228 FOR_ITER(to 1292)  1232 UNPACK_SEQUENCE(3)  1236 STORE_FAST_STORE_FAST(n, seen)
      1238 STORE_FAST_LOAD_FAST(ports, n)  1240 LOAD_FAST_BORROW(seen)  1242 LOAD_GLOBAL(json)
      1252 LOAD_ATTR(loads)  1272 PUSH_NULL  1274 LOAD_FAST_BORROW(ports)  1276 CALL(1)
      1284 BUILD_TUPLE(2)  1286 MAP_ADD(2)  1288 JUMP_BACKWARD(to 1228)
 57   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1292 END_FOR  1294 POP_ITER  1296 SWAP(4)  1298 STORE_FAST(ports)  1300 STORE_FAST(seen)
      1302 STORE_FAST(n)  1304 CALL(1)  1312 POP_TOP
 58   agent.reconcile(services, plan)
      1314 LOAD_FAST_BORROW(agent)  1316 LOAD_ATTR(reconcile + NULL|self)  1336 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      1338 CALL(2)  1346 POP_TOP
 59   publish(db, agent, plan)
      1348 LOAD_GLOBAL(publish + NULL)  1358 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      1360 LOAD_FAST_BORROW(plan)  1362 CALL(3)  1370 POP_TOP
 60   time.sleep(0.2)
      1372 LOAD_GLOBAL(time)  1382 LOAD_ATTR(sleep)  1402 PUSH_NULL  1404 LOAD_CONST(0.2)
      1406 CALL(1)  1414 POP_TOP  1416 JUMP_BACKWARD(to 990)
 49   while not stopped:
      1420 NOP
 62   publish(db, agent, {})
      1422 LOAD_GLOBAL(publish + NULL)  1432 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      1434 BUILD_MAP(0)  1436 CALL(3)  1444 POP_TOP  1446 NOP
 47   with closing(Agent(delegation, args.namespaces)) as agent:
      1448 LOAD_CONST(None)  1450 LOAD_CONST(None)  1452 LOAD_CONST(None)  1454 CALL(3)
      1462 POP_TOP
 39   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1464 LOAD_CONST(None)  1466 LOAD_CONST(None)  1468 LOAD_CONST(None)  1470 CALL(3)
      1478 POP_TOP
 39   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1480 LOAD_CONST(None)  1482 LOAD_CONST(None)  1484 LOAD_CONST(None)  1486 CALL(3)
      1494 POP_TOP  1496 LOAD_CONST(None)  1498 RETURN_VALUE
  -   (compiler-generated)
      1500 SWAP(2)  1502 POP_TOP
 57   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1504 SWAP(4)  1506 STORE_FAST(ports)  1508 STORE_FAST(seen)  1510 STORE_FAST(n)
      1512 RERAISE(0)
  -   (compiler-generated)
      1514 PUSH_EXC_INFO
 62   publish(db, agent, {})
      1516 LOAD_GLOBAL(publish + NULL)  1526 LOAD_FAST_LOAD_FAST(db, agent)  1528 BUILD_MAP(0)
      1530 CALL(3)  1538 POP_TOP  1540 RERAISE(0)
  -   (compiler-generated)
      1542 COPY(3)  1544 POP_EXCEPT  1546 RERAISE(1)
 47   with closing(Agent(delegation, args.namespaces)) as agent:
      1548 PUSH_EXC_INFO  1550 WITH_EXCEPT_START  1552 TO_BOOL  1560 POP_JUMP_IF_TRUE(to 1568)
      1564 NOT_TAKEN  1566 RERAISE(2)
 47   with closing(Agent(delegation, args.namespaces)) as agent:
      1568 POP_TOP  1570 POP_EXCEPT  1572 POP_TOP  1574 POP_TOP  1576 POP_TOP  1578 JUMP_BACKWARD_NO_INTERRUPT(to 1464)
  -   (compiler-generated)
      1580 COPY(3)  1582 POP_EXCEPT  1584 RERAISE(1)
 39   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1586 PUSH_EXC_INFO  1588 WITH_EXCEPT_START  1590 TO_BOOL  1598 POP_JUMP_IF_TRUE(to 1606)
      1602 NOT_TAKEN  1604 RERAISE(2)
 39   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1606 POP_TOP  1608 POP_EXCEPT  1610 POP_TOP  1612 POP_TOP  1614 POP_TOP  1616 JUMP_BACKWARD_NO_INTERRUPT(to 1480)
  -   (compiler-generated)
      1618 COPY(3)  1620 POP_EXCEPT  1622 RERAISE(1)
 39   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1624 PUSH_EXC_INFO  1626 WITH_EXCEPT_START  1628 TO_BOOL  1636 POP_JUMP_IF_TRUE(to 1644)
      1640 NOT_TAKEN  1642 RERAISE(2)
 39   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1644 POP_TOP  1646 POP_EXCEPT  1648 POP_TOP  1650 POP_TOP  1652 POP_TOP  1654 LOAD_CONST(None)
      1656 RETURN_VALUE
  -   (compiler-generated)
      1658 COPY(3)  1660 POP_EXCEPT  1662 RERAISE(1)
```

#### `main.<locals>.<lambda>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 46   signal.signal(sig, lambda *_: stopped.append(True))
      2 RESUME(0)  4 LOAD_DEREF(stopped)  6 LOAD_ATTR(append + NULL|self)  26 LOAD_CONST(True)
      28 CALL(1)  36 RETURN_VALUE
```

### `test_namespace.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import subprocess
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(subprocess)  8 STORE_NAME(subprocess)
  2   import sys
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(sys)  16 STORE_NAME(sys)
  3   import unittest
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(unittest)  24 STORE_NAME(unittest)
  6   class NamespaceTest(unittest.TestCase):
      26 LOAD_BUILD_CLASS  28 PUSH_NULL  30 LOAD_CONST(NamespaceTest)  32 MAKE_FUNCTION
      34 LOAD_CONST('NamespaceTest')  36 LOAD_NAME(unittest)  38 LOAD_ATTR(TestCase)
      58 CALL(3)  66 STORE_NAME(NamespaceTest)  68 LOAD_CONST(None)  70 RETURN_VALUE
```

#### `NamespaceTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  6   class NamespaceTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('NamespaceTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(6)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  7   def test_only_parent_returns(self):
      20 LOAD_CONST(test_only_parent_returns)  22 MAKE_FUNCTION  24 STORE_NAME(test_only_parent_returns)
 23   def test_denied_setup(self):
      26 LOAD_CONST(test_denied_setup)  28 MAKE_FUNCTION  30 STORE_NAME(test_denied_setup)
      32 LOAD_CONST(())  34 STORE_NAME(__static_attributes__)  36 LOAD_FAST_BORROW(__classdict__)
      38 STORE_NAME(__classdictcell__)  40 LOAD_CONST(None)  42 RETURN_VALUE
```

#### `NamespaceTest.test_only_parent_returns`

```text
  7   def test_only_parent_returns(self):
      0 RESUME(0)
  8   program = """
      2 LOAD_CONST('\nfrom minikube_py.isolation import launch\nfrom pathlib import Path\nfrom unittest.mock import patch\n\nbefore = len(list(Path("/proc/self/fd").iterdir()))\nwith patch.object(launch, "enter"):\n    code = launch.main(["/usr/bin/true"])\nafter = len(list(Path("/proc/self/fd").iterdir()))\nprint(code, after - before)\n')
      4 STORE_FAST(program)
 19   result = subprocess.run([sys.executable, "-c", program], check=True,
      6 LOAD_GLOBAL(subprocess)  16 LOAD_ATTR(run)  36 PUSH_NULL  38 LOAD_GLOBAL(sys)
      48 LOAD_ATTR(executable)  68 LOAD_CONST('-c')  70 LOAD_FAST_BORROW(program)
      72 BUILD_LIST(3)  74 LOAD_CONST(True)
 20   capture_output=True, timeout=5)
      76 LOAD_CONST(True)  78 LOAD_SMALL_INT(5)
 19   result = subprocess.run([sys.executable, "-c", program], check=True,
      80 LOAD_CONST(('check', 'capture_output', 'timeout'))  82 CALL_KW(4)  90 STORE_FAST(result)
 21   self.assertEqual(result.stdout, b"0 0\n")
      92 LOAD_FAST_BORROW(self)  94 LOAD_ATTR(assertEqual + NULL|self)  114 LOAD_FAST_BORROW(result)
      116 LOAD_ATTR(stdout)  136 LOAD_CONST(b'0 0\n')  138 CALL(2)  146 POP_TOP  148 LOAD_CONST(None)
      150 RETURN_VALUE
```

#### `NamespaceTest.test_denied_setup`

```text
 23   def test_denied_setup(self):
      0 RESUME(0)
 24   program = """
      2 LOAD_CONST('\nfrom unittest.mock import patch\nfrom minikube_py.isolation import launch\n\nwith patch.object(launch, "enter", side_effect=PermissionError), patch("os.fork") as fork:\n    try:\n        launch.main(["/usr/bin/true"])\n    except PermissionError:\n        fork.assert_not_called()\n    else:\n        raise AssertionError("missing permissions were ignored")\n')
      4 STORE_FAST(program)
 36   subprocess.run([sys.executable, "-c", program], check=True, timeout=5)
      6 LOAD_GLOBAL(subprocess)  16 LOAD_ATTR(run)  36 PUSH_NULL  38 LOAD_GLOBAL(sys)
      48 LOAD_ATTR(executable)  68 LOAD_CONST('-c')  70 LOAD_FAST_BORROW(program)
      72 BUILD_LIST(3)  74 LOAD_CONST(True)  76 LOAD_SMALL_INT(5)  78 LOAD_CONST(('check', 'timeout'))
      80 CALL_KW(3)  88 POP_TOP  90 LOAD_CONST(None)  92 RETURN_VALUE
```
