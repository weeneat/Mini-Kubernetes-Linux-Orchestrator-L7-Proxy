# 034 — Keep the accepted placement during controller elections

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `1efc7e8`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/034-perf-controlled.md`.

- `minikube_py/agent/run.py` at blob `8dcc03d91fae85d33322473721a8181b2b277cd6`
- `minikube_py/cli.py` at blob `1db8a20e56820b3aa07d52d9c03df8d1904e62f8`
- `test_votes.py` at blob `7e1c9e951d11e5514d0add37a06ffe6f00d45fe6`

`python3 -m unittest test_votes` passed both election and decision checks. A valid three-slot read averaged 28.61 µs.

The timing reads an already published valid plan from an in-memory
database, including its transaction, checks and decoding. Each warm batch
refreshes the setup. Retaining the previous plan keeps memory proportional
to the last accepted input and placement. The 200 ms agent sleep, worker
startup and UDP waits are outside the timing.

[Step-by-step explanation](034-explain-controlled.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 5,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 5000 -s 'from minikube_py.controlplane.decision import initialize,publish,read; from minikube_py.controlplane.votes import grant; from minikube_py.cli import connect,update,Path,argparse; db=connect(":memory:"); initialize(db); grant(db,0,1,0); grant(db,1,1,0); update(db,argparse.Namespace(action="apply",file=Path("demo.json"))); publish(db,1,0); accepted=({}, {})' 'accepted=read(db) or accepted'
```

Batch times in ns were 137914558, 140195960, 137989209, 151059233, 144087157, 147869153, 133652520, 153821561, 140956925.

- Mean = 1,287,546,276 / 45,000 = **28,612.14 ns/op**.
- Idealized local target = fastest batch / 5,000 = **26,730.50 ns/op**.
  Gap = 1,881.64 ns/op or 7.04%.
