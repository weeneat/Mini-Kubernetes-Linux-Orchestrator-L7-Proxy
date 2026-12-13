# 044 — Expose version rollout and local leader fault injection in the CLI

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `2304853`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/044-perf-operator.md`.

- `minikube_py/cli.py` at blob `a6bd9ca89754084709a6c6c8e8834cea569c86c1`
- `test_cluster.py` at blob `bc3de7e242f3215ddee32dc7e749bbd1eaf144e9`

`python3 -m unittest -v test_cluster test_votes` passed seven tests. CLI rollout completed with zero errors in 1,302 requests. CLI-triggered leader loss reached a new decision in 365 ms with 704 successful GETs through scale-out.

The rollout sends continuous requests in a parallel thread. The comparison
uses client latency during this test. It includes network waits and worker
execution. The separate failover test starts its clock before launching the
CLI and observes 365.08 ms to a new decision. That total includes interpreter
startup, SQL locks, procfs access and the election timeout. It cannot isolate
the cost of pidfd operations. Holding one pidfd adds constant descriptor use.

[Step-by-step explanation](044-explain-operator.md)

### Reproduce the measurement

```sh
python3 -m unittest -v test_cluster test_votes
```

Batch times in nanoseconds, including one initial warm-up excluded from the calculations, were 94132405, 95885034, 105660539, 100012888, 99492915, 94848694, 105407044, 99250352, 100163839, 91914576, 99672214, 82349047, 98780835. Each batch covers 100 complete sequential requests. The final incomplete batch also contributes to the full-run counts below.

- Mean = 1173437977 / 1200 = **977864.98 ns/op**.
- Idealized target under best observed conditions = 82349047 / 100 = 823490.47 ns/op. Gap = 154374.51 ns/op (18.75%).
- Practical third-fastest batch = 94848694 / 100 = 948486.94 ns/op. Gap = 29378.04 ns/op (3.10%).

Each percentage is (mean / target − 1) × 100. Three batches reached the practical target. The idealized estimate assumes the fastest batch could be sustained. This finite run cannot establish a physical limit.
All 1302 timed GETs including warm-up and the tail took a combined 1269616257 ns inside the client measurement intervals. Observed 0 errors. Samples exclude client close and time between requests.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/cli.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import argparse
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(argparse)  8 STORE_NAME(argparse)
  2   import json
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(json)  16 STORE_NAME(json)
  3   import os
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(os)  24 STORE_NAME(os)
  4   import signal
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(signal)  32 STORE_NAME(signal)
  5   import time
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(time)  40 STORE_NAME(time)
  6   import sqlite3
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(None)  46 IMPORT_NAME(sqlite3)  48 STORE_NAME(sqlite3)
  7   from contextlib import closing
      50 LOAD_SMALL_INT(0)  52 LOAD_CONST(('closing',))  54 IMPORT_NAME(contextlib)
      56 IMPORT_FROM(closing)  58 STORE_NAME(closing)  60 POP_TOP
  8   from pathlib import Path
      62 LOAD_SMALL_INT(0)  64 LOAD_CONST(('Path',))  66 IMPORT_NAME(pathlib)  68 IMPORT_FROM(Path)
      70 STORE_NAME(Path)  72 POP_TOP
 10   from minikube_py.controlplane.spec import validate
      74 LOAD_SMALL_INT(0)  76 LOAD_CONST(('validate',))  78 IMPORT_NAME(minikube_py.controlplane.spec)
      80 IMPORT_FROM(validate)  82 STORE_NAME(validate)  84 POP_TOP
 11   from minikube_py.controlplane.votes import majority
      86 LOAD_SMALL_INT(0)  88 LOAD_CONST(('majority',))  90 IMPORT_NAME(minikube_py.controlplane.votes)
      92 IMPORT_FROM(majority)  94 STORE_NAME(majority)  96 POP_TOP
 14   def connect(path):
      98 LOAD_CONST(connect)  100 MAKE_FUNCTION  102 STORE_NAME(connect)
 21   def specs(db):
      104 LOAD_CONST(specs)  106 MAKE_FUNCTION  108 STORE_NAME(specs)
 24   def update(db, args):
      110 LOAD_CONST(update)  112 MAKE_FUNCTION  114 STORE_NAME(update)
 39   def status(db):
      116 LOAD_CONST(status)  118 MAKE_FUNCTION  120 STORE_NAME(status)
 50   def kill_leader(db, path):
      122 LOAD_CONST(kill_leader)  124 MAKE_FUNCTION  126 STORE_NAME(kill_leader)
 78   def main():
      128 LOAD_CONST(main)  130 MAKE_FUNCTION  132 STORE_NAME(main)
103   if __name__ == "__main__":
      134 LOAD_NAME(__name__)  136 LOAD_CONST('__main__')  138 COMPARE_OP(bool(==))
      142 POP_JUMP_IF_FALSE(to 166)  146 NOT_TAKEN
104   main()
      148 LOAD_NAME(main)  150 PUSH_NULL  152 CALL(0)  160 POP_TOP  162 LOAD_CONST(None)
      164 RETURN_VALUE
103   if __name__ == "__main__":
      166 LOAD_CONST(None)  168 RETURN_VALUE
```

#### `connect`

```text
 14   def connect(path):
      0 RESUME(0)
 15   db = sqlite3.connect(path)
      2 LOAD_GLOBAL(sqlite3)  12 LOAD_ATTR(connect)  32 PUSH_NULL  34 LOAD_FAST_BORROW(path)
      36 CALL(1)  44 STORE_FAST(db)
 16   db.execute("CREATE TABLE IF NOT EXISTS services(name TEXT PRIMARY KEY, spec TEXT NOT NULL)")
      46 LOAD_FAST_BORROW(db)  48 LOAD_ATTR(execute + NULL|self)  68 LOAD_CONST('CREATE TABLE IF NOT EXISTS services(name TEXT PRIMARY KEY, spec TEXT NOT NULL)')
      70 CALL(1)  78 POP_TOP
 17   db.execute("CREATE TABLE IF NOT EXISTS inventory(id INTEGER PRIMARY KEY, updated REAL, data TEXT)")
      80 LOAD_FAST_BORROW(db)  82 LOAD_ATTR(execute + NULL|self)  102 LOAD_CONST('CREATE TABLE IF NOT EXISTS inventory(id INTEGER PRIMARY KEY, updated REAL, data TEXT)')
      104 CALL(1)  112 POP_TOP
 18   db.execute("CREATE TABLE IF NOT EXISTS traffic(name TEXT PRIMARY KEY, seen REAL, ports TEXT)")
      114 LOAD_FAST_BORROW(db)  116 LOAD_ATTR(execute + NULL|self)  136 LOAD_CONST('CREATE TABLE IF NOT EXISTS traffic(name TEXT PRIMARY KEY, seen REAL, ports TEXT)')
      138 CALL(1)  146 POP_TOP
 19   return db
      148 LOAD_FAST_BORROW(db)  150 RETURN_VALUE
```

#### `specs`

```text
 21   def specs(db):
      0 RESUME(0)
 22   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      2 LOAD_FAST_BORROW(db)  4 LOAD_ATTR(execute + NULL|self)  24 LOAD_CONST('SELECT name,spec FROM services')
      26 CALL(1)  34 GET_ITER  36 LOAD_FAST_AND_CLEAR(name)  38 LOAD_FAST_AND_CLEAR(data)
      40 SWAP(3)  42 BUILD_MAP(0)  44 SWAP(2)
 22   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      46 FOR_ITER(to 106)  50 UNPACK_SEQUENCE(2)  54 STORE_FAST_STORE_FAST(name, data)
      56 LOAD_FAST_BORROW(name)  58 LOAD_GLOBAL(json)  68 LOAD_ATTR(loads)  88 PUSH_NULL
      90 LOAD_FAST_BORROW(data)  92 CALL(1)  100 MAP_ADD(2)  102 JUMP_BACKWARD(to 46)
 22   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      106 END_FOR  108 POP_ITER  110 SWAP(3)  112 STORE_FAST(data)  114 STORE_FAST(name)
      116 RETURN_VALUE
  -   (compiler-generated)
      118 SWAP(2)  120 POP_TOP
 22   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      122 SWAP(3)  124 STORE_FAST(data)  126 STORE_FAST(name)  128 RERAISE(0)
```

#### `update`

```text
 24   def update(db, args):
      0 RESUME(0)
 25   if args.action == "apply":
      2 LOAD_FAST_BORROW(args)  4 LOAD_ATTR(action)  24 LOAD_CONST('apply')  26 COMPARE_OP(bool(==))
      30 POP_JUMP_IF_FALSE(to 146)  34 NOT_TAKEN
 26   spec = validate(json.loads(args.file.read_text()))
      36 LOAD_GLOBAL(validate + NULL)  46 LOAD_GLOBAL(json)  56 LOAD_ATTR(loads)  76 PUSH_NULL
      78 LOAD_FAST_BORROW(args)  80 LOAD_ATTR(file)  100 LOAD_ATTR(read_text + NULL|self)
      120 CALL(0)  128 CALL(1)  136 CALL(1)  144 STORE_FAST(spec)
 27   with db:
      146 LOAD_FAST(db)  148 COPY(1)  150 LOAD_SPECIAL(__exit__)  152 SWAP(2)  154 SWAP(3)
      156 LOAD_SPECIAL(__enter__)  158 CALL(0)  166 POP_TOP
 28   db.execute("BEGIN IMMEDIATE")
      168 LOAD_FAST_BORROW(db)  170 LOAD_ATTR(execute + NULL|self)  190 LOAD_CONST('BEGIN IMMEDIATE')
      192 CALL(1)  200 POP_TOP
 29   if args.action in ("scale", "rollout"):
      202 LOAD_FAST_BORROW(args)  204 LOAD_ATTR(action)  224 LOAD_CONST(('scale', 'rollout'))
      226 CONTAINS_OP(in)  230 POP_JUMP_IF_FALSE(to 410)  234 NOT_TAKEN
 30   spec = specs(db)[args.name]
      236 LOAD_GLOBAL(specs + NULL)  246 LOAD_FAST_BORROW(db)  248 CALL(1)  256 LOAD_FAST_BORROW(args)
      258 LOAD_ATTR(name)  278 BINARY_OP([])  290 STORE_FAST(spec)
 31   if args.action == "scale":
      292 LOAD_FAST_BORROW(args)  294 LOAD_ATTR(action)  314 LOAD_CONST('scale')  316 COMPARE_OP(bool(==))
      320 POP_JUMP_IF_FALSE(to 358)  324 NOT_TAKEN
 32   spec["replicas"] = args.count
      326 LOAD_FAST_BORROW(args)  328 LOAD_ATTR(count)  348 LOAD_FAST_BORROW(spec)
      350 LOAD_CONST('replicas')  352 STORE_SUBSCR  356 JUMP_FORWARD(to 388)
 34   spec["version"] = args.version
      358 LOAD_FAST_BORROW(args)  360 LOAD_ATTR(version)  380 LOAD_FAST_BORROW(spec)
      382 LOAD_CONST('version')  384 STORE_SUBSCR
 35   validate(spec)
      388 LOAD_GLOBAL(validate + NULL)  398 LOAD_FAST_BORROW(spec)  400 CALL(1)  408 POP_TOP
 36   db.execute("INSERT OR REPLACE INTO services VALUES (?,?)", (spec["name"], json.dumps(spec)))
      410 LOAD_FAST_BORROW(db)  412 LOAD_ATTR(execute + NULL|self)  432 LOAD_CONST('INSERT OR REPLACE INTO services VALUES (?,?)')
      434 LOAD_FAST_CHECK(spec)  436 LOAD_CONST('name')  438 BINARY_OP([])  450 LOAD_GLOBAL(json)
      460 LOAD_ATTR(dumps)  480 PUSH_NULL  482 LOAD_FAST_BORROW(spec)  484 CALL(1)  492 BUILD_TUPLE(2)
      494 CALL(2)  502 POP_TOP
 27   with db:
      504 LOAD_CONST(None)  506 LOAD_CONST(None)  508 LOAD_CONST(None)  510 CALL(3)
      518 POP_TOP  520 LOAD_CONST(None)  522 RETURN_VALUE  524 PUSH_EXC_INFO  526 WITH_EXCEPT_START
      528 TO_BOOL  536 POP_JUMP_IF_TRUE(to 544)  540 NOT_TAKEN  542 RERAISE(2)
 27   with db:
      544 POP_TOP  546 POP_EXCEPT  548 POP_TOP  550 POP_TOP  552 POP_TOP  554 LOAD_CONST(None)
      556 RETURN_VALUE
  -   (compiler-generated)
      558 COPY(3)  560 POP_EXCEPT  562 RERAISE(1)
```

#### `status`

```text
 39   def status(db):
      0 RESUME(0)
 40   row = db.execute("SELECT updated,data FROM inventory WHERE id=1").fetchone()
      2 LOAD_FAST_BORROW(db)  4 LOAD_ATTR(execute + NULL|self)  24 LOAD_CONST('SELECT updated,data FROM inventory WHERE id=1')
      26 CALL(1)  34 LOAD_ATTR(fetchone + NULL|self)  54 CALL(0)  62 STORE_FAST(row)
 41   decision = None
      64 LOAD_CONST(None)  66 STORE_FAST(decision)
 42   if db.execute("SELECT 1 FROM sqlite_master WHERE name='decision'").fetchone():
      68 LOAD_FAST_BORROW(db)  70 LOAD_ATTR(execute + NULL|self)  90 LOAD_CONST("SELECT 1 FROM sqlite_master WHERE name='decision'")
      92 CALL(1)  100 LOAD_ATTR(fetchone + NULL|self)  120 CALL(0)  128 TO_BOOL  136 POP_JUMP_IF_FALSE(to 262)
      140 NOT_TAKEN
 43   last = db.execute("SELECT term,leader,pid FROM decision WHERE id=1").fetchone()
      142 LOAD_FAST_BORROW(db)  144 LOAD_ATTR(execute + NULL|self)  164 LOAD_CONST('SELECT term,leader,pid FROM decision WHERE id=1')
      166 CALL(1)  174 LOAD_ATTR(fetchone + NULL|self)  194 CALL(0)  202 STORE_FAST(last)
 44   if last:
      204 LOAD_FAST_BORROW(last)  206 TO_BOOL  214 POP_JUMP_IF_FALSE(to 262)  218 NOT_TAKEN
 45   decision = dict(zip(("term", "leader", "pid"), last))
      220 LOAD_GLOBAL(dict + NULL)  230 LOAD_GLOBAL(zip + NULL)  240 LOAD_CONST(('term', 'leader', 'pid'))
      242 LOAD_FAST_BORROW(last)  244 CALL(2)  252 CALL(1)  260 STORE_FAST(decision)
 46   return dict(desired=specs(db), last_decision=decision, updated=row[0] if row else None,
      262 LOAD_GLOBAL(dict + NULL)  272 LOAD_GLOBAL(specs + NULL)  282 LOAD_FAST_BORROW(db)
      284 CALL(1)  292 LOAD_FAST_LOAD_FAST(decision, row)  294 TO_BOOL  302 POP_JUMP_IF_FALSE(to 326)
      306 NOT_TAKEN  308 LOAD_FAST_BORROW(row)  310 LOAD_SMALL_INT(0)  312 BINARY_OP([])
      324 JUMP_FORWARD(to 328)
 46   return dict(desired=specs(db), last_decision=decision, updated=row[0] if row else None,
      326 LOAD_CONST(None)
 47   inventory=json.loads(row[1]) if row else None)
      328 LOAD_FAST_BORROW(row)  330 TO_BOOL  338 POP_JUMP_IF_FALSE(to 412)  342 NOT_TAKEN
      344 LOAD_GLOBAL(json)  354 LOAD_ATTR(loads)  374 PUSH_NULL  376 LOAD_FAST_BORROW(row)
      378 LOAD_SMALL_INT(1)  380 BINARY_OP([])  392 CALL(1)
 46   return dict(desired=specs(db), last_decision=decision, updated=row[0] if row else None,
      400 LOAD_CONST(('desired', 'last_decision', 'updated', 'inventory'))  402 CALL_KW(4)
      410 RETURN_VALUE
 47   inventory=json.loads(row[1]) if row else None)
      412 LOAD_CONST(None)
 46   return dict(desired=specs(db), last_decision=decision, updated=row[0] if row else None,
      414 LOAD_CONST(('desired', 'last_decision', 'updated', 'inventory'))  416 CALL_KW(4)
      424 RETURN_VALUE
```

#### `kill_leader`

```text
 50   def kill_leader(db, path):
      0 RESUME(0)
 52   with db:
      2 LOAD_FAST(db)  4 COPY(1)  6 LOAD_SPECIAL(__exit__)  8 SWAP(2)  10 SWAP(3)  12 LOAD_SPECIAL(__enter__)
      14 CALL(0)  22 POP_TOP
 53   db.execute("BEGIN IMMEDIATE")
      24 LOAD_FAST_BORROW(db)  26 LOAD_ATTR(execute + NULL|self)  46 LOAD_CONST('BEGIN IMMEDIATE')
      48 CALL(1)  56 POP_TOP
 54   leader = status(db)["last_decision"]
      58 LOAD_GLOBAL(status + NULL)  68 LOAD_FAST_BORROW(db)  70 CALL(1)  78 LOAD_CONST('last_decision')
      80 BINARY_OP([])  92 STORE_FAST(leader)
 55   if not leader:
      94 LOAD_FAST_BORROW(leader)  96 TO_BOOL  104 POP_JUMP_IF_TRUE(to 132)  108 NOT_TAKEN
 56   raise ValueError("no controller decision")
      110 LOAD_GLOBAL(ValueError + NULL)  120 LOAD_CONST('no controller decision')
      122 CALL(1)  130 RAISE_VARARGS(1)
 57   if not majority(db, leader["term"], leader["leader"]):
      132 LOAD_GLOBAL(majority + NULL)  142 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, leader)
      144 LOAD_CONST('term')  146 BINARY_OP([])  158 LOAD_FAST_BORROW(leader)  160 LOAD_CONST('leader')
      162 BINARY_OP([])  174 CALL(3)  182 TO_BOOL  190 POP_JUMP_IF_TRUE(to 218)  194 NOT_TAKEN
 58   raise ValueError("outdated controller term")
      196 LOAD_GLOBAL(ValueError + NULL)  206 LOAD_CONST('outdated controller term')
      208 CALL(1)  216 RAISE_VARARGS(1)
 59   if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
      218 LOAD_GLOBAL(hasattr + NULL)  228 LOAD_GLOBAL(os)  238 LOAD_CONST('pidfd_open')
      240 CALL(2)  248 TO_BOOL  256 POP_JUMP_IF_FALSE(to 306)  260 NOT_TAKEN  262 LOAD_GLOBAL(hasattr + NULL)
      272 LOAD_GLOBAL(signal)  282 LOAD_CONST('pidfd_send_signal')  284 CALL(2)  292 TO_BOOL
      300 POP_JUMP_IF_TRUE(to 328)  304 NOT_TAKEN
 60   raise ValueError("leader injection requires Linux PID descriptors")
      306 LOAD_GLOBAL(ValueError + NULL)  316 LOAD_CONST('leader injection requires Linux PID descriptors')
      318 CALL(1)  326 RAISE_VARARGS(1)
 61   stamp = db.execute("SELECT updated FROM decision WHERE id=1").fetchone()[0]
      328 LOAD_FAST_BORROW(db)  330 LOAD_ATTR(execute + NULL|self)  350 LOAD_CONST('SELECT updated FROM decision WHERE id=1')
      352 CALL(1)  360 LOAD_ATTR(fetchone + NULL|self)  380 CALL(0)  388 LOAD_SMALL_INT(0)
      390 BINARY_OP([])  402 STORE_FAST(stamp)
 62   if not 0 <= time.monotonic() - stamp < 1:
      404 LOAD_SMALL_INT(0)  406 LOAD_GLOBAL(time)  416 LOAD_ATTR(monotonic)  436 PUSH_NULL
      438 CALL(0)  446 LOAD_FAST_BORROW(stamp)  448 BINARY_OP(-)  460 SWAP(2)  462 COPY(2)
      464 COMPARE_OP(bool(<=))  468 POP_JUMP_IF_FALSE(to 488)  472 NOT_TAKEN  474 LOAD_SMALL_INT(1)
      476 COMPARE_OP(bool(<))  480 POP_JUMP_IF_TRUE(to 512)  484 NOT_TAKEN  486 JUMP_FORWARD(to 490)
 62   if not 0 <= time.monotonic() - stamp < 1:
      488 POP_TOP
 63   raise ValueError("stale controller decision")
      490 LOAD_GLOBAL(ValueError + NULL)  500 LOAD_CONST('stale controller decision')
      502 CALL(1)  510 RAISE_VARARGS(1)
 64   pid = leader["pid"]
      512 LOAD_FAST_BORROW(leader)  514 LOAD_CONST('pid')  516 BINARY_OP([])  528 STORE_FAST(pid)
 65   handle = os.pidfd_open(pid)
      530 LOAD_GLOBAL(os)  540 LOAD_ATTR(pidfd_open)  560 PUSH_NULL  562 LOAD_FAST_BORROW(pid)
      564 CALL(1)  572 STORE_FAST(handle)
 66   try:
      574 NOP
 67   proc = Path("/proc") / str(pid)
      576 LOAD_GLOBAL(Path + NULL)  586 LOAD_CONST('/proc')  588 CALL(1)  596 LOAD_GLOBAL(str + NULL)
      606 LOAD_FAST_BORROW(pid)  608 CALL(1)  616 BINARY_OP(/)  628 STORE_FAST(proc)
 68   argv = (proc / "cmdline").read_bytes().split(b"\0")
      630 LOAD_FAST_BORROW(proc)  632 LOAD_CONST('cmdline')  634 BINARY_OP(/)  646 LOAD_ATTR(read_bytes + NULL|self)
      666 CALL(0)  674 LOAD_ATTR(split + NULL|self)  694 LOAD_CONST(b'\x00')  696 CALL(1)
      704 STORE_FAST(argv)
 69   if (len(argv) < 8 or argv[1:3] != [b"-m", b"minikube_py.controlplane.controller"]
      706 LOAD_GLOBAL(len + NULL)  716 LOAD_FAST_BORROW(argv)  718 CALL(1)  726 LOAD_SMALL_INT(8)
      728 COMPARE_OP(bool(<))  732 POP_JUMP_IF_TRUE(to 986)  736 NOT_TAKEN  738 LOAD_FAST_BORROW(argv)
      740 LOAD_CONST(slice(1, 3, None))  742 BINARY_OP([])  754 LOAD_CONST(b'-m')
      756 LOAD_CONST(b'minikube_py.controlplane.controller')  758 BUILD_LIST(2)
      760 COMPARE_OP(bool(!=))  764 POP_JUMP_IF_TRUE(to 986)  768 NOT_TAKEN
 70   or argv[4] != str(leader["leader"]).encode()
      770 LOAD_FAST_BORROW(argv)  772 LOAD_SMALL_INT(4)  774 BINARY_OP([])  786 LOAD_GLOBAL(str + NULL)
      796 LOAD_FAST_BORROW(leader)  798 LOAD_CONST('leader')  800 BINARY_OP([])  812 CALL(1)
      820 LOAD_ATTR(encode + NULL|self)  840 CALL(0)  848 COMPARE_OP(bool(!=))  852 POP_JUMP_IF_TRUE(to 986)
      856 NOT_TAKEN
 71   or not (proc / "cwd" / os.fsdecode(argv[3])).samefile(path)):
      858 LOAD_FAST_BORROW(proc)  860 LOAD_CONST('cwd')  862 BINARY_OP(/)  874 LOAD_GLOBAL(os)
      884 LOAD_ATTR(fsdecode)  904 PUSH_NULL  906 LOAD_FAST_BORROW(argv)  908 LOAD_SMALL_INT(3)
      910 BINARY_OP([])  922 CALL(1)  930 BINARY_OP(/)  942 LOAD_ATTR(samefile + NULL|self)
      962 LOAD_FAST_BORROW(path)  964 CALL(1)  972 TO_BOOL  980 POP_JUMP_IF_TRUE(to 1008)
      984 NOT_TAKEN
 72   raise ValueError("controller identity mismatch")
      986 LOAD_GLOBAL(ValueError + NULL)  996 LOAD_CONST('controller identity mismatch')
      998 CALL(1)  1006 RAISE_VARARGS(1)
 73   signal.pidfd_send_signal(handle, signal.SIGKILL)
      1008 LOAD_GLOBAL(signal)  1018 LOAD_ATTR(pidfd_send_signal)  1038 PUSH_NULL
      1040 LOAD_FAST_BORROW(handle)  1042 LOAD_GLOBAL(signal)  1052 LOAD_ATTR(SIGKILL)
      1072 CALL(2)  1080 POP_TOP
 75   os.close(handle)
      1082 LOAD_GLOBAL(os)  1092 LOAD_ATTR(close)  1112 PUSH_NULL  1114 LOAD_FAST_BORROW(handle)
      1116 CALL(1)  1124 POP_TOP  1126 NOP
 52   with db:
      1128 LOAD_CONST(None)  1130 LOAD_CONST(None)  1132 LOAD_CONST(None)  1134 CALL(3)
      1142 POP_TOP  1144 LOAD_CONST(None)  1146 RETURN_VALUE
  -   (compiler-generated)
      1148 PUSH_EXC_INFO
 75   os.close(handle)
      1150 LOAD_GLOBAL(os)  1160 LOAD_ATTR(close)  1180 PUSH_NULL  1182 LOAD_FAST(handle)
      1184 CALL(1)  1192 POP_TOP  1194 RERAISE(0)
  -   (compiler-generated)
      1196 COPY(3)  1198 POP_EXCEPT  1200 RERAISE(1)
 52   with db:
      1202 PUSH_EXC_INFO  1204 WITH_EXCEPT_START  1206 TO_BOOL  1214 POP_JUMP_IF_TRUE(to 1222)
      1218 NOT_TAKEN  1220 RERAISE(2)
 52   with db:
      1222 POP_TOP  1224 POP_EXCEPT  1226 POP_TOP  1228 POP_TOP  1230 POP_TOP  1232 LOAD_CONST(None)
      1234 RETURN_VALUE
  -   (compiler-generated)
      1236 COPY(3)  1238 POP_EXCEPT  1240 RERAISE(1)
```

#### `main`

```text
 78   def main():
      0 RESUME(0)
 79   parser = argparse.ArgumentParser()
      2 LOAD_GLOBAL(argparse)  12 LOAD_ATTR(ArgumentParser)  32 PUSH_NULL  34 CALL(0)
      42 STORE_FAST(parser)
 80   parser.add_argument("--db", default="cluster.db")
      44 LOAD_FAST_BORROW(parser)  46 LOAD_ATTR(add_argument + NULL|self)  66 LOAD_CONST('--db')
      68 LOAD_CONST('cluster.db')  70 LOAD_CONST(('default',))  72 CALL_KW(2)  80 POP_TOP
 81   actions = parser.add_subparsers(dest="action", required=True)
      82 LOAD_FAST_BORROW(parser)  84 LOAD_ATTR(add_subparsers + NULL|self)  104 LOAD_CONST('action')
      106 LOAD_CONST(True)  108 LOAD_CONST(('dest', 'required'))  110 CALL_KW(2)  118 STORE_FAST(actions)
 82   actions.add_parser("apply").add_argument("file", type=Path)
      120 LOAD_FAST_BORROW(actions)  122 LOAD_ATTR(add_parser + NULL|self)  142 LOAD_CONST('apply')
      144 CALL(1)  152 LOAD_ATTR(add_argument + NULL|self)  172 LOAD_CONST('file')
      174 LOAD_GLOBAL(Path)  184 LOAD_CONST(('type',))  186 CALL_KW(2)  194 POP_TOP
 83   scale = actions.add_parser("scale")
      196 LOAD_FAST_BORROW(actions)  198 LOAD_ATTR(add_parser + NULL|self)  218 LOAD_CONST('scale')
      220 CALL(1)  228 STORE_FAST(scale)
 84   scale.add_argument("name")
      230 LOAD_FAST_BORROW(scale)  232 LOAD_ATTR(add_argument + NULL|self)  252 LOAD_CONST('name')
      254 CALL(1)  262 POP_TOP
 85   scale.add_argument("count", type=int)
      264 LOAD_FAST_BORROW(scale)  266 LOAD_ATTR(add_argument + NULL|self)  286 LOAD_CONST('count')
      288 LOAD_GLOBAL(int)  298 LOAD_CONST(('type',))  300 CALL_KW(2)  308 POP_TOP
 86   rollout = actions.add_parser("rollout")
      310 LOAD_FAST_BORROW(actions)  312 LOAD_ATTR(add_parser + NULL|self)  332 LOAD_CONST('rollout')
      334 CALL(1)  342 STORE_FAST(rollout)
 87   rollout.add_argument("name")
      344 LOAD_FAST_BORROW(rollout)  346 LOAD_ATTR(add_argument + NULL|self)  366 LOAD_CONST('name')
      368 CALL(1)  376 POP_TOP
 88   rollout.add_argument("version")
      378 LOAD_FAST_BORROW(rollout)  380 LOAD_ATTR(add_argument + NULL|self)  400 LOAD_CONST('version')
      402 CALL(1)  410 POP_TOP
 89   actions.add_parser("kill-leader")
      412 LOAD_FAST_BORROW(actions)  414 LOAD_ATTR(add_parser + NULL|self)  434 LOAD_CONST('kill-leader')
      436 CALL(1)  444 POP_TOP
 90   actions.add_parser("status")
      446 LOAD_FAST_BORROW(actions)  448 LOAD_ATTR(add_parser + NULL|self)  468 LOAD_CONST('status')
      470 CALL(1)  478 POP_TOP
 91   args = parser.parse_args()
      480 LOAD_FAST_BORROW(parser)  482 LOAD_ATTR(parse_args + NULL|self)  502 CALL(0)
      510 STORE_FAST(args)
 92   with closing(connect(args.db)) as db:
      512 LOAD_GLOBAL(closing + NULL)  522 LOAD_GLOBAL(connect + NULL)  532 LOAD_FAST_BORROW(args)
      534 LOAD_ATTR(db)  554 CALL(1)  562 CALL(1)  570 COPY(1)  572 LOAD_SPECIAL(__exit__)
      574 SWAP(2)  576 SWAP(3)  578 LOAD_SPECIAL(__enter__)  580 CALL(0)  588 STORE_FAST(db)
 93   try:
      590 NOP
 94   if args.action == "kill-leader":
      592 LOAD_FAST_BORROW(args)  594 LOAD_ATTR(action)  614 LOAD_CONST('kill-leader')
      616 COMPARE_OP(bool(==))  620 POP_JUMP_IF_FALSE(to 670)  624 NOT_TAKEN
 95   kill_leader(db, args.db)
      626 LOAD_GLOBAL(kill_leader + NULL)  636 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, args)
      638 LOAD_ATTR(db)  658 CALL(2)  666 POP_TOP  668 JUMP_FORWARD(to 726)
 96   elif args.action != "status":
      670 LOAD_FAST_BORROW(args)  672 LOAD_ATTR(action)  692 LOAD_CONST('status')
      694 COMPARE_OP(bool(!=))  698 POP_JUMP_IF_FALSE(to 726)  702 NOT_TAKEN
 97   update(db, args)
      704 LOAD_GLOBAL(update + NULL)  714 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, args)
      716 CALL(2)  724 POP_TOP
 98   print(json.dumps(status(db), indent=2, sort_keys=True))
      726 LOAD_GLOBAL(print + NULL)  736 LOAD_GLOBAL(json)  746 LOAD_ATTR(dumps)  766 PUSH_NULL
      768 LOAD_GLOBAL(status + NULL)  778 LOAD_FAST_BORROW(db)  780 CALL(1)  788 LOAD_SMALL_INT(2)
      790 LOAD_CONST(True)  792 LOAD_CONST(('indent', 'sort_keys'))  794 CALL_KW(3)
      802 CALL(1)  810 POP_TOP
 92   with closing(connect(args.db)) as db:
      812 LOAD_CONST(None)  814 LOAD_CONST(None)  816 LOAD_CONST(None)  818 CALL(3)
      826 POP_TOP  828 LOAD_CONST(None)  830 RETURN_VALUE
  -   (compiler-generated)
      832 PUSH_EXC_INFO
 99   except (ValueError, KeyError, OSError) as error:
      834 LOAD_GLOBAL(ValueError)  844 LOAD_GLOBAL(KeyError)  854 LOAD_GLOBAL(OSError)
      864 BUILD_TUPLE(3)  866 CHECK_EXC_MATCH  868 POP_JUMP_IF_FALSE(to 946)  872 NOT_TAKEN
      874 STORE_FAST(error)
100   parser.error(str(error))
      876 LOAD_FAST(parser)  878 LOAD_ATTR(error + NULL|self)  898 LOAD_GLOBAL(str + NULL)
      908 LOAD_FAST(error)  910 CALL(1)  918 CALL(1)  926 POP_TOP  928 POP_EXCEPT  930 LOAD_CONST(None)
      932 STORE_FAST(error)  934 DELETE_FAST(error)  936 JUMP_BACKWARD_NO_INTERRUPT(to 812)
  -   (compiler-generated)
      938 LOAD_CONST(None)  940 STORE_FAST(error)  942 DELETE_FAST(error)  944 RERAISE(1)
 99   except (ValueError, KeyError, OSError) as error:
      946 RERAISE(0)
  -   (compiler-generated)
      948 COPY(3)  950 POP_EXCEPT  952 RERAISE(1)
 92   with closing(connect(args.db)) as db:
      954 PUSH_EXC_INFO  956 WITH_EXCEPT_START  958 TO_BOOL  966 POP_JUMP_IF_TRUE(to 974)
      970 NOT_TAKEN  972 RERAISE(2)
 92   with closing(connect(args.db)) as db:
      974 POP_TOP  976 POP_EXCEPT  978 POP_TOP  980 POP_TOP  982 POP_TOP  984 LOAD_CONST(None)
      986 RETURN_VALUE
  -   (compiler-generated)
      988 COPY(3)  990 POP_EXCEPT  992 RERAISE(1)
```