- Practical target = third fastest batch / 5,000 = **27,597.84 ns/op**.
  Gap = 1,014.30 ns/op or 3.68%.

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
 57   if __name__ == "__main__":
      134 LOAD_NAME(__name__)  136 LOAD_CONST('__main__')  138 COMPARE_OP(bool(==))
      142 POP_JUMP_IF_FALSE(to 166)  146 NOT_TAKEN
 58   main()
      148 LOAD_NAME(main)  150 PUSH_NULL  152 CALL(0)  160 POP_TOP  162 LOAD_CONST(None)
      164 RETURN_VALUE
 57   if __name__ == "__main__":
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
 31   args = parser.parse_args()
      160 LOAD_FAST_BORROW(parser)  162 LOAD_ATTR(parse_args + NULL|self)  182 CALL(0)
      190 STORE_FAST(args)
 32   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      192 LOAD_GLOBAL(open + NULL)  202 LOAD_FAST_BORROW(args)  204 LOAD_ATTR(db)
      224 LOAD_CONST('.lock')  226 BINARY_OP(+)  238 LOAD_CONST('a')  240 CALL(2)  248 COPY(1)
      250 LOAD_SPECIAL(__exit__)  252 SWAP(2)  254 SWAP(3)  256 LOAD_SPECIAL(__enter__)
      258 CALL(0)  266 STORE_FAST(lock)  268 LOAD_GLOBAL(closing + NULL)  278 LOAD_GLOBAL(connect + NULL)
      288 LOAD_FAST_BORROW(args)  290 LOAD_ATTR(db)  310 CALL(1)  318 CALL(1)  326 COPY(1)
      328 LOAD_SPECIAL(__exit__)  330 SWAP(2)  332 SWAP(3)  334 LOAD_SPECIAL(__enter__)
      336 CALL(0)  344 STORE_FAST(db)
 33   fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
      346 LOAD_GLOBAL(fcntl)  356 LOAD_ATTR(flock)  376 PUSH_NULL  378 LOAD_FAST_BORROW(lock)
      380 LOAD_GLOBAL(fcntl)  390 LOAD_ATTR(LOCK_EX)  410 LOAD_GLOBAL(fcntl)  420 LOAD_ATTR(LOCK_NB)
      440 BINARY_OP(|)  452 CALL(2)  460 POP_TOP
 34   initialize(db)
      462 LOAD_GLOBAL(initialize + NULL)  472 LOAD_FAST_BORROW(db)  474 CALL(1)  482 POP_TOP
 35   accepted = ({}, {})
      484 BUILD_MAP(0)  486 BUILD_MAP(0)  488 BUILD_TUPLE(2)  490 STORE_FAST(accepted)
 36   delegation = delegated_root() if args.cgroups else None
      492 LOAD_FAST_BORROW(args)  494 LOAD_ATTR(cgroups)  514 TO_BOOL  522 POP_JUMP_IF_FALSE(to 548)
      526 NOT_TAKEN  528 LOAD_GLOBAL(delegated_root + NULL)  538 CALL(0)  546 JUMP_FORWARD(to 550)
 36   delegation = delegated_root() if args.cgroups else None
      548 LOAD_CONST(None)
 36   delegation = delegated_root() if args.cgroups else None
      550 STORE_FAST(delegation)
 37   stopped = []
      552 BUILD_LIST(0)  554 STORE_DEREF(stopped)
 38   for sig in (signal.SIGTERM, signal.SIGINT):
      556 LOAD_GLOBAL(signal)  566 LOAD_ATTR(SIGTERM)  586 LOAD_GLOBAL(signal)  596 LOAD_ATTR(SIGINT)
      616 BUILD_TUPLE(2)  618 GET_ITER
 38   for sig in (signal.SIGTERM, signal.SIGINT):
      620 FOR_ITER(to 684)  624 STORE_FAST(sig)
 39   signal.signal(sig, lambda *_: stopped.append(True))
      626 LOAD_GLOBAL(signal)  636 LOAD_ATTR(signal)  656 PUSH_NULL  658 LOAD_FAST_BORROW(sig)
      660 LOAD_FAST_BORROW(stopped)  662 BUILD_TUPLE(1)  664 LOAD_CONST(<lambda>)
      666 MAKE_FUNCTION  668 SET_FUNCTION_ATTRIBUTE(closure)  670 CALL(2)  678 POP_TOP
      680 JUMP_BACKWARD(to 620)
 38   for sig in (signal.SIGTERM, signal.SIGINT):
      684 END_FOR  686 POP_ITER
 40   with closing(Agent(delegation)) as agent:
      688 LOAD_GLOBAL(closing + NULL)  698 LOAD_GLOBAL(Agent + NULL)  708 LOAD_FAST_BORROW(delegation)
      710 CALL(1)  718 CALL(1)  726 COPY(1)  728 LOAD_SPECIAL(__exit__)  730 SWAP(2)  732 SWAP(3)
      734 LOAD_SPECIAL(__enter__)  736 CALL(0)  744 STORE_FAST(agent)
 41   try:
      746 NOP
 42   while not stopped:
      748 LOAD_DEREF(stopped)  750 TO_BOOL  758 POP_JUMP_IF_TRUE(to 1178)  762 NOT_TAKEN
 43   if args.controlled:
      764 LOAD_FAST_BORROW(args)  766 LOAD_ATTR(controlled)  786 TO_BOOL  794 POP_JUMP_IF_FALSE(to 852)
      798 NOT_TAKEN
 44   accepted = read(db) or accepted
      800 LOAD_GLOBAL(read + NULL)  810 LOAD_FAST_BORROW(db)  812 CALL(1)  820 COPY(1)
      822 TO_BOOL  830 POP_JUMP_IF_TRUE(to 840)  834 NOT_TAKEN  836 POP_TOP  838 LOAD_FAST(accepted)
 44   accepted = read(db) or accepted
      840 STORE_FAST(accepted)
 45   services, plan = accepted
      842 LOAD_FAST_BORROW(accepted)  844 UNPACK_SEQUENCE(2)  848 STORE_FAST_STORE_FAST(services, plan)
      850 JUMP_FORWARD(to 914)
 47   services = specs(db)
      852 LOAD_GLOBAL(specs + NULL)  862 LOAD_FAST_BORROW(db)  864 CALL(1)  872 STORE_FAST(services)
 48   plan = place(services, [(100, 256)] * 10)
      874 LOAD_GLOBAL(place + NULL)  884 LOAD_FAST_BORROW(services)  886 LOAD_CONST((100, 256))
      888 BUILD_LIST(1)  890 LOAD_SMALL_INT(10)  892 BINARY_OP(*)  904 CALL(2)  912 STORE_FAST(plan)
 49   rows = db.execute("SELECT name,seen,ports FROM traffic")
      914 LOAD_FAST_BORROW(db)  916 LOAD_ATTR(execute + NULL|self)  936 LOAD_CONST('SELECT name,seen,ports FROM traffic')
      938 CALL(1)  946 STORE_FAST(rows)
 50   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      948 LOAD_FAST(agent)  950 LOAD_ATTR(drain + NULL|self)  970 LOAD_FAST_BORROW(rows)
      972 GET_ITER  974 LOAD_FAST_AND_CLEAR(n)  976 LOAD_FAST_AND_CLEAR(seen)  978 LOAD_FAST_AND_CLEAR(ports)
      980 SWAP(4)  982 BUILD_MAP(0)  984 SWAP(2)
 50   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      986 FOR_ITER(to 1050)  990 UNPACK_SEQUENCE(3)  994 STORE_FAST_STORE_FAST(n, seen)
      996 STORE_FAST_LOAD_FAST(ports, n)  998 LOAD_FAST_BORROW(seen)  1000 LOAD_GLOBAL(json)
      1010 LOAD_ATTR(loads)  1030 PUSH_NULL  1032 LOAD_FAST_BORROW(ports)  1034 CALL(1)
      1042 BUILD_TUPLE(2)  1044 MAP_ADD(2)  1046 JUMP_BACKWARD(to 986)
 50   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1050 END_FOR  1052 POP_ITER  1054 SWAP(4)  1056 STORE_FAST(ports)  1058 STORE_FAST(seen)
      1060 STORE_FAST(n)  1062 CALL(1)  1070 POP_TOP
 51   agent.reconcile(services, plan)
      1072 LOAD_FAST_BORROW(agent)  1074 LOAD_ATTR(reconcile + NULL|self)  1094 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      1096 CALL(2)  1104 POP_TOP
 52   publish(db, agent, plan)
      1106 LOAD_GLOBAL(publish + NULL)  1116 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      1118 LOAD_FAST_BORROW(plan)  1120 CALL(3)  1128 POP_TOP
 53   time.sleep(0.2)
      1130 LOAD_GLOBAL(time)  1140 LOAD_ATTR(sleep)  1160 PUSH_NULL  1162 LOAD_CONST(0.2)
      1164 CALL(1)  1172 POP_TOP  1174 JUMP_BACKWARD(to 748)
 42   while not stopped:
      1178 NOP
 55   publish(db, agent, {})
      1180 LOAD_GLOBAL(publish + NULL)  1190 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      1192 BUILD_MAP(0)  1194 CALL(3)  1202 POP_TOP  1204 NOP
 40   with closing(Agent(delegation)) as agent:
      1206 LOAD_CONST(None)  1208 LOAD_CONST(None)  1210 LOAD_CONST(None)  1212 CALL(3)
      1220 POP_TOP
 32   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1222 LOAD_CONST(None)  1224 LOAD_CONST(None)  1226 LOAD_CONST(None)  1228 CALL(3)
      1236 POP_TOP
 32   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1238 LOAD_CONST(None)  1240 LOAD_CONST(None)  1242 LOAD_CONST(None)  1244 CALL(3)
      1252 POP_TOP  1254 LOAD_CONST(None)  1256 RETURN_VALUE
  -   (compiler-generated)
      1258 SWAP(2)  1260 POP_TOP
 50   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1262 SWAP(4)  1264 STORE_FAST(ports)  1266 STORE_FAST(seen)  1268 STORE_FAST(n)
      1270 RERAISE(0)
  -   (compiler-generated)
      1272 PUSH_EXC_INFO
 55   publish(db, agent, {})
      1274 LOAD_GLOBAL(publish + NULL)  1284 LOAD_FAST_LOAD_FAST(db, agent)  1286 BUILD_MAP(0)
      1288 CALL(3)  1296 POP_TOP  1298 RERAISE(0)
  -   (compiler-generated)
      1300 COPY(3)  1302 POP_EXCEPT  1304 RERAISE(1)
 40   with closing(Agent(delegation)) as agent:
      1306 PUSH_EXC_INFO  1308 WITH_EXCEPT_START  1310 TO_BOOL  1318 POP_JUMP_IF_TRUE(to 1326)
      1322 NOT_TAKEN  1324 RERAISE(2)
 40   with closing(Agent(delegation)) as agent:
      1326 POP_TOP  1328 POP_EXCEPT  1330 POP_TOP  1332 POP_TOP  1334 POP_TOP  1336 JUMP_BACKWARD_NO_INTERRUPT(to 1222)
  -   (compiler-generated)
      1338 COPY(3)  1340 POP_EXCEPT  1342 RERAISE(1)
 32   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1344 PUSH_EXC_INFO  1346 WITH_EXCEPT_START  1348 TO_BOOL  1356 POP_JUMP_IF_TRUE(to 1364)
      1360 NOT_TAKEN  1362 RERAISE(2)
 32   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1364 POP_TOP  1366 POP_EXCEPT  1368 POP_TOP  1370 POP_TOP  1372 POP_TOP  1374 JUMP_BACKWARD_NO_INTERRUPT(to 1238)
  -   (compiler-generated)
      1376 COPY(3)  1378 POP_EXCEPT  1380 RERAISE(1)
 32   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1382 PUSH_EXC_INFO  1384 WITH_EXCEPT_START  1386 TO_BOOL  1394 POP_JUMP_IF_TRUE(to 1402)
      1398 NOT_TAKEN  1400 RERAISE(2)
 32   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1402 POP_TOP  1404 POP_EXCEPT  1406 POP_TOP  1408 POP_TOP  1410 POP_TOP  1412 LOAD_CONST(None)
      1414 RETURN_VALUE
  -   (compiler-generated)
      1416 COPY(3)  1418 POP_EXCEPT  1420 RERAISE(1)
```

#### `main.<locals>.<lambda>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 39   signal.signal(sig, lambda *_: stopped.append(True))
      2 RESUME(0)  4 LOAD_DEREF(stopped)  6 LOAD_ATTR(append + NULL|self)  26 LOAD_CONST(True)
      28 CALL(1)  36 RETURN_VALUE
```

### `minikube_py/cli.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import argparse
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(argparse)  8 STORE_NAME(argparse)
  2   import json
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(json)  16 STORE_NAME(json)
  3   import sqlite3
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(sqlite3)  24 STORE_NAME(sqlite3)
  4   from contextlib import closing
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('closing',))  30 IMPORT_NAME(contextlib)
      32 IMPORT_FROM(closing)  34 STORE_NAME(closing)  36 POP_TOP
  5   from pathlib import Path
      38 LOAD_SMALL_INT(0)  40 LOAD_CONST(('Path',))  42 IMPORT_NAME(pathlib)  44 IMPORT_FROM(Path)
      46 STORE_NAME(Path)  48 POP_TOP
  7   from minikube_py.controlplane.spec import validate
      50 LOAD_SMALL_INT(0)  52 LOAD_CONST(('validate',))  54 IMPORT_NAME(minikube_py.controlplane.spec)
      56 IMPORT_FROM(validate)  58 STORE_NAME(validate)  60 POP_TOP
 10   def connect(path):
      62 LOAD_CONST(connect)  64 MAKE_FUNCTION  66 STORE_NAME(connect)
 17   def specs(db):
      68 LOAD_CONST(specs)  70 MAKE_FUNCTION  72 STORE_NAME(specs)
 20   def update(db, args):
      74 LOAD_CONST(update)  76 MAKE_FUNCTION  78 STORE_NAME(update)
 32   def status(db):
      80 LOAD_CONST(status)  82 MAKE_FUNCTION  84 STORE_NAME(status)
 43   def main():
      86 LOAD_CONST(main)  88 MAKE_FUNCTION  90 STORE_NAME(main)
 62   if __name__ == "__main__":
      92 LOAD_NAME(__name__)  94 LOAD_CONST('__main__')  96 COMPARE_OP(bool(==))  100 POP_JUMP_IF_FALSE(to 124)
      104 NOT_TAKEN
 63   main()
      106 LOAD_NAME(main)  108 PUSH_NULL  110 CALL(0)  118 POP_TOP  120 LOAD_CONST(None)
      122 RETURN_VALUE
 62   if __name__ == "__main__":
      124 LOAD_CONST(None)  126 RETURN_VALUE
```

#### `connect`

```text
 10   def connect(path):
      0 RESUME(0)
 11   db = sqlite3.connect(path)
      2 LOAD_GLOBAL(sqlite3)  12 LOAD_ATTR(connect)  32 PUSH_NULL  34 LOAD_FAST_BORROW(path)
      36 CALL(1)  44 STORE_FAST(db)
 12   db.execute("CREATE TABLE IF NOT EXISTS services(name TEXT PRIMARY KEY, spec TEXT NOT NULL)")
      46 LOAD_FAST_BORROW(db)  48 LOAD_ATTR(execute + NULL|self)  68 LOAD_CONST('CREATE TABLE IF NOT EXISTS services(name TEXT PRIMARY KEY, spec TEXT NOT NULL)')
      70 CALL(1)  78 POP_TOP
 13   db.execute("CREATE TABLE IF NOT EXISTS inventory(id INTEGER PRIMARY KEY, updated REAL, data TEXT)")
      80 LOAD_FAST_BORROW(db)  82 LOAD_ATTR(execute + NULL|self)  102 LOAD_CONST('CREATE TABLE IF NOT EXISTS inventory(id INTEGER PRIMARY KEY, updated REAL, data TEXT)')
      104 CALL(1)  112 POP_TOP
 14   db.execute("CREATE TABLE IF NOT EXISTS traffic(name TEXT PRIMARY KEY, seen REAL, ports TEXT)")
      114 LOAD_FAST_BORROW(db)  116 LOAD_ATTR(execute + NULL|self)  136 LOAD_CONST('CREATE TABLE IF NOT EXISTS traffic(name TEXT PRIMARY KEY, seen REAL, ports TEXT)')
      138 CALL(1)  146 POP_TOP
 15   return db
      148 LOAD_FAST_BORROW(db)  150 RETURN_VALUE