### `test_cluster.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import socket
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(socket)  8 STORE_NAME(socket)
  2   import json
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(json)  16 STORE_NAME(json)
  3   import threading
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(threading)  24 STORE_NAME(threading)
  4   from minikube_py.cli import connect, status, update
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('connect', 'status', 'update'))  30 IMPORT_NAME(minikube_py.cli)
      32 IMPORT_FROM(connect)  34 STORE_NAME(connect)  36 IMPORT_FROM(status)  38 STORE_NAME(status)
      40 IMPORT_FROM(update)  42 STORE_NAME(update)  44 POP_TOP
  5   from contextlib import contextmanager, closing
      46 LOAD_SMALL_INT(0)  48 LOAD_CONST(('contextmanager', 'closing'))  50 IMPORT_NAME(contextlib)
      52 IMPORT_FROM(contextmanager)  54 STORE_NAME(contextmanager)  56 IMPORT_FROM(closing)
      58 STORE_NAME(closing)  60 POP_TOP
  6   from argparse import Namespace
      62 LOAD_SMALL_INT(0)  64 LOAD_CONST(('Namespace',))  66 IMPORT_NAME(argparse)
      68 IMPORT_FROM(Namespace)  70 STORE_NAME(Namespace)  72 POP_TOP
  7   from pathlib import Path
      74 LOAD_SMALL_INT(0)  76 LOAD_CONST(('Path',))  78 IMPORT_NAME(pathlib)  80 IMPORT_FROM(Path)
      82 STORE_NAME(Path)  84 POP_TOP
  8   import subprocess
      86 LOAD_SMALL_INT(0)  88 LOAD_CONST(None)  90 IMPORT_NAME(subprocess)  92 STORE_NAME(subprocess)
  9   import sys
      94 LOAD_SMALL_INT(0)  96 LOAD_CONST(None)  98 IMPORT_NAME(sys)  100 STORE_NAME(sys)
 10   import tempfile
      102 LOAD_SMALL_INT(0)  104 LOAD_CONST(None)  106 IMPORT_NAME(tempfile)  108 STORE_NAME(tempfile)
 11   import time
      110 LOAD_SMALL_INT(0)  112 LOAD_CONST(None)  114 IMPORT_NAME(time)  116 STORE_NAME(time)
 12   import unittest
      118 LOAD_SMALL_INT(0)  120 LOAD_CONST(None)  122 IMPORT_NAME(unittest)  124 STORE_NAME(unittest)
 13   from contextlib import ExitStack
      126 LOAD_SMALL_INT(0)  128 LOAD_CONST(('ExitStack',))  130 IMPORT_NAME(contextlib)
      132 IMPORT_FROM(ExitStack)  134 STORE_NAME(ExitStack)  136 POP_TOP
 14   from http.client import HTTPConnection
      138 LOAD_SMALL_INT(0)  140 LOAD_CONST(('HTTPConnection',))  142 IMPORT_NAME(http.client)
      144 IMPORT_FROM(HTTPConnection)  146 STORE_NAME(HTTPConnection)  148 POP_TOP
 16   class ClusterTest(unittest.TestCase):
      150 LOAD_BUILD_CLASS  152 PUSH_NULL  154 LOAD_CONST(ClusterTest)  156 MAKE_FUNCTION
      158 LOAD_CONST('ClusterTest')  160 LOAD_NAME(unittest)  162 LOAD_ATTR(TestCase)
      182 CALL(3)  190 STORE_NAME(ClusterTest)  192 LOAD_CONST(None)  194 RETURN_VALUE