```

#### `specs`

```text
 17   def specs(db):
      0 RESUME(0)
 18   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      2 LOAD_FAST_BORROW(db)  4 LOAD_ATTR(execute + NULL|self)  24 LOAD_CONST('SELECT name,spec FROM services')
      26 CALL(1)  34 GET_ITER  36 LOAD_FAST_AND_CLEAR(name)  38 LOAD_FAST_AND_CLEAR(data)
      40 SWAP(3)  42 BUILD_MAP(0)  44 SWAP(2)
 18   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      46 FOR_ITER(to 106)  50 UNPACK_SEQUENCE(2)  54 STORE_FAST_STORE_FAST(name, data)
      56 LOAD_FAST_BORROW(name)  58 LOAD_GLOBAL(json)  68 LOAD_ATTR(loads)  88 PUSH_NULL
      90 LOAD_FAST_BORROW(data)  92 CALL(1)  100 MAP_ADD(2)  102 JUMP_BACKWARD(to 46)
 18   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      106 END_FOR  108 POP_ITER  110 SWAP(3)  112 STORE_FAST(data)  114 STORE_FAST(name)
      116 RETURN_VALUE
  -   (compiler-generated)
      118 SWAP(2)  120 POP_TOP
 18   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      122 SWAP(3)  124 STORE_FAST(data)  126 STORE_FAST(name)  128 RERAISE(0)
```

#### `update`

```text
 20   def update(db, args):
      0 RESUME(0)
 21   if args.action == "apply":
      2 LOAD_FAST_BORROW(args)  4 LOAD_ATTR(action)  24 LOAD_CONST('apply')  26 COMPARE_OP(bool(==))
      30 POP_JUMP_IF_FALSE(to 146)  34 NOT_TAKEN
 22   spec = validate(json.loads(args.file.read_text()))
      36 LOAD_GLOBAL(validate + NULL)  46 LOAD_GLOBAL(json)  56 LOAD_ATTR(loads)  76 PUSH_NULL
      78 LOAD_FAST_BORROW(args)  80 LOAD_ATTR(file)  100 LOAD_ATTR(read_text + NULL|self)
      120 CALL(0)  128 CALL(1)  136 CALL(1)  144 STORE_FAST(spec)
 23   with db:
      146 LOAD_FAST(db)  148 COPY(1)  150 LOAD_SPECIAL(__exit__)  152 SWAP(2)  154 SWAP(3)
      156 LOAD_SPECIAL(__enter__)  158 CALL(0)  166 POP_TOP
 24   db.execute("BEGIN IMMEDIATE")
      168 LOAD_FAST_BORROW(db)  170 LOAD_ATTR(execute + NULL|self)  190 LOAD_CONST('BEGIN IMMEDIATE')
      192 CALL(1)  200 POP_TOP
 25   if args.action == "scale":
      202 LOAD_FAST_BORROW(args)  204 LOAD_ATTR(action)  224 LOAD_CONST('scale')  226 COMPARE_OP(bool(==))
      230 POP_JUMP_IF_FALSE(to 344)  234 NOT_TAKEN
 26   spec = specs(db)[args.name]
      236 LOAD_GLOBAL(specs + NULL)  246 LOAD_FAST_BORROW(db)  248 CALL(1)  256 LOAD_FAST_BORROW(args)
      258 LOAD_ATTR(name)  278 BINARY_OP([])  290 STORE_FAST(spec)
 27   spec["replicas"] = args.count
      292 LOAD_FAST_BORROW(args)  294 LOAD_ATTR(count)  314 LOAD_FAST_BORROW(spec)
      316 LOAD_CONST('replicas')  318 STORE_SUBSCR
 28   validate(spec)
      322 LOAD_GLOBAL(validate + NULL)  332 LOAD_FAST_BORROW(spec)  334 CALL(1)  342 POP_TOP
 29   db.execute("INSERT OR REPLACE INTO services VALUES (?,?)", (spec["name"], json.dumps(spec)))
      344 LOAD_FAST_BORROW(db)  346 LOAD_ATTR(execute + NULL|self)  366 LOAD_CONST('INSERT OR REPLACE INTO services VALUES (?,?)')
      368 LOAD_FAST_CHECK(spec)  370 LOAD_CONST('name')  372 BINARY_OP([])  384 LOAD_GLOBAL(json)
      394 LOAD_ATTR(dumps)  414 PUSH_NULL  416 LOAD_FAST_BORROW(spec)  418 CALL(1)  426 BUILD_TUPLE(2)
      428 CALL(2)  436 POP_TOP
 23   with db:
      438 LOAD_CONST(None)  440 LOAD_CONST(None)  442 LOAD_CONST(None)  444 CALL(3)
      452 POP_TOP  454 LOAD_CONST(None)  456 RETURN_VALUE  458 PUSH_EXC_INFO  460 WITH_EXCEPT_START
      462 TO_BOOL  470 POP_JUMP_IF_TRUE(to 478)  474 NOT_TAKEN  476 RERAISE(2)
 23   with db:
      478 POP_TOP  480 POP_EXCEPT  482 POP_TOP  484 POP_TOP  486 POP_TOP  488 LOAD_CONST(None)
      490 RETURN_VALUE
  -   (compiler-generated)
      492 COPY(3)  494 POP_EXCEPT  496 RERAISE(1)
```

#### `status`

```text
 32   def status(db):
      0 RESUME(0)
 33   row = db.execute("SELECT updated,data FROM inventory WHERE id=1").fetchone()
      2 LOAD_FAST_BORROW(db)  4 LOAD_ATTR(execute + NULL|self)  24 LOAD_CONST('SELECT updated,data FROM inventory WHERE id=1')
      26 CALL(1)  34 LOAD_ATTR(fetchone + NULL|self)  54 CALL(0)  62 STORE_FAST(row)
 34   decision = None
      64 LOAD_CONST(None)  66 STORE_FAST(decision)
 35   if db.execute("SELECT 1 FROM sqlite_master WHERE name='decision'").fetchone():
      68 LOAD_FAST_BORROW(db)  70 LOAD_ATTR(execute + NULL|self)  90 LOAD_CONST("SELECT 1 FROM sqlite_master WHERE name='decision'")
      92 CALL(1)  100 LOAD_ATTR(fetchone + NULL|self)  120 CALL(0)  128 TO_BOOL  136 POP_JUMP_IF_FALSE(to 262)
      140 NOT_TAKEN
 36   last = db.execute("SELECT term,leader,pid FROM decision WHERE id=1").fetchone()
      142 LOAD_FAST_BORROW(db)  144 LOAD_ATTR(execute + NULL|self)  164 LOAD_CONST('SELECT term,leader,pid FROM decision WHERE id=1')
      166 CALL(1)  174 LOAD_ATTR(fetchone + NULL|self)  194 CALL(0)  202 STORE_FAST(last)
 37   if last:
      204 LOAD_FAST_BORROW(last)  206 TO_BOOL  214 POP_JUMP_IF_FALSE(to 262)  218 NOT_TAKEN
 38   decision = dict(zip(("term", "leader", "pid"), last))
      220 LOAD_GLOBAL(dict + NULL)  230 LOAD_GLOBAL(zip + NULL)  240 LOAD_CONST(('term', 'leader', 'pid'))
      242 LOAD_FAST_BORROW(last)  244 CALL(2)  252 CALL(1)  260 STORE_FAST(decision)
 39   return dict(desired=specs(db), last_decision=decision, updated=row[0] if row else None,
      262 LOAD_GLOBAL(dict + NULL)  272 LOAD_GLOBAL(specs + NULL)  282 LOAD_FAST_BORROW(db)
      284 CALL(1)  292 LOAD_FAST_LOAD_FAST(decision, row)  294 TO_BOOL  302 POP_JUMP_IF_FALSE(to 326)
      306 NOT_TAKEN  308 LOAD_FAST_BORROW(row)  310 LOAD_SMALL_INT(0)  312 BINARY_OP([])
      324 JUMP_FORWARD(to 328)
 39   return dict(desired=specs(db), last_decision=decision, updated=row[0] if row else None,
      326 LOAD_CONST(None)
 40   inventory=json.loads(row[1]) if row else None)
      328 LOAD_FAST_BORROW(row)  330 TO_BOOL  338 POP_JUMP_IF_FALSE(to 412)  342 NOT_TAKEN
      344 LOAD_GLOBAL(json)  354 LOAD_ATTR(loads)  374 PUSH_NULL  376 LOAD_FAST_BORROW(row)
      378 LOAD_SMALL_INT(1)  380 BINARY_OP([])  392 CALL(1)
 39   return dict(desired=specs(db), last_decision=decision, updated=row[0] if row else None,
      400 LOAD_CONST(('desired', 'last_decision', 'updated', 'inventory'))  402 CALL_KW(4)
      410 RETURN_VALUE
 40   inventory=json.loads(row[1]) if row else None)
      412 LOAD_CONST(None)
 39   return dict(desired=specs(db), last_decision=decision, updated=row[0] if row else None,
      414 LOAD_CONST(('desired', 'last_decision', 'updated', 'inventory'))  416 CALL_KW(4)
      424 RETURN_VALUE
```

#### `main`

```text
 43   def main():
      0 RESUME(0)
 44   parser = argparse.ArgumentParser()
      2 LOAD_GLOBAL(argparse)  12 LOAD_ATTR(ArgumentParser)  32 PUSH_NULL  34 CALL(0)
      42 STORE_FAST(parser)
 45   parser.add_argument("--db", default="cluster.db")
      44 LOAD_FAST_BORROW(parser)  46 LOAD_ATTR(add_argument + NULL|self)  66 LOAD_CONST('--db')
      68 LOAD_CONST('cluster.db')  70 LOAD_CONST(('default',))  72 CALL_KW(2)  80 POP_TOP
 46   actions = parser.add_subparsers(dest="action", required=True)
      82 LOAD_FAST_BORROW(parser)  84 LOAD_ATTR(add_subparsers + NULL|self)  104 LOAD_CONST('action')
      106 LOAD_CONST(True)  108 LOAD_CONST(('dest', 'required'))  110 CALL_KW(2)  118 STORE_FAST(actions)
 47   actions.add_parser("apply").add_argument("file", type=Path)
      120 LOAD_FAST_BORROW(actions)  122 LOAD_ATTR(add_parser + NULL|self)  142 LOAD_CONST('apply')
      144 CALL(1)  152 LOAD_ATTR(add_argument + NULL|self)  172 LOAD_CONST('file')
      174 LOAD_GLOBAL(Path)  184 LOAD_CONST(('type',))  186 CALL_KW(2)  194 POP_TOP
 48   scale = actions.add_parser("scale")
      196 LOAD_FAST_BORROW(actions)  198 LOAD_ATTR(add_parser + NULL|self)  218 LOAD_CONST('scale')
      220 CALL(1)  228 STORE_FAST(scale)
 49   scale.add_argument("name")
      230 LOAD_FAST_BORROW(scale)  232 LOAD_ATTR(add_argument + NULL|self)  252 LOAD_CONST('name')
      254 CALL(1)  262 POP_TOP
 50   scale.add_argument("count", type=int)
      264 LOAD_FAST_BORROW(scale)  266 LOAD_ATTR(add_argument + NULL|self)  286 LOAD_CONST('count')
      288 LOAD_GLOBAL(int)  298 LOAD_CONST(('type',))  300 CALL_KW(2)  308 POP_TOP
 51   actions.add_parser("status")
      310 LOAD_FAST_BORROW(actions)  312 LOAD_ATTR(add_parser + NULL|self)  332 LOAD_CONST('status')
      334 CALL(1)  342 POP_TOP
 52   args = parser.parse_args()
      344 LOAD_FAST_BORROW(parser)  346 LOAD_ATTR(parse_args + NULL|self)  366 CALL(0)
      374 STORE_FAST(args)
 53   with closing(connect(args.db)) as db:
      376 LOAD_GLOBAL(closing + NULL)  386 LOAD_GLOBAL(connect + NULL)  396 LOAD_FAST_BORROW(args)
      398 LOAD_ATTR(db)  418 CALL(1)  426 CALL(1)  434 COPY(1)  436 LOAD_SPECIAL(__exit__)
      438 SWAP(2)  440 SWAP(3)  442 LOAD_SPECIAL(__enter__)  444 CALL(0)  452 STORE_FAST(db)
 54   try:
      454 NOP
 55   if args.action != "status":
      456 LOAD_FAST_BORROW(args)  458 LOAD_ATTR(action)  478 LOAD_CONST('status')
      480 COMPARE_OP(bool(!=))  484 POP_JUMP_IF_FALSE(to 512)  488 NOT_TAKEN
 56   update(db, args)
      490 LOAD_GLOBAL(update + NULL)  500 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, args)
      502 CALL(2)  510 POP_TOP
 57   print(json.dumps(status(db), indent=2, sort_keys=True))
      512 LOAD_GLOBAL(print + NULL)  522 LOAD_GLOBAL(json)  532 LOAD_ATTR(dumps)  552 PUSH_NULL
      554 LOAD_GLOBAL(status + NULL)  564 LOAD_FAST_BORROW(db)  566 CALL(1)  574 LOAD_SMALL_INT(2)
      576 LOAD_CONST(True)  578 LOAD_CONST(('indent', 'sort_keys'))  580 CALL_KW(3)
      588 CALL(1)  596 POP_TOP
 53   with closing(connect(args.db)) as db:
      598 LOAD_CONST(None)  600 LOAD_CONST(None)  602 LOAD_CONST(None)  604 CALL(3)
      612 POP_TOP  614 LOAD_CONST(None)  616 RETURN_VALUE
  -   (compiler-generated)
      618 PUSH_EXC_INFO
 58   except (ValueError, KeyError, OSError) as error:
      620 LOAD_GLOBAL(ValueError)  630 LOAD_GLOBAL(KeyError)  640 LOAD_GLOBAL(OSError)
      650 BUILD_TUPLE(3)  652 CHECK_EXC_MATCH  654 POP_JUMP_IF_FALSE(to 732)  658 NOT_TAKEN
      660 STORE_FAST(error)
 59   parser.error(str(error))
      662 LOAD_FAST(parser)  664 LOAD_ATTR(error + NULL|self)  684 LOAD_GLOBAL(str + NULL)
      694 LOAD_FAST(error)  696 CALL(1)  704 CALL(1)  712 POP_TOP  714 POP_EXCEPT  716 LOAD_CONST(None)
      718 STORE_FAST(error)  720 DELETE_FAST(error)  722 JUMP_BACKWARD_NO_INTERRUPT(to 598)
  -   (compiler-generated)
      724 LOAD_CONST(None)  726 STORE_FAST(error)  728 DELETE_FAST(error)  730 RERAISE(1)
 58   except (ValueError, KeyError, OSError) as error:
      732 RERAISE(0)
  -   (compiler-generated)
      734 COPY(3)  736 POP_EXCEPT  738 RERAISE(1)
 53   with closing(connect(args.db)) as db:
      740 PUSH_EXC_INFO  742 WITH_EXCEPT_START  744 TO_BOOL  752 POP_JUMP_IF_TRUE(to 760)
      756 NOT_TAKEN  758 RERAISE(2)
 53   with closing(connect(args.db)) as db:
      760 POP_TOP  762 POP_EXCEPT  764 POP_TOP  766 POP_TOP  768 POP_TOP  770 LOAD_CONST(None)
      772 RETURN_VALUE
  -   (compiler-generated)
      774 COPY(3)  776 POP_EXCEPT  778 RERAISE(1)
```

### `test_votes.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import sqlite3
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(sqlite3)  8 STORE_NAME(sqlite3)
  2   import unittest
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(unittest)  16 STORE_NAME(unittest)
  3   from minikube_py.controlplane.votes import grant, majority, prepare
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(('grant', 'majority', 'prepare'))  22 IMPORT_NAME(minikube_py.controlplane.votes)
      24 IMPORT_FROM(grant)  26 STORE_NAME(grant)  28 IMPORT_FROM(majority)  30 STORE_NAME(majority)
      32 IMPORT_FROM(prepare)  34 STORE_NAME(prepare)  36 POP_TOP
  6   class ElectionTest(unittest.TestCase):
      38 LOAD_BUILD_CLASS  40 PUSH_NULL  42 LOAD_CONST(ElectionTest)  44 MAKE_FUNCTION
      46 LOAD_CONST('ElectionTest')  48 LOAD_NAME(unittest)  50 LOAD_ATTR(TestCase)
      70 CALL(3)  78 STORE_NAME(ElectionTest)  80 LOAD_CONST(None)  82 RETURN_VALUE
```

#### `ElectionTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  6   class ElectionTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('ElectionTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(6)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  7   def test_fencing(self):
      20 LOAD_CONST(test_fencing)  22 MAKE_FUNCTION  24 STORE_NAME(test_fencing)
 21   def test_stale_decisions(self):
      26 LOAD_CONST(test_stale_decisions)  28 MAKE_FUNCTION  30 STORE_NAME(test_stale_decisions)
      32 LOAD_CONST(())  34 STORE_NAME(__static_attributes__)  36 LOAD_FAST_BORROW(__classdict__)
      38 STORE_NAME(__classdictcell__)  40 LOAD_CONST(None)  42 RETURN_VALUE
```

#### `ElectionTest.test_fencing`

```text
  7   def test_fencing(self):
      0 RESUME(0)
  8   db = sqlite3.connect(":memory:")
      2 LOAD_GLOBAL(sqlite3)  12 LOAD_ATTR(connect)  32 PUSH_NULL  34 LOAD_CONST(':memory:')
      36 CALL(1)  44 STORE_FAST(db)
  9   self.addCleanup(db.close)
      46 LOAD_FAST_BORROW(self)  48 LOAD_ATTR(addCleanup + NULL|self)  68 LOAD_FAST_BORROW(db)
      70 LOAD_ATTR(close)  90 CALL(1)  98 POP_TOP
 10   prepare(db)
      100 LOAD_GLOBAL(prepare + NULL)  110 LOAD_FAST_BORROW(db)  112 CALL(1)  120 POP_TOP
 11   self.assertTrue(grant(db, 0, 1, 0))
      122 LOAD_FAST_BORROW(self)  124 LOAD_ATTR(assertTrue + NULL|self)  144 LOAD_GLOBAL(grant + NULL)
      154 LOAD_FAST_BORROW(db)  156 LOAD_SMALL_INT(0)  158 LOAD_SMALL_INT(1)  160 LOAD_SMALL_INT(0)
      162 CALL(4)  170 CALL(1)  178 POP_TOP
 12   self.assertFalse(majority(db, 1, 0))
      180 LOAD_FAST_BORROW(self)  182 LOAD_ATTR(assertFalse + NULL|self)  202 LOAD_GLOBAL(majority + NULL)
      212 LOAD_FAST_BORROW(db)  214 LOAD_SMALL_INT(1)  216 LOAD_SMALL_INT(0)  218 CALL(3)
      226 CALL(1)  234 POP_TOP
 13   self.assertTrue(grant(db, 1, 1, 0))
      236 LOAD_FAST_BORROW(self)  238 LOAD_ATTR(assertTrue + NULL|self)  258 LOAD_GLOBAL(grant + NULL)
      268 LOAD_FAST_BORROW(db)  270 LOAD_SMALL_INT(1)  272 LOAD_SMALL_INT(1)  274 LOAD_SMALL_INT(0)
      276 CALL(4)  284 CALL(1)  292 POP_TOP
 14   self.assertTrue(grant(db, 1, 1, 0))
      294 LOAD_FAST_BORROW(self)  296 LOAD_ATTR(assertTrue + NULL|self)  316 LOAD_GLOBAL(grant + NULL)
      326 LOAD_FAST_BORROW(db)  328 LOAD_SMALL_INT(1)  330 LOAD_SMALL_INT(1)  332 LOAD_SMALL_INT(0)
      334 CALL(4)  342 CALL(1)  350 POP_TOP
 15   self.assertFalse(grant(db, 1, 1, 2))
      352 LOAD_FAST_BORROW(self)  354 LOAD_ATTR(assertFalse + NULL|self)  374 LOAD_GLOBAL(grant + NULL)
      384 LOAD_FAST_BORROW(db)  386 LOAD_SMALL_INT(1)  388 LOAD_SMALL_INT(1)  390 LOAD_SMALL_INT(2)
      392 CALL(4)  400 CALL(1)  408 POP_TOP
 16   self.assertTrue(majority(db, 1, 0))
      410 LOAD_FAST_BORROW(self)  412 LOAD_ATTR(assertTrue + NULL|self)  432 LOAD_GLOBAL(majority + NULL)
      442 LOAD_FAST_BORROW(db)  444 LOAD_SMALL_INT(1)  446 LOAD_SMALL_INT(0)  448 CALL(3)
      456 CALL(1)  464 POP_TOP
 17   self.assertTrue(grant(db, 2, 2, 2))
      466 LOAD_FAST_BORROW(self)  468 LOAD_ATTR(assertTrue + NULL|self)  488 LOAD_GLOBAL(grant + NULL)
      498 LOAD_FAST_BORROW(db)  500 LOAD_SMALL_INT(2)  502 LOAD_SMALL_INT(2)  504 LOAD_SMALL_INT(2)
      506 CALL(4)  514 CALL(1)  522 POP_TOP
 18   self.assertFalse(majority(db, 1, 0))
      524 LOAD_FAST_BORROW(self)  526 LOAD_ATTR(assertFalse + NULL|self)  546 LOAD_GLOBAL(majority + NULL)
      556 LOAD_FAST_BORROW(db)  558 LOAD_SMALL_INT(1)  560 LOAD_SMALL_INT(0)  562 CALL(3)
      570 CALL(1)  578 POP_TOP
 19   self.assertFalse(grant(db, 2, 1, 0))
      580 LOAD_FAST_BORROW(self)  582 LOAD_ATTR(assertFalse + NULL|self)  602 LOAD_GLOBAL(grant + NULL)
      612 LOAD_FAST_BORROW(db)  614 LOAD_SMALL_INT(2)  616 LOAD_SMALL_INT(1)  618 LOAD_SMALL_INT(0)
      620 CALL(4)  628 CALL(1)  636 POP_TOP  638 LOAD_CONST(None)  640 RETURN_VALUE
```

#### `ElectionTest.test_stale_decisions`

```text
 21   def test_stale_decisions(self):
      0 RESUME(0)
 22   from argparse import Namespace
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(('Namespace',))  6 IMPORT_NAME(argparse)  8 IMPORT_FROM(Namespace)
      10 STORE_FAST(Namespace)  12 POP_TOP
 23   from pathlib import Path
      14 LOAD_SMALL_INT(0)  16 LOAD_CONST(('Path',))  18 IMPORT_NAME(pathlib)  20 IMPORT_FROM(Path)
      22 STORE_FAST(Path)  24 POP_TOP
 24   from minikube_py.cli import connect, status, update
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('connect', 'status', 'update'))  30 IMPORT_NAME(minikube_py.cli)
      32 IMPORT_FROM(connect)  34 STORE_FAST(connect)  36 IMPORT_FROM(status)  38 STORE_FAST(status)
      40 IMPORT_FROM(update)  42 STORE_FAST(update)  44 POP_TOP
 25   from minikube_py.controlplane.decision import initialize, publish, read
      46 LOAD_SMALL_INT(0)  48 LOAD_CONST(('initialize', 'publish', 'read'))  50 IMPORT_NAME(minikube_py.controlplane.decision)
      52 IMPORT_FROM(initialize)  54 STORE_FAST(initialize)  56 IMPORT_FROM(publish)
      58 STORE_FAST(publish)  60 IMPORT_FROM(read)  62 STORE_FAST(read)  64 POP_TOP
 27   db = connect(":memory:")
      66 LOAD_FAST_BORROW(connect)  68 PUSH_NULL  70 LOAD_CONST(':memory:')  72 CALL(1)
      80 STORE_FAST(db)
 28   self.addCleanup(db.close)
      82 LOAD_FAST_BORROW(self)  84 LOAD_ATTR(addCleanup + NULL|self)  104 LOAD_FAST_BORROW(db)
      106 LOAD_ATTR(close)  126 CALL(1)  134 POP_TOP
 29   initialize(db)
      136 LOAD_FAST_BORROW(initialize)  138 PUSH_NULL  140 LOAD_FAST_BORROW(db)  142 CALL(1)
      150 POP_TOP
 30   self.assertIsNone(read(db))
      152 LOAD_FAST_BORROW(self)  154 LOAD_ATTR(assertIsNone + NULL|self)  174 LOAD_FAST_BORROW(read)
      176 PUSH_NULL  178 LOAD_FAST_BORROW(db)  180 CALL(1)  188 CALL(1)  196 POP_TOP
 31   grant(db, 0, 1, 0)
      198 LOAD_GLOBAL(grant + NULL)  208 LOAD_FAST_BORROW(db)  210 LOAD_SMALL_INT(0)
      212 LOAD_SMALL_INT(1)  214 LOAD_SMALL_INT(0)  216 CALL(4)  224 POP_TOP
 32   self.assertFalse(publish(db, 1, 0))
      226 LOAD_FAST_BORROW(self)  228 LOAD_ATTR(assertFalse + NULL|self)  248 LOAD_FAST_BORROW(publish)
      250 PUSH_NULL  252 LOAD_FAST_BORROW(db)  254 LOAD_SMALL_INT(1)  256 LOAD_SMALL_INT(0)
      258 CALL(3)  266 CALL(1)  274 POP_TOP
 33   grant(db, 1, 1, 0)
      276 LOAD_GLOBAL(grant + NULL)  286 LOAD_FAST_BORROW(db)  288 LOAD_SMALL_INT(1)
      290 LOAD_SMALL_INT(1)  292 LOAD_SMALL_INT(0)  294 CALL(4)  302 POP_TOP
 34   self.assertTrue(publish(db, 1, 0))
      304 LOAD_FAST_BORROW(self)  306 LOAD_ATTR(assertTrue + NULL|self)  326 LOAD_FAST_BORROW(publish)
      328 PUSH_NULL  330 LOAD_FAST_BORROW(db)  332 LOAD_SMALL_INT(1)  334 LOAD_SMALL_INT(0)
      336 CALL(3)  344 CALL(1)  352 POP_TOP
 35   self.assertEqual(read(db), ({}, {}))
      354 LOAD_FAST_BORROW(self)  356 LOAD_ATTR(assertEqual + NULL|self)  376 LOAD_FAST_BORROW(read)
      378 PUSH_NULL  380 LOAD_FAST_BORROW(db)  382 CALL(1)  390 BUILD_MAP(0)  392 BUILD_MAP(0)
      394 BUILD_TUPLE(2)  396 CALL(2)  404 POP_TOP
 36   update(db, Namespace(action="apply", file=Path("demo.json")))
      406 LOAD_FAST_BORROW(update)  408 PUSH_NULL  410 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, Namespace)
      412 PUSH_NULL  414 LOAD_CONST('apply')  416 LOAD_FAST_BORROW(Path)  418 PUSH_NULL
      420 LOAD_CONST('demo.json')  422 CALL(1)  430 LOAD_CONST(('action', 'file'))
      432 CALL_KW(2)  440 CALL(2)  448 POP_TOP
 37   self.assertIsNone(read(db))
      450 LOAD_FAST_BORROW(self)  452 LOAD_ATTR(assertIsNone + NULL|self)  472 LOAD_FAST_BORROW(read)
      474 PUSH_NULL  476 LOAD_FAST_BORROW(db)  478 CALL(1)  486 CALL(1)  494 POP_TOP
 38   self.assertTrue(publish(db, 1, 0))
      496 LOAD_FAST_BORROW(self)  498 LOAD_ATTR(assertTrue + NULL|self)  518 LOAD_FAST_BORROW(publish)
      520 PUSH_NULL  522 LOAD_FAST_BORROW(db)  524 LOAD_SMALL_INT(1)  526 LOAD_SMALL_INT(0)
      528 CALL(3)  536 CALL(1)  544 POP_TOP
 39   self.assertEqual(len(read(db)[1]), 3)
      546 LOAD_FAST_BORROW(self)  548 LOAD_ATTR(assertEqual + NULL|self)  568 LOAD_GLOBAL(len + NULL)
      578 LOAD_FAST_BORROW(read)  580 PUSH_NULL  582 LOAD_FAST_BORROW(db)  584 CALL(1)
      592 LOAD_SMALL_INT(1)  594 BINARY_OP([])  606 CALL(1)  614 LOAD_SMALL_INT(3)  616 CALL(2)
      624 POP_TOP
 40   self.assertEqual(status(db)["last_decision"]["leader"], 0)
      626 LOAD_FAST_BORROW(self)  628 LOAD_ATTR(assertEqual + NULL|self)  648 LOAD_FAST_BORROW(status)
      650 PUSH_NULL  652 LOAD_FAST_BORROW(db)  654 CALL(1)  662 LOAD_CONST('last_decision')
      664 BINARY_OP([])  676 LOAD_CONST('leader')  678 BINARY_OP([])  690 LOAD_SMALL_INT(0)
      692 CALL(2)  700 POP_TOP
 41   grant(db, 2, 2, 2)
      702 LOAD_GLOBAL(grant + NULL)  712 LOAD_FAST_BORROW(db)  714 LOAD_SMALL_INT(2)
      716 LOAD_SMALL_INT(2)  718 LOAD_SMALL_INT(2)  720 CALL(4)  728 POP_TOP
 42   self.assertIsNone(read(db))
      730 LOAD_FAST_BORROW(self)  732 LOAD_ATTR(assertIsNone + NULL|self)  752 LOAD_FAST_BORROW(read)
      754 PUSH_NULL  756 LOAD_FAST_BORROW(db)  758 CALL(1)  766 CALL(1)  774 POP_TOP
 43   self.assertFalse(publish(db, 1, 0))
      776 LOAD_FAST_BORROW(self)  778 LOAD_ATTR(assertFalse + NULL|self)  798 LOAD_FAST_BORROW(publish)
      800 PUSH_NULL  802 LOAD_FAST_BORROW(db)  804 LOAD_SMALL_INT(1)  806 LOAD_SMALL_INT(0)
      808 CALL(3)  816 CALL(1)  824 POP_TOP  826 LOAD_CONST(None)  828 RETURN_VALUE
```