```

#### `ClusterTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 16   class ClusterTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('ClusterTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(16)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 17   @contextmanager
      20 LOAD_NAME(contextmanager)
 18   def cluster(self, controlled=False):
      22 LOAD_CONST((False,))  24 LOAD_CONST(cluster)  26 MAKE_FUNCTION  28 SET_FUNCTION_ATTRIBUTE(defaults)
 17   @contextmanager
      30 CALL(0)
 18   def cluster(self, controlled=False):
      38 STORE_NAME(cluster)
 33   def test_scale(self):
      40 LOAD_CONST(test_scale)  42 MAKE_FUNCTION  44 STORE_NAME(test_scale)
 56   def test_rollout(self):
      46 LOAD_CONST(test_rollout)  48 MAKE_FUNCTION  50 STORE_NAME(test_rollout)
 93   def test_failover(self):
      52 LOAD_CONST(test_failover)  54 MAKE_FUNCTION  56 STORE_NAME(test_failover)
138   def test_worker_loss(self):
      58 LOAD_CONST(test_worker_loss)  60 MAKE_FUNCTION  62 STORE_NAME(test_worker_loss)
175   def test_pending(self):
      64 LOAD_CONST(test_pending)  66 MAKE_FUNCTION  68 STORE_NAME(test_pending)  70 LOAD_CONST(())
      72 STORE_NAME(__static_attributes__)  74 LOAD_FAST_BORROW(__classdict__)  76 STORE_NAME(__classdictcell__)
      78 LOAD_CONST(None)  80 RETURN_VALUE
```

#### `ClusterTest.cluster`

```text
 17   @contextmanager
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 19   with ExitStack() as stack:
      6 LOAD_GLOBAL(ExitStack + NULL)  16 CALL(0)  24 COPY(1)  26 LOAD_SPECIAL(__exit__)
      28 SWAP(2)  30 SWAP(3)  32 LOAD_SPECIAL(__enter__)  34 CALL(0)  42 STORE_FAST(stack)
 20   py = [sys.executable, "-m"]
      44 LOAD_GLOBAL(sys)  54 LOAD_ATTR(executable)  74 LOAD_CONST('-m')  76 BUILD_LIST(2)
      78 STORE_FAST(py)
 21   db = ["--db", stack.enter_context(tempfile.TemporaryDirectory()) + "/state.db"]
      80 LOAD_CONST('--db')  82 LOAD_FAST_BORROW(stack)  84 LOAD_ATTR(enter_context + NULL|self)
      104 LOAD_GLOBAL(tempfile)  114 LOAD_ATTR(TemporaryDirectory)  134 PUSH_NULL
      136 CALL(0)  144 CALL(1)  152 LOAD_CONST('/state.db')  154 BINARY_OP(+)  166 BUILD_LIST(2)
      168 STORE_FAST(db)
 22   cli = py + ["minikube_py.cli"] + db
      170 LOAD_FAST_BORROW(py)  172 LOAD_CONST('minikube_py.cli')  174 BUILD_LIST(1)
      176 BINARY_OP(+)  188 LOAD_FAST_BORROW(db)  190 BINARY_OP(+)  202 STORE_FAST(cli)
 23   subprocess.check_output(cli + ["apply", "demo.json"])
      204 LOAD_GLOBAL(subprocess)  214 LOAD_ATTR(check_output)  234 PUSH_NULL  236 LOAD_FAST_BORROW(cli)
      238 LOAD_CONST('apply')  240 LOAD_CONST('demo.json')  242 BUILD_LIST(2)  244 BINARY_OP(+)
      256 CALL(1)  264 POP_TOP
 24   flags = ["--controlled"] if controlled else []
      266 LOAD_FAST_BORROW(controlled)  268 TO_BOOL  276 POP_JUMP_IF_FALSE(to 288)
      280 NOT_TAKEN  282 LOAD_CONST('--controlled')  284 BUILD_LIST(1)  286 JUMP_FORWARD(to 290)
 24   flags = ["--controlled"] if controlled else []
      288 BUILD_LIST(0)
 24   flags = ["--controlled"] if controlled else []
      290 STORE_FAST(flags)
 25   agent = stack.enter_context(subprocess.Popen(py + ["minikube_py.agent.run"] + db + flags))
      292 LOAD_FAST_BORROW(stack)  294 LOAD_ATTR(enter_context + NULL|self)  314 LOAD_GLOBAL(subprocess)
      324 LOAD_ATTR(Popen)  344 PUSH_NULL  346 LOAD_FAST_BORROW(py)  348 LOAD_CONST('minikube_py.agent.run')
      350 BUILD_LIST(1)  352 BINARY_OP(+)  364 LOAD_FAST_BORROW(db)  366 BINARY_OP(+)
      378 LOAD_FAST_BORROW(flags)  380 BINARY_OP(+)  392 CALL(1)  400 CALL(1)  408 STORE_FAST(agent)
 26   stack.callback(agent.terminate)
      410 LOAD_FAST_BORROW(stack)  412 LOAD_ATTR(callback + NULL|self)  432 LOAD_FAST_BORROW(agent)
      434 LOAD_ATTR(terminate)  454 CALL(1)  462 POP_TOP
 27   args = py + ["minikube_py.proxy.run", "demo", "--port", "0"] + db
      464 LOAD_FAST_BORROW(py)  466 BUILD_LIST(0)  468 LOAD_CONST(('minikube_py.proxy.run', 'demo', '--port', '0'))
      470 LIST_EXTEND(1)  472 BINARY_OP(+)  484 LOAD_FAST_BORROW(db)  486 BINARY_OP(+)
      498 STORE_FAST(args)
 28   proxy = stack.enter_context(subprocess.Popen(args, stdout=subprocess.PIPE))
      500 LOAD_FAST_BORROW(stack)  502 LOAD_ATTR(enter_context + NULL|self)  522 LOAD_GLOBAL(subprocess)
      532 LOAD_ATTR(Popen)  552 PUSH_NULL  554 LOAD_FAST_BORROW(args)  556 LOAD_GLOBAL(subprocess)
      566 LOAD_ATTR(PIPE)  586 LOAD_CONST(('stdout',))  588 CALL_KW(2)  596 CALL(1)
      604 STORE_FAST(proxy)
 29   stack.callback(proxy.terminate)
      606 LOAD_FAST_BORROW(stack)  608 LOAD_ATTR(callback + NULL|self)  628 LOAD_FAST_BORROW(proxy)
      630 LOAD_ATTR(terminate)  650 CALL(1)  658 POP_TOP
 30   port = int(proxy.stdout.readline())
      660 LOAD_GLOBAL(int + NULL)  670 LOAD_FAST_BORROW(proxy)  672 LOAD_ATTR(stdout)
      692 LOAD_ATTR(readline + NULL|self)  712 CALL(0)  720 CALL(1)  728 STORE_FAST(port)
 31   yield cli, port
      730 LOAD_FAST_BORROW_LOAD_FAST_BORROW(cli, port)  732 BUILD_TUPLE(2)  734 YIELD_VALUE(0)
      736 RESUME(1)  738 POP_TOP
 19   with ExitStack() as stack:
      740 LOAD_CONST(None)  742 LOAD_CONST(None)  744 LOAD_CONST(None)  746 CALL(3)
      754 POP_TOP  756 LOAD_CONST(None)  758 RETURN_VALUE  760 PUSH_EXC_INFO  762 WITH_EXCEPT_START
      764 TO_BOOL  772 POP_JUMP_IF_TRUE(to 780)  776 NOT_TAKEN  778 RERAISE(2)
 19   with ExitStack() as stack:
      780 POP_TOP  782 POP_EXCEPT  784 POP_TOP  786 POP_TOP  788 POP_TOP  790 LOAD_CONST(None)
      792 RETURN_VALUE
  -   (compiler-generated)
      794 COPY(3)  796 POP_EXCEPT  798 RERAISE(1)  800 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      802 RERAISE(1)
```

#### `ClusterTest.test_scale`

```text
 33   def test_scale(self):
      0 RESUME(0)
 34   with self.cluster() as (cli, port):
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(cluster + NULL|self)  24 CALL(0)  32 COPY(1)
      34 LOAD_SPECIAL(__exit__)  36 SWAP(2)  38 SWAP(3)  40 LOAD_SPECIAL(__enter__)
      42 CALL(0)  50 UNPACK_SEQUENCE(2)  54 STORE_FAST_STORE_FAST(cli, port)
 35   for count in (3, 1, 0):
      56 LOAD_CONST((3, 1, 0))  58 GET_ITER
 35   for count in (3, 1, 0):
      60 EXTENDED_ARG(1)  62 FOR_ITER(to 1066)  66 STORE_FAST(count)
 36   subprocess.check_output(cli + ["scale", "demo", str(count)])
      68 LOAD_GLOBAL(subprocess)  78 LOAD_ATTR(check_output)  98 PUSH_NULL  100 LOAD_FAST_BORROW(cli)
      102 LOAD_CONST('scale')  104 LOAD_CONST('demo')  106 LOAD_GLOBAL(str + NULL)
      116 LOAD_FAST_BORROW(count)  118 CALL(1)  126 BUILD_LIST(3)  128 BINARY_OP(+)
      140 CALL(1)  148 POP_TOP
 37   for _ in range(30):
      150 LOAD_GLOBAL(range + NULL)  160 LOAD_SMALL_INT(30)  162 CALL(1)  170 GET_ITER
 37   for _ in range(30):
      172 FOR_ITER(to 508)  176 STORE_FAST(_)
 38   time.sleep(0.1)
      178 LOAD_GLOBAL(time)  188 LOAD_ATTR(sleep)  208 PUSH_NULL  210 LOAD_CONST(0.1)
      212 CALL(1)  220 POP_TOP
 39   rows = json.loads(subprocess.check_output(cli + ["status"]))["inventory"]
      222 LOAD_GLOBAL(json)  232 LOAD_ATTR(loads)  252 PUSH_NULL  254 LOAD_GLOBAL(subprocess)
      264 LOAD_ATTR(check_output)  284 PUSH_NULL  286 LOAD_FAST_BORROW(cli)  288 LOAD_CONST('status')
      290 BUILD_LIST(1)  292 BINARY_OP(+)  304 CALL(1)  312 CALL(1)  320 LOAD_CONST('inventory')
      322 BINARY_OP([])  334 STORE_FAST(rows)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      336 LOAD_FAST_BORROW(rows)  338 POP_JUMP_IF_NOT_NONE(to 348)  342 NOT_TAKEN
      344 JUMP_BACKWARD(to 172)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      348 LOAD_GLOBAL(len + NULL)  358 LOAD_FAST_BORROW(rows)  360 CALL(1)  368 LOAD_FAST_BORROW(count)
      370 COMPARE_OP(bool(==))  374 POP_JUMP_IF_TRUE(to 384)  378 NOT_TAKEN  380 JUMP_BACKWARD(to 172)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      384 LOAD_GLOBAL(all)  394 COPY(1)  396 LOAD_COMMON_CONSTANT(<built-in function all>)
      398 IS_OP(is)  400 POP_JUMP_IF_FALSE(to 460)  404 NOT_TAKEN  406 POP_TOP  408 LOAD_CONST(<genexpr>)
      410 MAKE_FUNCTION  412 LOAD_FAST_BORROW(rows)  414 GET_ITER  416 CALL(0)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      424 FOR_ITER(to 452)  428 TO_BOOL  436 POP_JUMP_IF_FALSE(to 446)  440 NOT_TAKEN
      442 JUMP_BACKWARD(to 424)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      446 POP_ITER  448 LOAD_CONST(False)  450 JUMP_FORWARD(to 486)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      452 END_FOR  454 POP_ITER  456 LOAD_CONST(True)  458 JUMP_FORWARD(to 486)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      460 PUSH_NULL  462 LOAD_CONST(<genexpr>)  464 MAKE_FUNCTION  466 LOAD_FAST_BORROW(rows)
      468 GET_ITER  470 CALL(0)  478 CALL(1)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      486 TO_BOOL  494 POP_JUMP_IF_TRUE(to 504)  498 NOT_TAKEN  500 JUMP_BACKWARD(to 172)
 41   break
      504 POP_TOP  506 JUMP_FORWARD(to 546)
 37   for _ in range(30):
      508 END_FOR  510 POP_ITER
 43   self.fail("inventory failed to converge")
      512 LOAD_FAST_BORROW(self)  514 LOAD_ATTR(fail + NULL|self)  534 LOAD_CONST('inventory failed to converge')
      536 CALL(1)  544 POP_TOP
 44   time.sleep(0.25)
      546 LOAD_GLOBAL(time)  556 LOAD_ATTR(sleep)  576 PUSH_NULL  578 LOAD_CONST(0.25)
      580 CALL(1)  588 POP_TOP
 45   seen = set()
      590 LOAD_GLOBAL(set + NULL)  600 CALL(0)  608 STORE_FAST(seen)
 46   for _ in range(6):
      610 LOAD_GLOBAL(range + NULL)  620 LOAD_SMALL_INT(6)  622 CALL(1)  630 GET_ITER
 46   for _ in range(6):
      632 FOR_ITER(to 976)  636 STORE_FAST(_)
 47   client = HTTPConnection("127.0.0.1", port, timeout=2)
      638 LOAD_GLOBAL(HTTPConnection + NULL)  648 LOAD_CONST('127.0.0.1')  650 LOAD_FAST_BORROW(port)
      652 LOAD_SMALL_INT(2)  654 LOAD_CONST(('timeout',))  656 CALL_KW(3)  664 STORE_FAST(client)
 48   client.request("GET", "/")
      666 LOAD_FAST_BORROW(client)  668 LOAD_ATTR(request + NULL|self)  688 LOAD_CONST('GET')
      690 LOAD_CONST('/')  692 CALL(2)  700 POP_TOP
 49   with client.getresponse() as reply:
      702 LOAD_FAST_BORROW(client)  704 LOAD_ATTR(getresponse + NULL|self)  724 CALL(0)
      732 COPY(1)  734 LOAD_SPECIAL(__exit__)  736 SWAP(2)  738 SWAP(3)  740 LOAD_SPECIAL(__enter__)
      742 CALL(0)  750 STORE_FAST(reply)
 50   self.assertEqual(reply.status, 200 if count else 503)
      752 LOAD_FAST(self)  754 LOAD_ATTR(assertEqual + NULL|self)  774 LOAD_FAST_BORROW(reply)
      776 LOAD_ATTR(status)  796 LOAD_FAST_BORROW(count)  798 TO_BOOL  806 POP_JUMP_IF_FALSE(to 816)
      810 NOT_TAKEN  812 LOAD_SMALL_INT(200)  814 JUMP_FORWARD(to 818)
 50   self.assertEqual(reply.status, 200 if count else 503)
      816 LOAD_CONST(503)
 50   self.assertEqual(reply.status, 200 if count else 503)
      818 CALL(2)  826 POP_TOP
 51   if count:
      828 LOAD_FAST_BORROW(count)  830 TO_BOOL  838 POP_JUMP_IF_FALSE(to 924)  842 NOT_TAKEN
 52   seen.add(int(reply.read()))
      844 LOAD_FAST_BORROW(seen)  846 LOAD_ATTR(add + NULL|self)  866 LOAD_GLOBAL(int + NULL)
      876 LOAD_FAST_BORROW(reply)  878 LOAD_ATTR(read + NULL|self)  898 CALL(0)  906 CALL(1)
      914 CALL(1)  922 POP_TOP
 49   with client.getresponse() as reply:
      924 LOAD_CONST(None)  926 LOAD_CONST(None)  928 LOAD_CONST(None)  930 CALL(3)
      938 POP_TOP
 53   client.close()
      940 LOAD_FAST_BORROW(client)  942 LOAD_ATTR(close + NULL|self)  962 CALL(0)
      970 POP_TOP  972 JUMP_BACKWARD(to 632)
 46   for _ in range(6):
      976 END_FOR  978 POP_ITER
 54   self.assertEqual(seen, {row["pid"] for row in rows})
      980 LOAD_FAST(self)  982 LOAD_ATTR(assertEqual + NULL|self)  1002 LOAD_FAST(seen)
      1004 LOAD_FAST_CHECK(rows)  1006 GET_ITER  1008 LOAD_FAST_AND_CLEAR(row)  1010 SWAP(2)
      1012 BUILD_SET(0)  1014 SWAP(2)
 54   self.assertEqual(seen, {row["pid"] for row in rows})
      1016 FOR_ITER(to 1042)  1020 STORE_FAST_LOAD_FAST(row, row)  1022 LOAD_CONST('pid')
      1024 BINARY_OP([])  1036 SET_ADD(2)  1038 JUMP_BACKWARD(to 1016)
 54   self.assertEqual(seen, {row["pid"] for row in rows})
      1042 END_FOR  1044 POP_ITER  1046 SWAP(2)  1048 STORE_FAST(row)  1050 CALL(2)  1058 POP_TOP
      1060 EXTENDED_ARG(1)  1062 JUMP_BACKWARD(to 60)
 35   for count in (3, 1, 0):
      1066 END_FOR  1068 POP_ITER
 34   with self.cluster() as (cli, port):
      1070 LOAD_CONST(None)  1072 LOAD_CONST(None)  1074 LOAD_CONST(None)  1076 CALL(3)
      1084 POP_TOP  1086 LOAD_CONST(None)  1088 RETURN_VALUE
 49   with client.getresponse() as reply:
      1090 PUSH_EXC_INFO  1092 WITH_EXCEPT_START  1094 TO_BOOL  1102 POP_JUMP_IF_TRUE(to 1110)
      1106 NOT_TAKEN  1108 RERAISE(2)
 49   with client.getresponse() as reply:
      1110 POP_TOP  1112 POP_EXCEPT  1114 POP_TOP  1116 POP_TOP  1118 POP_TOP  1120 JUMP_BACKWARD_NO_INTERRUPT(to 940)
  -   (compiler-generated)
      1122 COPY(3)  1124 POP_EXCEPT  1126 RERAISE(1)  1128 SWAP(2)  1130 POP_TOP
 54   self.assertEqual(seen, {row["pid"] for row in rows})
      1132 SWAP(2)  1134 STORE_FAST(row)  1136 RERAISE(0)
 34   with self.cluster() as (cli, port):
      1138 PUSH_EXC_INFO  1140 WITH_EXCEPT_START  1142 TO_BOOL  1150 POP_JUMP_IF_TRUE(to 1158)
      1154 NOT_TAKEN  1156 RERAISE(2)
 34   with self.cluster() as (cli, port):
      1158 POP_TOP  1160 POP_EXCEPT  1162 POP_TOP  1164 POP_TOP  1166 POP_TOP  1168 LOAD_CONST(None)
      1170 RETURN_VALUE
  -   (compiler-generated)
      1172 COPY(3)  1174 POP_EXCEPT  1176 RERAISE(1)
```

#### `ClusterTest.test_scale.<locals>.<genexpr>`

```text
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      8 FOR_ITER(to 38)  12 STORE_FAST_LOAD_FAST(r, r)  14 LOAD_CONST('ready')  16 BINARY_OP([])
      28 YIELD_VALUE(0)  30 RESUME(5)  32 POP_TOP  34 JUMP_BACKWARD(to 8)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      38 END_FOR  40 POP_ITER  42 LOAD_CONST(None)  44 RETURN_VALUE
  -   (compiler-generated)
      46 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  48 RERAISE(1)
```

#### `ClusterTest.test_rollout`

```text
  -   (compiler-generated)
      0 MAKE_CELL(self)  2 MAKE_CELL(done)  4 MAKE_CELL(errors)  6 MAKE_CELL(port)  8 MAKE_CELL(samples)
 56   def test_rollout(self):
      10 RESUME(0)
 57   done = threading.Event()
      12 LOAD_GLOBAL(threading)  22 LOAD_ATTR(Event)  42 PUSH_NULL  44 CALL(0)  52 STORE_DEREF(done)
 58   samples, errors = [], []
      54 BUILD_LIST(0)  56 BUILD_LIST(0)  58 SWAP(2)  60 STORE_DEREF(samples)  62 STORE_DEREF(errors)
 59   def load():
      64 LOAD_FAST_BORROW(done)  66 LOAD_FAST_BORROW(errors)  68 LOAD_FAST_BORROW(port)
      70 LOAD_FAST_BORROW(samples)  72 LOAD_FAST_BORROW(self)  74 BUILD_TUPLE(5)  76 LOAD_CONST(load)
      78 MAKE_FUNCTION  80 SET_FUNCTION_ATTRIBUTE(closure)  82 STORE_FAST(load)
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      84 LOAD_DEREF(self)  86 LOAD_ATTR(cluster + NULL|self)  106 CALL(0)  114 COPY(1)
      116 LOAD_SPECIAL(__exit__)  118 SWAP(2)  120 SWAP(3)  122 LOAD_SPECIAL(__enter__)
      124 CALL(0)  132 UNPACK_SEQUENCE(2)  136 STORE_FAST(cli)  138 STORE_DEREF(port)
      140 LOAD_GLOBAL(closing + NULL)  150 LOAD_GLOBAL(connect + NULL)  160 LOAD_FAST_BORROW(cli)
      162 LOAD_CONST(-1)  164 BINARY_OP([])  176 CALL(1)  184 CALL(1)  192 COPY(1)  194 LOAD_SPECIAL(__exit__)
      196 SWAP(2)  198 SWAP(3)  200 LOAD_SPECIAL(__enter__)  202 CALL(0)  210 STORE_FAST(db)
 71   time.sleep(1)
      212 LOAD_GLOBAL(time)  222 LOAD_ATTR(sleep)  242 PUSH_NULL  244 LOAD_SMALL_INT(1)
      246 CALL(1)  254 POP_TOP
 72   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      256 LOAD_GLOBAL(status + NULL)  266 LOAD_FAST_BORROW(db)  268 CALL(1)  276 LOAD_CONST('inventory')
      278 BINARY_OP([])  290 GET_ITER  292 LOAD_FAST_AND_CLEAR(r)  294 SWAP(2)  296 BUILD_SET(0)
      298 SWAP(2)
 72   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      300 FOR_ITER(to 360)  304 STORE_FAST_LOAD_FAST(r, r)  306 LOAD_CONST('ready')
      308 BINARY_OP([])  320 TO_BOOL  328 POP_JUMP_IF_TRUE(to 338)  332 NOT_TAKEN  334 JUMP_BACKWARD(to 300)
 72   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      338 LOAD_FAST_BORROW(r)  340 LOAD_CONST('pid')  342 BINARY_OP([])  354 SET_ADD(2)
      356 JUMP_BACKWARD(to 300)
 72   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      360 END_FOR  362 POP_ITER  364 STORE_FAST(old)  366 STORE_FAST(r)
 73   self.assertEqual(len(old), 3)
      368 LOAD_DEREF(self)  370 LOAD_ATTR(assertEqual + NULL|self)  390 LOAD_GLOBAL(len + NULL)
      400 LOAD_FAST_BORROW(old)  402 CALL(1)  410 LOAD_SMALL_INT(3)  412 CALL(2)  420 POP_TOP
 74   thread = threading.Thread(target=load)
      422 LOAD_GLOBAL(threading)  432 LOAD_ATTR(Thread)  452 PUSH_NULL  454 LOAD_FAST_BORROW(load)
      456 LOAD_CONST(('target',))  458 CALL_KW(1)  466 STORE_FAST(thread)
 75   thread.start()
      468 LOAD_FAST_BORROW(thread)  470 LOAD_ATTR(start + NULL|self)  490 CALL(0)
      498 POP_TOP
 76   try:
      500 NOP
 77   subprocess.check_output(cli + ["rollout", "demo", "v2"])
      502 LOAD_GLOBAL(subprocess)  512 LOAD_ATTR(check_output)  532 PUSH_NULL  534 LOAD_FAST_BORROW(cli)
      536 BUILD_LIST(0)  538 LOAD_CONST(('rollout', 'demo', 'v2'))  540 LIST_EXTEND(1)
      542 BINARY_OP(+)  554 CALL(1)  562 POP_TOP
 78   for _ in range(100):
      564 LOAD_GLOBAL(range + NULL)  574 LOAD_SMALL_INT(100)  576 CALL(1)  584 GET_ITER
 78   for _ in range(100):
      586 FOR_ITER(to 878)  590 STORE_FAST(_)
 79   time.sleep(0.1)
      592 LOAD_GLOBAL(time)  602 LOAD_ATTR(sleep)  622 PUSH_NULL  624 LOAD_CONST(0.1)
      626 CALL(1)  634 POP_TOP
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      636 LOAD_GLOBAL(status + NULL)  646 LOAD_FAST_BORROW(db)  648 CALL(1)  656 LOAD_CONST('inventory')
      658 BINARY_OP([])  670 GET_ITER  672 LOAD_FAST_AND_CLEAR(r)  674 SWAP(2)  676 BUILD_SET(0)
      678 SWAP(2)
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      680 FOR_ITER(to 772)  684 STORE_FAST_LOAD_FAST(r, r)  686 LOAD_CONST('ready')
      688 BINARY_OP([])  700 TO_BOOL  708 POP_JUMP_IF_TRUE(to 718)  712 NOT_TAKEN  714 JUMP_BACKWARD(to 680)
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      718 LOAD_FAST_BORROW(r)  720 LOAD_CONST('version')  722 BINARY_OP([])  734 LOAD_CONST('v2')
      736 COMPARE_OP(bool(==))  740 POP_JUMP_IF_TRUE(to 750)  744 NOT_TAKEN  746 JUMP_BACKWARD(to 680)
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      750 LOAD_FAST_BORROW(r)  752 LOAD_CONST('pid')  754 BINARY_OP([])  766 SET_ADD(2)
      768 JUMP_BACKWARD(to 680)
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      772 END_FOR  774 POP_ITER  776 STORE_FAST(new)  778 STORE_FAST(r)
 81   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      780 LOAD_GLOBAL(len + NULL)  790 LOAD_FAST_BORROW(new)  792 CALL(1)  800 LOAD_SMALL_INT(3)
      802 COMPARE_OP(bool(==))  806 POP_JUMP_IF_TRUE(to 816)  810 NOT_TAKEN  812 JUMP_BACKWARD(to 586)
 81   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      816 LOAD_FAST(new)  818 LOAD_DEREF(samples)  820 GET_ITER  822 LOAD_FAST_AND_CLEAR(pid)
      824 LOAD_FAST_AND_CLEAR(_)  826 SWAP(3)  828 BUILD_SET(0)  830 SWAP(2)
 81   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      832 FOR_ITER(to 850)  836 UNPACK_SEQUENCE(2)  840 STORE_FAST_STORE_FAST(pid, _)
      842 LOAD_FAST_BORROW(pid)  844 SET_ADD(2)  846 JUMP_BACKWARD(to 832)
 81   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      850 END_FOR  852 POP_ITER  854 SWAP(3)  856 STORE_FAST(_)  858 STORE_FAST(pid)  860 COMPARE_OP(bool(<=))
      864 POP_JUMP_IF_TRUE(to 874)  868 NOT_TAKEN  870 JUMP_BACKWARD(to 586)
 82   break
      874 POP_TOP  876 JUMP_FORWARD(to 916)
 78   for _ in range(100):
      878 END_FOR  880 POP_ITER
 84   self.fail("replacement workers did not all receive traffic")
      882 LOAD_DEREF(self)  884 LOAD_ATTR(fail + NULL|self)  904 LOAD_CONST('replacement workers did not all receive traffic')
      906 CALL(1)  914 POP_TOP
 86   done.set()
      916 LOAD_DEREF(done)  918 LOAD_ATTR(set + NULL|self)  938 CALL(0)  946 POP_TOP
 87   thread.join()
      948 LOAD_FAST_BORROW(thread)  950 LOAD_ATTR(join + NULL|self)  970 CALL(0)  978 POP_TOP
 88   self.assertFalse(old & new)
      980 LOAD_DEREF(self)  982 LOAD_ATTR(assertFalse + NULL|self)  1002 LOAD_FAST_BORROW(old)
      1004 LOAD_FAST_CHECK(new)  1006 BINARY_OP(&)  1018 CALL(1)  1026 POP_TOP
 89   print(len(samples), len(errors), sum(t for _, t in samples))
      1028 LOAD_GLOBAL(print + NULL)  1038 LOAD_GLOBAL(len + NULL)  1048 LOAD_DEREF(samples)
      1050 CALL(1)  1058 LOAD_GLOBAL(len + NULL)  1068 LOAD_DEREF(errors)  1070 CALL(1)
      1078 LOAD_GLOBAL(sum + NULL)  1088 LOAD_CONST(<genexpr>)  1090 MAKE_FUNCTION
      1092 LOAD_DEREF(samples)  1094 GET_ITER  1096 CALL(0)  1104 CALL(1)  1112 CALL(3)
      1120 POP_TOP
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1122 LOAD_GLOBAL(print + NULL)  1132 LOAD_GLOBAL(range + NULL)  1142 LOAD_SMALL_INT(0)
      1144 LOAD_GLOBAL(len + NULL)  1154 LOAD_DEREF(samples)  1156 CALL(1)  1164 LOAD_SMALL_INT(99)
      1166 BINARY_OP(-)  1178 LOAD_SMALL_INT(100)  1180 CALL(3)  1188 GET_ITER  1190 LOAD_FAST_AND_CLEAR(i)
      1192 SWAP(2)  1194 BUILD_LIST(0)  1196 SWAP(2)
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1198 FOR_ITER(to 1262)  1202 STORE_FAST(i)  1204 LOAD_GLOBAL(sum + NULL)  1214 LOAD_CONST(<genexpr>)
      1216 MAKE_FUNCTION  1218 LOAD_DEREF(samples)  1220 LOAD_FAST_BORROW_LOAD_FAST_BORROW(i, i)
      1222 LOAD_SMALL_INT(100)  1224 BINARY_OP(+)  1236 BINARY_SLICE  1238 GET_ITER
      1240 CALL(0)  1248 CALL(1)  1256 LIST_APPEND(2)  1258 JUMP_BACKWARD(to 1198)
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1262 END_FOR  1264 POP_ITER  1266 SWAP(2)  1268 STORE_FAST(i)  1270 CALL(1)  1278 POP_TOP
 91   self.assertFalse(errors, errors[:3])
      1280 LOAD_DEREF(self)  1282 LOAD_ATTR(assertFalse + NULL|self)  1302 LOAD_DEREF(errors)
      1304 LOAD_DEREF(errors)  1306 LOAD_CONST(slice(None, 3, None))  1308 BINARY_OP([])
      1320 CALL(2)  1328 POP_TOP
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1330 LOAD_CONST(None)  1332 LOAD_CONST(None)  1334 LOAD_CONST(None)  1336 CALL(3)
      1344 POP_TOP
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1346 LOAD_CONST(None)  1348 LOAD_CONST(None)  1350 LOAD_CONST(None)  1352 CALL(3)
      1360 POP_TOP  1362 LOAD_CONST(None)  1364 RETURN_VALUE
  -   (compiler-generated)
      1366 SWAP(2)  1368 POP_TOP
 72   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      1370 SWAP(2)  1372 STORE_FAST(r)  1374 RERAISE(0)
  -   (compiler-generated)
      1376 SWAP(2)  1378 POP_TOP
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      1380 SWAP(2)  1382 STORE_FAST(r)  1384 RERAISE(0)
  -   (compiler-generated)
      1386 SWAP(2)  1388 POP_TOP
 81   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      1390 SWAP(3)  1392 STORE_FAST(_)  1394 STORE_FAST(pid)  1396 RERAISE(0)
  -   (compiler-generated)
      1398 PUSH_EXC_INFO
 86   done.set()
      1400 LOAD_DEREF(done)  1402 LOAD_ATTR(set + NULL|self)  1422 CALL(0)  1430 POP_TOP
 87   thread.join()
      1432 LOAD_FAST(thread)  1434 LOAD_ATTR(join + NULL|self)  1454 CALL(0)  1462 POP_TOP
      1464 RERAISE(0)
  -   (compiler-generated)
      1466 COPY(3)  1468 POP_EXCEPT  1470 RERAISE(1)  1472 SWAP(2)  1474 POP_TOP
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1476 SWAP(2)  1478 STORE_FAST(i)  1480 RERAISE(0)
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1482 PUSH_EXC_INFO  1484 WITH_EXCEPT_START  1486 TO_BOOL  1494 POP_JUMP_IF_TRUE(to 1502)
      1498 NOT_TAKEN  1500 RERAISE(2)
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1502 POP_TOP  1504 POP_EXCEPT  1506 POP_TOP  1508 POP_TOP  1510 POP_TOP  1512 JUMP_BACKWARD_NO_INTERRUPT(to 1346)
  -   (compiler-generated)
      1514 COPY(3)  1516 POP_EXCEPT  1518 RERAISE(1)
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1520 PUSH_EXC_INFO  1522 WITH_EXCEPT_START  1524 TO_BOOL  1532 POP_JUMP_IF_TRUE(to 1540)
      1536 NOT_TAKEN  1538 RERAISE(2)
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1540 POP_TOP  1542 POP_EXCEPT  1544 POP_TOP  1546 POP_TOP  1548 POP_TOP  1550 LOAD_CONST(None)
      1552 RETURN_VALUE
  -   (compiler-generated)
      1554 COPY(3)  1556 POP_EXCEPT  1558 RERAISE(1)
```

#### `ClusterTest.test_rollout.<locals>.load`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(5)
 59   def load():
      2 RESUME(0)
 60   while not done.is_set():
      4 LOAD_DEREF(done)  6 LOAD_ATTR(is_set + NULL|self)  26 CALL(0)  34 TO_BOOL  42 POP_JUMP_IF_TRUE(to 470)
      46 NOT_TAKEN
 61   before = time.perf_counter_ns()
      48 LOAD_GLOBAL(time)  58 LOAD_ATTR(perf_counter_ns)  78 PUSH_NULL  80 CALL(0)
      88 STORE_FAST(before)
 62   try:
      90 NOP
 63   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      92 LOAD_GLOBAL(closing + NULL)  102 LOAD_GLOBAL(HTTPConnection + NULL)  112 LOAD_CONST('127.0.0.1')
      114 LOAD_DEREF(port)  116 LOAD_SMALL_INT(2)  118 LOAD_CONST(('timeout',))  120 CALL_KW(3)
      128 CALL(1)  136 COPY(1)  138 LOAD_SPECIAL(__exit__)  140 SWAP(2)  142 SWAP(3)  144 LOAD_SPECIAL(__enter__)
      146 CALL(0)  154 STORE_FAST(client)
 64   client.request("GET", "/")
      156 LOAD_FAST_BORROW(client)  158 LOAD_ATTR(request + NULL|self)  178 LOAD_CONST('GET')
      180 LOAD_CONST('/')  182 CALL(2)  190 POP_TOP
 65   with client.getresponse() as reply:
      192 LOAD_FAST_BORROW(client)  194 LOAD_ATTR(getresponse + NULL|self)  214 CALL(0)
      222 COPY(1)  224 LOAD_SPECIAL(__exit__)  226 SWAP(2)  228 SWAP(3)  230 LOAD_SPECIAL(__enter__)
      232 CALL(0)  240 STORE_FAST(reply)
 66   self.assertEqual(reply.status, 200)
      242 LOAD_DEREF(self)  244 LOAD_ATTR(assertEqual + NULL|self)  264 LOAD_FAST_BORROW(reply)
      266 LOAD_ATTR(status)  286 LOAD_SMALL_INT(200)  288 CALL(2)  296 POP_TOP
 67   samples.append((int(reply.read()), time.perf_counter_ns() - before))
      298 LOAD_DEREF(samples)  300 LOAD_ATTR(append + NULL|self)  320 LOAD_GLOBAL(int + NULL)
      330 LOAD_FAST_BORROW(reply)  332 LOAD_ATTR(read + NULL|self)  352 CALL(0)  360 CALL(1)
      368 LOAD_GLOBAL(time)  378 LOAD_ATTR(perf_counter_ns)  398 PUSH_NULL  400 CALL(0)
      408 LOAD_FAST_BORROW(before)  410 BINARY_OP(-)  422 BUILD_TUPLE(2)  424 CALL(1)
      432 POP_TOP
 65   with client.getresponse() as reply:
      434 LOAD_CONST(None)  436 LOAD_CONST(None)  438 LOAD_CONST(None)  440 CALL(3)
      448 POP_TOP
 63   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      450 LOAD_CONST(None)  452 LOAD_CONST(None)  454 LOAD_CONST(None)  456 CALL(3)
      464 POP_TOP  466 JUMP_BACKWARD(to 4)
 60   while not done.is_set():
      470 LOAD_CONST(None)  472 RETURN_VALUE
 65   with client.getresponse() as reply:
      474 PUSH_EXC_INFO  476 WITH_EXCEPT_START  478 TO_BOOL  486 POP_JUMP_IF_TRUE(to 494)
      490 NOT_TAKEN  492 RERAISE(2)
 65   with client.getresponse() as reply:
      494 POP_TOP  496 POP_EXCEPT  498 POP_TOP  500 POP_TOP  502 POP_TOP  504 JUMP_BACKWARD_NO_INTERRUPT(to 450)
  -   (compiler-generated)
      506 COPY(3)  508 POP_EXCEPT  510 RERAISE(1)
 63   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      512 PUSH_EXC_INFO  514 WITH_EXCEPT_START  516 TO_BOOL  524 POP_JUMP_IF_TRUE(to 532)
      528 NOT_TAKEN  530 RERAISE(2)
 63   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      532 POP_TOP  534 POP_EXCEPT  536 POP_TOP  538 POP_TOP  540 POP_TOP  542 EXTENDED_ARG(1)
      544 JUMP_BACKWARD(to 4)
  -   (compiler-generated)
      548 COPY(3)  550 POP_EXCEPT  552 RERAISE(1)  554 PUSH_EXC_INFO
 68   except Exception as error:
      556 LOAD_GLOBAL(Exception)  566 CHECK_EXC_MATCH  568 POP_JUMP_IF_FALSE(to 650)
      572 NOT_TAKEN  574 STORE_FAST(error)
 69   errors.append(str(error))
      576 LOAD_DEREF(errors)  578 LOAD_ATTR(append + NULL|self)  598 LOAD_GLOBAL(str + NULL)
      608 LOAD_FAST(error)  610 CALL(1)  618 CALL(1)  626 POP_TOP  628 POP_EXCEPT  630 LOAD_CONST(None)
      632 STORE_FAST(error)  634 DELETE_FAST(error)  636 EXTENDED_ARG(1)  638 JUMP_BACKWARD(to 4)
  -   (compiler-generated)
      642 LOAD_CONST(None)  644 STORE_FAST(error)  646 DELETE_FAST(error)  648 RERAISE(1)
 68   except Exception as error:
      650 RERAISE(0)
  -   (compiler-generated)
      652 COPY(3)  654 POP_EXCEPT  656 RERAISE(1)
```

#### `ClusterTest.test_rollout.<locals>.<genexpr>`

```text
 89   print(len(samples), len(errors), sum(t for _, t in samples))
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 89   print(len(samples), len(errors), sum(t for _, t in samples))
      8 FOR_ITER(to 30)  12 UNPACK_SEQUENCE(2)  16 STORE_FAST_STORE_FAST(_, t)  18 LOAD_FAST_BORROW(t)
      20 YIELD_VALUE(0)  22 RESUME(5)  24 POP_TOP  26 JUMP_BACKWARD(to 8)
 89   print(len(samples), len(errors), sum(t for _, t in samples))
      30 END_FOR  32 POP_ITER  34 LOAD_CONST(None)  36 RETURN_VALUE
  -   (compiler-generated)
      38 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  40 RERAISE(1)
```

#### `ClusterTest.test_rollout.<locals>.<genexpr>`

```text
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      8 FOR_ITER(to 30)  12 UNPACK_SEQUENCE(2)  16 STORE_FAST_STORE_FAST(_, t)  18 LOAD_FAST_BORROW(t)
      20 YIELD_VALUE(0)  22 RESUME(5)  24 POP_TOP  26 JUMP_BACKWARD(to 8)
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      30 END_FOR  32 POP_ITER  34 LOAD_CONST(None)  36 RETURN_VALUE
  -   (compiler-generated)
      38 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  40 RERAISE(1)
```

#### `ClusterTest.test_failover`

```text
 93   def test_failover(self):
      0 RESUME(0)
 94   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(cluster + NULL|self)  24 LOAD_CONST(True)
      26 CALL(1)  34 COPY(1)  36 LOAD_SPECIAL(__exit__)  38 SWAP(2)  40 SWAP(3)  42 LOAD_SPECIAL(__enter__)
      44 CALL(0)  52 UNPACK_SEQUENCE(2)  56 STORE_FAST_STORE_FAST(cli, port)  58 LOAD_GLOBAL(ExitStack + NULL)
      68 CALL(0)  76 COPY(1)  78 LOAD_SPECIAL(__exit__)  80 SWAP(2)  82 SWAP(3)  84 LOAD_SPECIAL(__enter__)
      86 CALL(0)  94 STORE_FAST(stack)
 95   db = stack.enter_context(closing(connect(cli[-1])))
      96 LOAD_FAST_BORROW(stack)  98 LOAD_ATTR(enter_context + NULL|self)  118 LOAD_GLOBAL(closing + NULL)
      128 LOAD_GLOBAL(connect + NULL)  138 LOAD_FAST_BORROW(cli)  140 LOAD_CONST(-1)
      142 BINARY_OP([])  154 CALL(1)  162 CALL(1)  170 CALL(1)  178 STORE_FAST(db)
 96   with ExitStack() as reserved:
      180 LOAD_GLOBAL(ExitStack + NULL)  190 CALL(0)  198 COPY(1)  200 LOAD_SPECIAL(__exit__)
      202 SWAP(2)  204 SWAP(3)  206 LOAD_SPECIAL(__enter__)  208 CALL(0)  216 STORE_FAST(reserved)
 97   ports = []
      218 BUILD_LIST(0)  220 STORE_FAST(ports)
 98   for _ in range(3):
      222 LOAD_GLOBAL(range + NULL)  232 LOAD_SMALL_INT(3)  234 CALL(1)  242 GET_ITER
 98   for _ in range(3):
      244 FOR_ITER(to 486)  248 STORE_FAST(_)
 99   sock = reserved.enter_context(socket.socket(type=socket.SOCK_DGRAM))
      250 LOAD_FAST_BORROW(reserved)  252 LOAD_ATTR(enter_context + NULL|self)  272 LOAD_GLOBAL(socket)
      282 LOAD_ATTR(socket)  302 PUSH_NULL  304 LOAD_GLOBAL(socket)  314 LOAD_ATTR(SOCK_DGRAM)
      334 LOAD_CONST(('type',))  336 CALL_KW(1)  344 CALL(1)  352 STORE_FAST(sock)
100   sock.bind(("127.0.0.1", 0))
      354 LOAD_FAST_BORROW(sock)  356 LOAD_ATTR(bind + NULL|self)  376 LOAD_CONST(('127.0.0.1', 0))
      378 CALL(1)  386 POP_TOP
101   ports.append(str(sock.getsockname()[1]))
      388 LOAD_FAST_BORROW(ports)  390 LOAD_ATTR(append + NULL|self)  410 LOAD_GLOBAL(str + NULL)
      420 LOAD_FAST_BORROW(sock)  422 LOAD_ATTR(getsockname + NULL|self)  442 CALL(0)
      450 LOAD_SMALL_INT(1)  452 BINARY_OP([])  464 CALL(1)  472 CALL(1)  480 POP_TOP
      482 JUMP_BACKWARD(to 244)
 98   for _ in range(3):
      486 END_FOR  488 POP_ITER
 96   with ExitStack() as reserved:
      490 LOAD_CONST(None)  492 LOAD_CONST(None)  494 LOAD_CONST(None)  496 CALL(3)
      504 POP_TOP
102   peers = {}
      506 BUILD_MAP(0)  508 STORE_FAST(peers)
103   for i in range(3):
      510 LOAD_GLOBAL(range + NULL)  520 LOAD_SMALL_INT(3)  522 CALL(1)  530 GET_ITER
103   for i in range(3):
      532 FOR_ITER(to 788)  536 STORE_FAST(i)
104   command = [sys.executable, "-m", "minikube_py.controlplane.controller"]
      538 LOAD_GLOBAL(sys)  548 LOAD_ATTR(executable)  568 LOAD_CONST('-m')  570 LOAD_CONST('minikube_py.controlplane.controller')
      572 BUILD_LIST(3)  574 STORE_FAST(command)
105   child = stack.enter_context(subprocess.Popen(command + [cli[-1], str(i), *ports]))
      576 LOAD_FAST_BORROW(stack)  578 LOAD_ATTR(enter_context + NULL|self)  598 LOAD_GLOBAL(subprocess)
      608 LOAD_ATTR(Popen)  628 PUSH_NULL  630 LOAD_FAST_BORROW_LOAD_FAST_BORROW(command, cli)
      632 LOAD_CONST(-1)  634 BINARY_OP([])  646 LOAD_GLOBAL(str + NULL)  656 LOAD_FAST_BORROW(i)
      658 CALL(1)  666 BUILD_LIST(2)  668 LOAD_FAST_CHECK(ports)  670 LIST_EXTEND(1)
      672 BINARY_OP(+)  684 CALL(1)  692 CALL(1)  700 STORE_FAST(child)
106   stack.callback(child.terminate)
      702 LOAD_FAST_BORROW(stack)  704 LOAD_ATTR(callback + NULL|self)  724 LOAD_FAST_BORROW(child)
      726 LOAD_ATTR(terminate)  746 CALL(1)  754 POP_TOP
107   peers[child.pid] = child
      756 LOAD_FAST_BORROW_LOAD_FAST_BORROW(child, peers)  758 LOAD_FAST_BORROW(child)
      760 LOAD_ATTR(pid)  780 STORE_SUBSCR  784 JUMP_BACKWARD(to 532)
103   for i in range(3):
      788 END_FOR  790 POP_ITER
108   time.sleep(2)
      792 LOAD_GLOBAL(time)  802 LOAD_ATTR(sleep)  822 PUSH_NULL  824 LOAD_SMALL_INT(2)
      826 CALL(1)  834 POP_TOP
109   state = status(db)
      836 LOAD_GLOBAL(status + NULL)  846 LOAD_FAST_BORROW(db)  848 CALL(1)  856 STORE_FAST(state)
110   leader = state["last_decision"]
      858 LOAD_FAST_BORROW(state)  860 LOAD_CONST('last_decision')  862 BINARY_OP([])
      874 STORE_FAST(leader)
111   original = {r["pid"] for r in state["inventory"] if r["ready"]}
      876 LOAD_FAST_BORROW(state)  878 LOAD_CONST('inventory')  880 BINARY_OP([])
      892 GET_ITER  894 LOAD_FAST_AND_CLEAR(r)  896 SWAP(2)  898 BUILD_SET(0)  900 SWAP(2)
111   original = {r["pid"] for r in state["inventory"] if r["ready"]}
      902 FOR_ITER(to 962)  906 STORE_FAST_LOAD_FAST(r, r)  908 LOAD_CONST('ready')
      910 BINARY_OP([])  922 TO_BOOL  930 POP_JUMP_IF_TRUE(to 940)  934 NOT_TAKEN  936 JUMP_BACKWARD(to 902)
111   original = {r["pid"] for r in state["inventory"] if r["ready"]}
      940 LOAD_FAST_BORROW(r)  942 LOAD_CONST('pid')  944 BINARY_OP([])  956 SET_ADD(2)
      958 JUMP_BACKWARD(to 902)
111   original = {r["pid"] for r in state["inventory"] if r["ready"]}
      962 END_FOR  964 POP_ITER  966 STORE_FAST(original)  968 STORE_FAST(r)
112   self.assertEqual(len(original), 3)
      970 LOAD_FAST_BORROW(self)  972 LOAD_ATTR(assertEqual + NULL|self)  992 LOAD_GLOBAL(len + NULL)
      1002 LOAD_FAST_BORROW(original)  1004 CALL(1)  1012 LOAD_SMALL_INT(3)  1014 CALL(2)
      1022 POP_TOP
113   seen = set()
      1024 LOAD_GLOBAL(set + NULL)  1034 CALL(0)  1042 STORE_FAST(seen)
114   switched = None
      1044 LOAD_CONST(None)  1046 STORE_FAST(switched)
115   for i in range(5000):
      1048 LOAD_GLOBAL(range + NULL)  1058 LOAD_CONST(5000)  1060 CALL(1)  1068 GET_ITER
115   for i in range(5000):
      1070 EXTENDED_ARG(1)  1072 FOR_ITER(to 1956)  1076 STORE_FAST(i)
116   if i == 10:
      1078 LOAD_FAST_BORROW(i)  1080 LOAD_SMALL_INT(10)  1082 COMPARE_OP(bool(==))
      1086 POP_JUMP_IF_FALSE(to 1244)  1090 NOT_TAKEN
117   start = time.monotonic_ns()
      1092 LOAD_GLOBAL(time)  1102 LOAD_ATTR(monotonic_ns)  1122 PUSH_NULL  1124 CALL(0)
      1132 STORE_FAST(start)
118   self.assertIn(leader["pid"], peers)
      1134 LOAD_FAST_BORROW(self)  1136 LOAD_ATTR(assertIn + NULL|self)  1156 LOAD_FAST_BORROW(leader)
      1158 LOAD_CONST('pid')  1160 BINARY_OP([])  1172 LOAD_FAST_BORROW(peers)  1174 CALL(2)
      1182 POP_TOP
119   subprocess.check_output(cli + ["kill-leader"])
      1184 LOAD_GLOBAL(subprocess)  1194 LOAD_ATTR(check_output)  1214 PUSH_NULL  1216 LOAD_FAST_BORROW(cli)
      1218 LOAD_CONST('kill-leader')  1220 BUILD_LIST(1)  1222 BINARY_OP(+)  1234 CALL(1)
      1242 POP_TOP
120   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      1244 LOAD_GLOBAL(closing + NULL)  1254 LOAD_GLOBAL(HTTPConnection + NULL)
      1264 LOAD_CONST('127.0.0.1')  1266 LOAD_FAST_BORROW(port)  1268 LOAD_SMALL_INT(2)
      1270 LOAD_CONST(('timeout',))  1272 CALL_KW(3)  1280 CALL(1)  1288 COPY(1)  1290 LOAD_SPECIAL(__exit__)
      1292 SWAP(2)  1294 SWAP(3)  1296 LOAD_SPECIAL(__enter__)  1298 CALL(0)  1306 STORE_FAST(client)
121   client.request("GET", "/")
      1308 LOAD_FAST_BORROW(client)  1310 LOAD_ATTR(request + NULL|self)  1330 LOAD_CONST('GET')
      1332 LOAD_CONST('/')  1334 CALL(2)  1342 POP_TOP
122   with client.getresponse() as reply:
      1344 LOAD_FAST_BORROW(client)  1346 LOAD_ATTR(getresponse + NULL|self)  1366 CALL(0)
      1374 COPY(1)  1376 LOAD_SPECIAL(__exit__)  1378 SWAP(2)  1380 SWAP(3)  1382 LOAD_SPECIAL(__enter__)
      1384 CALL(0)  1392 STORE_FAST(reply)
123   self.assertEqual(reply.status, 200)
      1394 LOAD_FAST_BORROW(self)  1396 LOAD_ATTR(assertEqual + NULL|self)  1416 LOAD_FAST_BORROW(reply)
      1418 LOAD_ATTR(status)  1438 LOAD_SMALL_INT(200)  1440 CALL(2)  1448 POP_TOP
124   seen.add(int(reply.read()))
      1450 LOAD_FAST_BORROW(seen)  1452 LOAD_ATTR(add + NULL|self)  1472 LOAD_GLOBAL(int + NULL)
      1482 LOAD_FAST_BORROW(reply)  1484 LOAD_ATTR(read + NULL|self)  1504 CALL(0)
      1512 CALL(1)  1520 CALL(1)  1528 POP_TOP
122   with client.getresponse() as reply:
      1530 LOAD_CONST(None)  1532 LOAD_CONST(None)  1534 LOAD_CONST(None)  1536 CALL(3)
      1544 POP_TOP
120   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      1546 LOAD_CONST(None)  1548 LOAD_CONST(None)  1550 LOAD_CONST(None)  1552 CALL(3)
      1560 POP_TOP
125   current = status(db)["last_decision"]
      1562 LOAD_GLOBAL(status + NULL)  1572 LOAD_FAST_BORROW(db)  1574 CALL(1)  1582 LOAD_CONST('last_decision')
      1584 BINARY_OP([])  1596 STORE_FAST(current)
126   if i >= 10 and not switched and current["term"] > leader["term"]:
      1598 LOAD_FAST_BORROW(i)  1600 LOAD_SMALL_INT(10)  1602 COMPARE_OP(bool(>=))
      1606 POP_JUMP_IF_FALSE(to 1874)  1610 NOT_TAKEN  1612 LOAD_FAST_BORROW(switched)
      1614 TO_BOOL  1622 POP_JUMP_IF_TRUE(to 1874)  1626 NOT_TAKEN  1628 LOAD_FAST_BORROW(current)
      1630 LOAD_CONST('term')  1632 BINARY_OP([])  1644 LOAD_FAST_BORROW(leader)  1646 LOAD_CONST('term')
      1648 BINARY_OP([])  1660 COMPARE_OP(bool(>))  1664 POP_JUMP_IF_FALSE(to 1874)
      1668 NOT_TAKEN
127   self.assertNotEqual(current["pid"], leader["pid"])
      1670 LOAD_FAST_BORROW(self)  1672 LOAD_ATTR(assertNotEqual + NULL|self)  1692 LOAD_FAST_BORROW(current)
      1694 LOAD_CONST('pid')  1696 BINARY_OP([])  1708 LOAD_FAST_BORROW(leader)  1710 LOAD_CONST('pid')
      1712 BINARY_OP([])  1724 CALL(2)  1732 POP_TOP
128   switched = time.monotonic_ns() - start
      1734 LOAD_GLOBAL(time)  1744 LOAD_ATTR(monotonic_ns)  1764 PUSH_NULL  1766 CALL(0)
      1774 LOAD_FAST_CHECK(start)  1776 BINARY_OP(-)  1788 STORE_FAST(switched)
129   self.assertEqual(seen, original)
      1790 LOAD_FAST_BORROW(self)  1792 LOAD_ATTR(assertEqual + NULL|self)  1812 LOAD_FAST_BORROW(seen)
      1814 LOAD_FAST_BORROW(original)  1816 CALL(2)  1824 POP_TOP
130   update(db, Namespace(action="scale", name="demo", count=4))
      1826 LOAD_GLOBAL(update + NULL)  1836 LOAD_FAST_BORROW(db)  1838 LOAD_GLOBAL(Namespace + NULL)
      1848 LOAD_CONST('scale')  1850 LOAD_CONST('demo')  1852 LOAD_SMALL_INT(4)  1854 LOAD_CONST(('action', 'name', 'count'))
      1856 CALL_KW(3)  1864 CALL(2)  1872 POP_TOP
131   if len(seen) == 4:
      1874 LOAD_GLOBAL(len + NULL)  1884 LOAD_FAST_BORROW(seen)  1886 CALL(1)  1894 LOAD_SMALL_INT(4)
      1896 COMPARE_OP(bool(==))  1900 POP_JUMP_IF_TRUE(to 1912)  1904 NOT_TAKEN  1906 EXTENDED_ARG(1)
      1908 JUMP_BACKWARD(to 1070)
132   print("failover", switched, i + 1)
      1912 LOAD_GLOBAL(print + NULL)  1922 LOAD_CONST('failover')  1924 LOAD_FAST_BORROW(switched)
      1926 LOAD_FAST_BORROW(i)  1928 LOAD_SMALL_INT(1)  1930 BINARY_OP(+)  1942 CALL(3)
      1950 POP_TOP
133   break
      1952 POP_TOP  1954 JUMP_FORWARD(to 1960)
115   for i in range(5000):
      1956 END_FOR  1958 POP_ITER
134   self.assertTrue(switched)
      1960 LOAD_FAST_BORROW(self)  1962 LOAD_ATTR(assertTrue + NULL|self)  1982 LOAD_FAST_BORROW(switched)
      1984 CALL(1)  1992 POP_TOP
135   self.assertEqual(len(seen), 4)
      1994 LOAD_FAST_BORROW(self)  1996 LOAD_ATTR(assertEqual + NULL|self)  2016 LOAD_GLOBAL(len + NULL)
      2026 LOAD_FAST_BORROW(seen)  2028 CALL(1)  2036 LOAD_SMALL_INT(4)  2038 CALL(2)
      2046 POP_TOP
136   self.assertTrue(original <= {r["pid"] for r in status(db)["inventory"]})
      2048 LOAD_FAST(self)  2050 LOAD_ATTR(assertTrue + NULL|self)  2070 LOAD_FAST(original)
      2072 LOAD_GLOBAL(status + NULL)  2082 LOAD_FAST_BORROW(db)  2084 CALL(1)  2092 LOAD_CONST('inventory')
      2094 BINARY_OP([])  2106 GET_ITER  2108 LOAD_FAST_AND_CLEAR(r)  2110 SWAP(2)  2112 BUILD_SET(0)
      2114 SWAP(2)
136   self.assertTrue(original <= {r["pid"] for r in status(db)["inventory"]})
      2116 FOR_ITER(to 2142)  2120 STORE_FAST_LOAD_FAST(r, r)  2122 LOAD_CONST('pid')
      2124 BINARY_OP([])  2136 SET_ADD(2)  2138 JUMP_BACKWARD(to 2116)
136   self.assertTrue(original <= {r["pid"] for r in status(db)["inventory"]})
      2142 END_FOR  2144 POP_ITER  2146 SWAP(2)  2148 STORE_FAST(r)  2150 COMPARE_OP(<=)
      2154 CALL(1)  2162 POP_TOP
 94   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2164 LOAD_CONST(None)  2166 LOAD_CONST(None)  2168 LOAD_CONST(None)  2170 CALL(3)
      2178 POP_TOP
 94   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2180 LOAD_CONST(None)  2182 LOAD_CONST(None)  2184 LOAD_CONST(None)  2186 CALL(3)
      2194 POP_TOP  2196 LOAD_CONST(None)  2198 RETURN_VALUE
 96   with ExitStack() as reserved:
      2200 PUSH_EXC_INFO  2202 WITH_EXCEPT_START  2204 TO_BOOL  2212 POP_JUMP_IF_TRUE(to 2220)
      2216 NOT_TAKEN  2218 RERAISE(2)
 96   with ExitStack() as reserved:
      2220 POP_TOP  2222 POP_EXCEPT  2224 POP_TOP  2226 POP_TOP  2228 POP_TOP  2230 EXTENDED_ARG(3)
      2232 JUMP_BACKWARD_NO_INTERRUPT(to 506)
  -   (compiler-generated)
      2234 COPY(3)  2236 POP_EXCEPT  2238 RERAISE(1)  2240 SWAP(2)  2242 POP_TOP
111   original = {r["pid"] for r in state["inventory"] if r["ready"]}
      2244 SWAP(2)  2246 STORE_FAST(r)  2248 RERAISE(0)
122   with client.getresponse() as reply:
      2250 PUSH_EXC_INFO  2252 WITH_EXCEPT_START  2254 TO_BOOL  2262 POP_JUMP_IF_TRUE(to 2270)
      2266 NOT_TAKEN  2268 RERAISE(2)
122   with client.getresponse() as reply:
      2270 POP_TOP  2272 POP_EXCEPT  2274 POP_TOP  2276 POP_TOP  2278 POP_TOP  2280 EXTENDED_ARG(1)
      2282 JUMP_BACKWARD_NO_INTERRUPT(to 1546)
  -   (compiler-generated)
      2284 COPY(3)  2286 POP_EXCEPT  2288 RERAISE(1)
120   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      2290 PUSH_EXC_INFO  2292 WITH_EXCEPT_START  2294 TO_BOOL  2302 POP_JUMP_IF_TRUE(to 2310)
      2306 NOT_TAKEN  2308 RERAISE(2)
120   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      2310 POP_TOP  2312 POP_EXCEPT  2314 POP_TOP  2316 POP_TOP  2318 POP_TOP  2320 EXTENDED_ARG(1)
      2322 JUMP_BACKWARD_NO_INTERRUPT(to 1562)
  -   (compiler-generated)
      2324 COPY(3)  2326 POP_EXCEPT  2328 RERAISE(1)  2330 SWAP(2)  2332 POP_TOP
136   self.assertTrue(original <= {r["pid"] for r in status(db)["inventory"]})
      2334 SWAP(2)  2336 STORE_FAST(r)  2338 RERAISE(0)
 94   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2340 PUSH_EXC_INFO  2342 WITH_EXCEPT_START  2344 TO_BOOL  2352 POP_JUMP_IF_TRUE(to 2360)
      2356 NOT_TAKEN  2358 RERAISE(2)
 94   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2360 POP_TOP  2362 POP_EXCEPT  2364 POP_TOP  2366 POP_TOP  2368 POP_TOP  2370 JUMP_BACKWARD_NO_INTERRUPT(to 2180)
  -   (compiler-generated)
      2372 COPY(3)  2374 POP_EXCEPT  2376 RERAISE(1)
 94   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2378 PUSH_EXC_INFO  2380 WITH_EXCEPT_START  2382 TO_BOOL  2390 POP_JUMP_IF_TRUE(to 2398)
      2394 NOT_TAKEN  2396 RERAISE(2)
 94   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2398 POP_TOP  2400 POP_EXCEPT  2402 POP_TOP  2404 POP_TOP  2406 POP_TOP  2408 LOAD_CONST(None)
      2410 RETURN_VALUE
  -   (compiler-generated)
      2412 COPY(3)  2414 POP_EXCEPT  2416 RERAISE(1)
```

#### `ClusterTest.test_worker_loss`

```text
138   def test_worker_loss(self):
      0 RESUME(0)
139   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_FAST(os)
140   import signal
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(signal)  16 STORE_FAST(signal)
141   from http.client import HTTPException
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(('HTTPException',))  22 IMPORT_NAME(http.client)
      24 IMPORT_FROM(HTTPException)  26 STORE_FAST(HTTPException)  28 POP_TOP
143   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      30 LOAD_FAST_BORROW(self)  32 LOAD_ATTR(cluster + NULL|self)  52 CALL(0)  60 COPY(1)
      62 LOAD_SPECIAL(__exit__)  64 SWAP(2)  66 SWAP(3)  68 LOAD_SPECIAL(__enter__)
      70 CALL(0)  78 UNPACK_SEQUENCE(2)  82 STORE_FAST_STORE_FAST(cli, port)  84 LOAD_GLOBAL(closing + NULL)
      94 LOAD_GLOBAL(connect + NULL)  104 LOAD_FAST_BORROW(cli)  106 LOAD_CONST(-1)
      108 BINARY_OP([])  120 CALL(1)  128 CALL(1)  136 COPY(1)  138 LOAD_SPECIAL(__exit__)
      140 SWAP(2)  142 SWAP(3)  144 LOAD_SPECIAL(__enter__)  146 CALL(0)  154 STORE_FAST(db)
144   time.sleep(1)
      156 LOAD_GLOBAL(time)  166 LOAD_ATTR(sleep)  186 PUSH_NULL  188 LOAD_SMALL_INT(1)
      190 CALL(1)  198 POP_TOP
145   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      200 LOAD_GLOBAL(status + NULL)  210 LOAD_FAST_BORROW(db)  212 CALL(1)  220 LOAD_CONST('inventory')
      222 BINARY_OP([])  234 GET_ITER  236 LOAD_FAST_AND_CLEAR(r)  238 SWAP(2)  240 BUILD_SET(0)
      242 SWAP(2)
145   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      244 FOR_ITER(to 304)  248 STORE_FAST_LOAD_FAST(r, r)  250 LOAD_CONST('ready')
      252 BINARY_OP([])  264 TO_BOOL  272 POP_JUMP_IF_TRUE(to 282)  276 NOT_TAKEN  278 JUMP_BACKWARD(to 244)
145   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      282 LOAD_FAST_BORROW(r)  284 LOAD_CONST('pid')  286 BINARY_OP([])  298 SET_ADD(2)
      300 JUMP_BACKWARD(to 244)
145   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      304 END_FOR  306 POP_ITER  308 STORE_FAST(old)  310 STORE_FAST(r)
146   self.assertEqual(len(old), 3)
      312 LOAD_FAST_BORROW(self)  314 LOAD_ATTR(assertEqual + NULL|self)  334 LOAD_GLOBAL(len + NULL)
      344 LOAD_FAST_BORROW(old)  346 CALL(1)  354 LOAD_SMALL_INT(3)  356 CALL(2)  364 POP_TOP
147   victim = min(old)
      366 LOAD_GLOBAL(min + NULL)  376 LOAD_FAST_BORROW(old)  378 CALL(1)  386 STORE_FAST(victim)
148   attempts = errors = 0
      388 LOAD_SMALL_INT(0)  390 COPY(1)  392 STORE_FAST_STORE_FAST(attempts, errors)
149   replacement = detected = None
      394 LOAD_CONST(None)  396 COPY(1)  398 STORE_FAST_STORE_FAST(replacement, detected)
150   seen = set()
      400 LOAD_GLOBAL(set + NULL)  410 CALL(0)  418 STORE_FAST(seen)
151   start = time.monotonic_ns()
      420 LOAD_GLOBAL(time)  430 LOAD_ATTR(monotonic_ns)  450 PUSH_NULL  452 CALL(0)
      460 STORE_FAST(start)
152   os.kill(victim, signal.SIGKILL)
      462 LOAD_FAST_BORROW(os)  464 LOAD_ATTR(kill + NULL|self)  484 LOAD_FAST_BORROW_LOAD_FAST_BORROW(victim, signal)
      486 LOAD_ATTR(SIGKILL)  506 CALL(2)  514 POP_TOP
153   while time.monotonic_ns() - start < 8_000_000_000:
      516 LOAD_GLOBAL(time)  526 LOAD_ATTR(monotonic_ns)  546 PUSH_NULL  548 CALL(0)
      556 LOAD_FAST_BORROW(start)  558 BINARY_OP(-)  570 LOAD_CONST(8000000000)  572 COMPARE_OP(bool(<))
      576 EXTENDED_ARG(1)  578 POP_JUMP_IF_FALSE(to 1262)  582 NOT_TAKEN
154   attempts += 1
      584 LOAD_FAST_BORROW(attempts)  586 LOAD_SMALL_INT(1)  588 BINARY_OP(+=)  600 STORE_FAST(attempts)
155   try:
      602 NOP
156   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      604 LOAD_GLOBAL(closing + NULL)  614 LOAD_GLOBAL(HTTPConnection + NULL)  624 LOAD_CONST('127.0.0.1')
      626 LOAD_FAST_BORROW(port)  628 LOAD_SMALL_INT(2)  630 LOAD_CONST(('timeout',))
      632 CALL_KW(3)  640 CALL(1)  648 COPY(1)  650 LOAD_SPECIAL(__exit__)  652 SWAP(2)
      654 SWAP(3)  656 LOAD_SPECIAL(__enter__)  658 CALL(0)  666 STORE_FAST(client)
157   client.request("GET", "/")
      668 LOAD_FAST_BORROW(client)  670 LOAD_ATTR(request + NULL|self)  690 LOAD_CONST('GET')
      692 LOAD_CONST('/')  694 CALL(2)  702 POP_TOP
158   with client.getresponse() as reply:
      704 LOAD_FAST_BORROW(client)  706 LOAD_ATTR(getresponse + NULL|self)  726 CALL(0)
      734 COPY(1)  736 LOAD_SPECIAL(__exit__)  738 SWAP(2)  740 SWAP(3)  742 LOAD_SPECIAL(__enter__)
      744 CALL(0)  752 STORE_FAST(reply)
159   if reply.status == 200:
      754 LOAD_FAST_BORROW(reply)  756 LOAD_ATTR(status)  776 LOAD_SMALL_INT(200)
      778 COMPARE_OP(bool(==))  782 POP_JUMP_IF_FALSE(to 870)  786 NOT_TAKEN
160   seen.add(int(reply.read()))
      788 LOAD_FAST_BORROW(seen)  790 LOAD_ATTR(add + NULL|self)  810 LOAD_GLOBAL(int + NULL)
      820 LOAD_FAST_BORROW(reply)  822 LOAD_ATTR(read + NULL|self)  842 CALL(0)  850 CALL(1)
      858 CALL(1)  866 POP_TOP  868 JUMP_FORWARD(to 888)
162   errors += 1
      870 LOAD_FAST_BORROW(errors)  872 LOAD_SMALL_INT(1)  874 BINARY_OP(+=)  886 STORE_FAST(errors)
158   with client.getresponse() as reply:
      888 LOAD_CONST(None)  890 LOAD_CONST(None)  892 LOAD_CONST(None)  894 CALL(3)
      902 POP_TOP
156   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      904 LOAD_CONST(None)  906 LOAD_CONST(None)  908 LOAD_CONST(None)  910 CALL(3)
      918 POP_TOP
165   ready = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      920 LOAD_GLOBAL(status + NULL)  930 LOAD_FAST(db)  932 CALL(1)  940 LOAD_CONST('inventory')
      942 BINARY_OP([])  954 GET_ITER  956 LOAD_FAST_AND_CLEAR(r)  958 SWAP(2)  960 BUILD_SET(0)
      962 SWAP(2)
165   ready = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      964 FOR_ITER(to 1024)  968 STORE_FAST_LOAD_FAST(r, r)  970 LOAD_CONST('ready')
      972 BINARY_OP([])  984 TO_BOOL  992 POP_JUMP_IF_TRUE(to 1002)  996 NOT_TAKEN  998 JUMP_BACKWARD(to 964)
165   ready = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      1002 LOAD_FAST(r)  1004 LOAD_CONST('pid')  1006 BINARY_OP([])  1018 SET_ADD(2)
      1020 JUMP_BACKWARD(to 964)
165   ready = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      1024 END_FOR  1026 POP_ITER  1028 STORE_FAST(ready)  1030 STORE_FAST(r)
166   if victim not in ready and detected is None:
      1032 LOAD_FAST(victim)  1034 LOAD_FAST(ready)  1036 CONTAINS_OP(not in)  1040 POP_JUMP_IF_FALSE(to 1110)
      1044 NOT_TAKEN  1046 LOAD_FAST(detected)  1048 POP_JUMP_IF_NOT_NONE(to 1110)
      1052 NOT_TAKEN
167   detected = time.monotonic_ns() - start
      1054 LOAD_GLOBAL(time)  1064 LOAD_ATTR(monotonic_ns)  1084 PUSH_NULL  1086 CALL(0)
      1094 LOAD_FAST(start)  1096 BINARY_OP(-)  1108 STORE_FAST(detected)
168   if len(ready) == 3 and ready - old and ready <= seen:
      1110 LOAD_GLOBAL(len + NULL)  1120 LOAD_FAST(ready)  1122 CALL(1)  1130 LOAD_SMALL_INT(3)
      1132 COMPARE_OP(bool(==))  1136 POP_JUMP_IF_TRUE(to 1148)  1140 NOT_TAKEN  1142 EXTENDED_ARG(1)
      1144 JUMP_BACKWARD(to 516)
168   if len(ready) == 3 and ready - old and ready <= seen:
      1148 LOAD_FAST(ready)  1150 LOAD_FAST(old)  1152 BINARY_OP(-)  1164 TO_BOOL  1172 POP_JUMP_IF_TRUE(to 1184)
      1176 NOT_TAKEN  1178 EXTENDED_ARG(1)  1180 JUMP_BACKWARD(to 516)
168   if len(ready) == 3 and ready - old and ready <= seen:
      1184 LOAD_FAST(ready)  1186 LOAD_FAST(seen)  1188 COMPARE_OP(bool(<=))  1192 POP_JUMP_IF_TRUE(to 1204)
      1196 NOT_TAKEN  1198 EXTENDED_ARG(1)  1200 JUMP_BACKWARD(to 516)
169   replacement = time.monotonic_ns() - start
      1204 LOAD_GLOBAL(time)  1214 LOAD_ATTR(monotonic_ns)  1234 PUSH_NULL  1236 CALL(0)
      1244 LOAD_FAST(start)  1246 BINARY_OP(-)  1258 STORE_FAST(replacement)
170   break
      1260 NOP
171   self.assertIsNotNone(replacement)
      1262 LOAD_FAST_BORROW(self)  1264 LOAD_ATTR(assertIsNotNone + NULL|self)  1284 LOAD_FAST_BORROW(replacement)
      1286 CALL(1)  1294 POP_TOP
172   self.assertEqual(old - ready, {victim})
      1296 LOAD_FAST_BORROW(self)  1298 LOAD_ATTR(assertEqual + NULL|self)  1318 LOAD_FAST_BORROW(old)
      1320 LOAD_FAST_CHECK(ready)  1322 BINARY_OP(-)  1334 LOAD_FAST_BORROW(victim)
      1336 BUILD_SET(1)  1338 CALL(2)  1346 POP_TOP
173   print("worker-loss", attempts, errors, detected, replacement)
      1348 LOAD_GLOBAL(print + NULL)  1358 LOAD_CONST('worker-loss')  1360 LOAD_FAST_BORROW_LOAD_FAST_BORROW(attempts, errors)
      1362 LOAD_FAST_BORROW_LOAD_FAST_BORROW(detected, replacement)  1364 CALL(5)
      1372 POP_TOP
143   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1374 LOAD_CONST(None)  1376 LOAD_CONST(None)  1378 LOAD_CONST(None)  1380 CALL(3)
      1388 POP_TOP
143   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1390 LOAD_CONST(None)  1392 LOAD_CONST(None)  1394 LOAD_CONST(None)  1396 CALL(3)
      1404 POP_TOP  1406 LOAD_CONST(None)  1408 RETURN_VALUE
  -   (compiler-generated)
      1410 SWAP(2)  1412 POP_TOP
145   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      1414 SWAP(2)  1416 STORE_FAST(r)  1418 RERAISE(0)
158   with client.getresponse() as reply:
      1420 PUSH_EXC_INFO  1422 WITH_EXCEPT_START  1424 TO_BOOL  1432 POP_JUMP_IF_TRUE(to 1440)
      1436 NOT_TAKEN  1438 RERAISE(2)
158   with client.getresponse() as reply:
      1440 POP_TOP  1442 POP_EXCEPT  1444 POP_TOP  1446 POP_TOP  1448 POP_TOP  1450 EXTENDED_ARG(1)
      1452 JUMP_BACKWARD_NO_INTERRUPT(to 904)
  -   (compiler-generated)
      1454 COPY(3)  1456 POP_EXCEPT  1458 RERAISE(1)
156   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      1460 PUSH_EXC_INFO  1462 WITH_EXCEPT_START  1464 TO_BOOL  1472 POP_JUMP_IF_TRUE(to 1480)
      1476 NOT_TAKEN  1478 RERAISE(2)
156   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      1480 POP_TOP  1482 POP_EXCEPT  1484 POP_TOP  1486 POP_TOP  1488 POP_TOP  1490 EXTENDED_ARG(1)
      1492 JUMP_BACKWARD_NO_INTERRUPT(to 920)
  -   (compiler-generated)
      1494 COPY(3)  1496 POP_EXCEPT  1498 RERAISE(1)  1500 PUSH_EXC_INFO
163   except (OSError, HTTPException, ValueError):
      1502 LOAD_GLOBAL(OSError)  1512 LOAD_FAST(HTTPException)  1514 LOAD_GLOBAL(ValueError)
      1524 BUILD_TUPLE(3)  1526 CHECK_EXC_MATCH  1528 POP_JUMP_IF_FALSE(to 1560)  1532 NOT_TAKEN
      1534 POP_TOP
164   errors += 1
      1536 LOAD_FAST(errors)  1538 LOAD_SMALL_INT(1)  1540 BINARY_OP(+=)  1552 STORE_FAST(errors)
      1554 POP_EXCEPT  1556 EXTENDED_ARG(1)  1558 JUMP_BACKWARD_NO_INTERRUPT(to 920)
163   except (OSError, HTTPException, ValueError):
      1560 RERAISE(0)
  -   (compiler-generated)
      1562 COPY(3)  1564 POP_EXCEPT  1566 RERAISE(1)  1568 SWAP(2)  1570 POP_TOP
165   ready = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      1572 SWAP(2)  1574 STORE_FAST(r)  1576 RERAISE(0)
143   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1578 PUSH_EXC_INFO  1580 WITH_EXCEPT_START  1582 TO_BOOL  1590 POP_JUMP_IF_TRUE(to 1598)
      1594 NOT_TAKEN  1596 RERAISE(2)
143   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1598 POP_TOP  1600 POP_EXCEPT  1602 POP_TOP  1604 POP_TOP  1606 POP_TOP  1608 JUMP_BACKWARD_NO_INTERRUPT(to 1390)
  -   (compiler-generated)
      1610 COPY(3)  1612 POP_EXCEPT  1614 RERAISE(1)
143   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1616 PUSH_EXC_INFO  1618 WITH_EXCEPT_START  1620 TO_BOOL  1628 POP_JUMP_IF_TRUE(to 1636)
      1632 NOT_TAKEN  1634 RERAISE(2)
143   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1636 POP_TOP  1638 POP_EXCEPT  1640 POP_TOP  1642 POP_TOP  1644 POP_TOP  1646 LOAD_CONST(None)
      1648 RETURN_VALUE
  -   (compiler-generated)
      1650 COPY(3)  1652 POP_EXCEPT  1654 RERAISE(1)
```

#### `ClusterTest.test_pending`

```text
175   def test_pending(self):
      0 RESUME(0)
176   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(cluster + NULL|self)  24 CALL(0)  32 COPY(1)
      34 LOAD_SPECIAL(__exit__)  36 SWAP(2)  38 SWAP(3)  40 LOAD_SPECIAL(__enter__)
      42 CALL(0)  50 UNPACK_SEQUENCE(2)  54 STORE_FAST_STORE_FAST(cli, port)  56 LOAD_GLOBAL(closing + NULL)
      66 LOAD_GLOBAL(connect + NULL)  76 LOAD_FAST_BORROW(cli)  78 LOAD_CONST(-1)
      80 BINARY_OP([])  92 CALL(1)  100 CALL(1)  108 COPY(1)  110 LOAD_SPECIAL(__exit__)
      112 SWAP(2)  114 SWAP(3)  116 LOAD_SPECIAL(__enter__)  118 CALL(0)  126 STORE_FAST(db)
177   path = Path(cli[-1]).with_suffix(".json")
      128 LOAD_GLOBAL(Path + NULL)  138 LOAD_FAST_BORROW(cli)  140 LOAD_CONST(-1)
      142 BINARY_OP([])  154 CALL(1)  162 LOAD_ATTR(with_suffix + NULL|self)  182 LOAD_CONST('.json')
      184 CALL(1)  192 STORE_FAST(path)
178   path.write_text(json.dumps(dict(status(db)["desired"]["demo"], mem_mb=512)))
      194 LOAD_FAST_BORROW(path)  196 LOAD_ATTR(write_text + NULL|self)  216 LOAD_GLOBAL(json)
      226 LOAD_ATTR(dumps)  246 PUSH_NULL  248 LOAD_GLOBAL(dict + NULL)  258 LOAD_GLOBAL(status + NULL)
      268 LOAD_FAST_BORROW(db)  270 CALL(1)  278 LOAD_CONST('desired')  280 BINARY_OP([])
      292 LOAD_CONST('demo')  294 BINARY_OP([])  306 LOAD_CONST(512)  308 LOAD_CONST(('mem_mb',))
      310 CALL_KW(2)  318 CALL(1)  326 CALL(1)  334 POP_TOP
179   update(db, Namespace(action="apply", file=path))
      336 LOAD_GLOBAL(update + NULL)  346 LOAD_FAST_BORROW(db)  348 LOAD_GLOBAL(Namespace + NULL)
      358 LOAD_CONST('apply')  360 LOAD_FAST_BORROW(path)  362 LOAD_CONST(('action', 'file'))
      364 CALL_KW(2)  372 CALL(2)  380 POP_TOP
180   time.sleep(1)
      382 LOAD_GLOBAL(time)  392 LOAD_ATTR(sleep)  412 PUSH_NULL  414 LOAD_SMALL_INT(1)
      416 CALL(1)  424 POP_TOP
181   rows = status(db)["inventory"]
      426 LOAD_GLOBAL(status + NULL)  436 LOAD_FAST_BORROW(db)  438 CALL(1)  446 LOAD_CONST('inventory')
      448 BINARY_OP([])  460 STORE_FAST(rows)
182   self.assertEqual(len(rows), 3)
      462 LOAD_FAST_BORROW(self)  464 LOAD_ATTR(assertEqual + NULL|self)  484 LOAD_GLOBAL(len + NULL)
      494 LOAD_FAST_BORROW(rows)  496 CALL(1)  504 LOAD_SMALL_INT(3)  506 CALL(2)  514 POP_TOP
183   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      516 LOAD_FAST(self)  518 LOAD_ATTR(assertTrue + NULL|self)  538 LOAD_GLOBAL(all)
      548 COPY(1)  550 LOAD_COMMON_CONSTANT(<built-in function all>)  552 IS_OP(is)
      554 POP_JUMP_IF_FALSE(to 614)  558 NOT_TAKEN  560 POP_TOP  562 LOAD_CONST(<genexpr>)
      564 MAKE_FUNCTION  566 LOAD_FAST_BORROW(rows)  568 GET_ITER  570 CALL(0)
183   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      578 FOR_ITER(to 606)  582 TO_BOOL  590 POP_JUMP_IF_FALSE(to 600)  594 NOT_TAKEN
      596 JUMP_BACKWARD(to 578)
183   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      600 POP_ITER  602 LOAD_CONST(False)  604 JUMP_FORWARD(to 640)
183   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      606 END_FOR  608 POP_ITER  610 LOAD_CONST(True)  612 JUMP_FORWARD(to 640)
183   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      614 PUSH_NULL  616 LOAD_CONST(<genexpr>)  618 MAKE_FUNCTION  620 LOAD_FAST_BORROW(rows)
      622 GET_ITER  624 CALL(0)  632 CALL(1)
183   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      640 CALL(1)  648 POP_TOP
176   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      650 LOAD_CONST(None)  652 LOAD_CONST(None)  654 LOAD_CONST(None)  656 CALL(3)
      664 POP_TOP
176   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      666 LOAD_CONST(None)  668 LOAD_CONST(None)  670 LOAD_CONST(None)  672 CALL(3)
      680 POP_TOP  682 LOAD_CONST(None)  684 RETURN_VALUE  686 PUSH_EXC_INFO  688 WITH_EXCEPT_START
      690 TO_BOOL  698 POP_JUMP_IF_TRUE(to 706)  702 NOT_TAKEN  704 RERAISE(2)
176   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      706 POP_TOP  708 POP_EXCEPT  710 POP_TOP  712 POP_TOP  714 POP_TOP  716 JUMP_BACKWARD_NO_INTERRUPT(to 666)
  -   (compiler-generated)
      718 COPY(3)  720 POP_EXCEPT  722 RERAISE(1)
176   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      724 PUSH_EXC_INFO  726 WITH_EXCEPT_START  728 TO_BOOL  736 POP_JUMP_IF_TRUE(to 744)
      740 NOT_TAKEN  742 RERAISE(2)
176   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      744 POP_TOP  746 POP_EXCEPT  748 POP_TOP  750 POP_TOP  752 POP_TOP  754 LOAD_CONST(None)
      756 RETURN_VALUE
  -   (compiler-generated)
      758 COPY(3)  760 POP_EXCEPT  762 RERAISE(1)
```

#### `ClusterTest.test_pending.<locals>.<genexpr>`

```text
183   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
183   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      8 FOR_ITER(to 68)  12 STORE_FAST_LOAD_FAST(r, r)  14 LOAD_CONST('bucket')  16 BINARY_OP([])
      28 LOAD_CONST(None)  30 IS_OP(is)  32 COPY(1)  34 TO_BOOL  42 POP_JUMP_IF_FALSE(to 58)
      46 NOT_TAKEN  48 POP_TOP  50 LOAD_CONST('pid')  52 LOAD_FAST_BORROW(r)  54 CONTAINS_OP(not in)
183   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      58 YIELD_VALUE(0)  60 RESUME(5)  62 POP_TOP  64 JUMP_BACKWARD(to 8)
183   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      68 END_FOR  70 POP_ITER  72 LOAD_CONST(None)  74 RETURN_VALUE
  -   (compiler-generated)
      76 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  78 RERAISE(1)
```
