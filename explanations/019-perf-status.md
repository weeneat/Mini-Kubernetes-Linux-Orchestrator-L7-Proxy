# 019 — Compare desired and observed state through the CLI

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `d9727b6`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/019-perf-status.md`.

- `minikube_py/cli.py` at blob `3435cc1e327f458f94c0d11019ea2e80d4dd812a`
- `minikube_py/agent/run.py` at blob `cc122dc744fe8ea4600506273a565226ff9bb0c6`
- `test_cluster.py` at blob `a4238539881c3c1057dcd50b03b8047bb483d6c2`

`python3 -m unittest -v test_cluster test_worker test_process test_proxy test_health test_spec test_scheduler` passed 10 tests in 3.951 s. Three-slot in-memory status averaged 9.28 µs.

The timed call reads an inventory with three pending entries and no
service rows from in-memory SQLite. The query and JSON decoding scale with
the returned data. Disk latency, process startup and formatting are excluded.
The integration test additionally includes subprocess waits and TCP.
For the 017 timing on this revision, connect already creates the table,
so omit the setup statement that creates it a second time.

[Step-by-step explanation](019-explain-status.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 10,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 10000 -s 'from minikube_py.cli import connect,status; from minikube_py.agent.run import publish,Agent; db=connect(":memory:"); publish(db,Agent(),{("demo",i):i for i in range(3)})' 'status(db)'
```

Batch times in ns were 92372011, 89551577, 89502957, 92013590, 98721141, 92958076, 92532798, 95559479, 92156424.

- Mean = 835,368,053 / 90,000 = **9,281.87 ns/op**.
- Idealized local target = fastest batch / 10,000 = **8,950.30 ns/op**.
  Gap = 331.57 ns/op or 3.70%.
- Practical target = third fastest batch / 10,000 = **9,201.36 ns/op**.
  Gap = 80.51 ns/op or 0.87%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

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
 16   def specs(db):
      68 LOAD_CONST(specs)  70 MAKE_FUNCTION  72 STORE_NAME(specs)
 19   def update(db, args):
      74 LOAD_CONST(update)  76 MAKE_FUNCTION  78 STORE_NAME(update)
 31   def status(db):
      80 LOAD_CONST(status)  82 MAKE_FUNCTION  84 STORE_NAME(status)
 37   def main():
      86 LOAD_CONST(main)  88 MAKE_FUNCTION  90 STORE_NAME(main)
 56   if __name__ == "__main__":
      92 LOAD_NAME(__name__)  94 LOAD_CONST('__main__')  96 COMPARE_OP(bool(==))  100 POP_JUMP_IF_FALSE(to 124)
      104 NOT_TAKEN
 57   main()
      106 LOAD_NAME(main)  108 PUSH_NULL  110 CALL(0)  118 POP_TOP  120 LOAD_CONST(None)
      122 RETURN_VALUE
 56   if __name__ == "__main__":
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
 14   return db
      114 LOAD_FAST_BORROW(db)  116 RETURN_VALUE
```

#### `specs`

```text
 16   def specs(db):
      0 RESUME(0)
 17   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      2 LOAD_FAST_BORROW(db)  4 LOAD_ATTR(execute + NULL|self)  24 LOAD_CONST('SELECT name,spec FROM services')
      26 CALL(1)  34 GET_ITER  36 LOAD_FAST_AND_CLEAR(name)  38 LOAD_FAST_AND_CLEAR(data)
      40 SWAP(3)  42 BUILD_MAP(0)  44 SWAP(2)
 17   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      46 FOR_ITER(to 106)  50 UNPACK_SEQUENCE(2)  54 STORE_FAST_STORE_FAST(name, data)
      56 LOAD_FAST_BORROW(name)  58 LOAD_GLOBAL(json)  68 LOAD_ATTR(loads)  88 PUSH_NULL
      90 LOAD_FAST_BORROW(data)  92 CALL(1)  100 MAP_ADD(2)  102 JUMP_BACKWARD(to 46)
 17   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      106 END_FOR  108 POP_ITER  110 SWAP(3)  112 STORE_FAST(data)  114 STORE_FAST(name)
      116 RETURN_VALUE
  -   (compiler-generated)
      118 SWAP(2)  120 POP_TOP
 17   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      122 SWAP(3)  124 STORE_FAST(data)  126 STORE_FAST(name)  128 RERAISE(0)
```

#### `update`

```text
 19   def update(db, args):
      0 RESUME(0)
 20   if args.action == "apply":
      2 LOAD_FAST_BORROW(args)  4 LOAD_ATTR(action)  24 LOAD_CONST('apply')  26 COMPARE_OP(bool(==))
      30 POP_JUMP_IF_FALSE(to 146)  34 NOT_TAKEN
 21   spec = validate(json.loads(args.file.read_text()))
      36 LOAD_GLOBAL(validate + NULL)  46 LOAD_GLOBAL(json)  56 LOAD_ATTR(loads)  76 PUSH_NULL
      78 LOAD_FAST_BORROW(args)  80 LOAD_ATTR(file)  100 LOAD_ATTR(read_text + NULL|self)
      120 CALL(0)  128 CALL(1)  136 CALL(1)  144 STORE_FAST(spec)
 22   with db:
      146 LOAD_FAST(db)  148 COPY(1)  150 LOAD_SPECIAL(__exit__)  152 SWAP(2)  154 SWAP(3)
      156 LOAD_SPECIAL(__enter__)  158 CALL(0)  166 POP_TOP
 23   db.execute("BEGIN IMMEDIATE")
      168 LOAD_FAST_BORROW(db)  170 LOAD_ATTR(execute + NULL|self)  190 LOAD_CONST('BEGIN IMMEDIATE')
      192 CALL(1)  200 POP_TOP
 24   if args.action == "scale":
      202 LOAD_FAST_BORROW(args)  204 LOAD_ATTR(action)  224 LOAD_CONST('scale')  226 COMPARE_OP(bool(==))
      230 POP_JUMP_IF_FALSE(to 344)  234 NOT_TAKEN
 25   spec = specs(db)[args.name]
      236 LOAD_GLOBAL(specs + NULL)  246 LOAD_FAST_BORROW(db)  248 CALL(1)  256 LOAD_FAST_BORROW(args)
      258 LOAD_ATTR(name)  278 BINARY_OP([])  290 STORE_FAST(spec)
 26   spec["replicas"] = args.count
      292 LOAD_FAST_BORROW(args)  294 LOAD_ATTR(count)  314 LOAD_FAST_BORROW(spec)
      316 LOAD_CONST('replicas')  318 STORE_SUBSCR
 27   validate(spec)
      322 LOAD_GLOBAL(validate + NULL)  332 LOAD_FAST_BORROW(spec)  334 CALL(1)  342 POP_TOP
 28   db.execute("INSERT OR REPLACE INTO services VALUES (?,?)", (spec["name"], json.dumps(spec)))
      344 LOAD_FAST_BORROW(db)  346 LOAD_ATTR(execute + NULL|self)  366 LOAD_CONST('INSERT OR REPLACE INTO services VALUES (?,?)')
      368 LOAD_FAST_CHECK(spec)  370 LOAD_CONST('name')  372 BINARY_OP([])  384 LOAD_GLOBAL(json)
      394 LOAD_ATTR(dumps)  414 PUSH_NULL  416 LOAD_FAST_BORROW(spec)  418 CALL(1)  426 BUILD_TUPLE(2)
      428 CALL(2)  436 POP_TOP
 22   with db:
      438 LOAD_CONST(None)  440 LOAD_CONST(None)  442 LOAD_CONST(None)  444 CALL(3)
      452 POP_TOP  454 LOAD_CONST(None)  456 RETURN_VALUE  458 PUSH_EXC_INFO  460 WITH_EXCEPT_START
      462 TO_BOOL  470 POP_JUMP_IF_TRUE(to 478)  474 NOT_TAKEN  476 RERAISE(2)
 22   with db:
      478 POP_TOP  480 POP_EXCEPT  482 POP_TOP  484 POP_TOP  486 POP_TOP  488 LOAD_CONST(None)
      490 RETURN_VALUE
  -   (compiler-generated)
      492 COPY(3)  494 POP_EXCEPT  496 RERAISE(1)
```

#### `status`

```text
 31   def status(db):
      0 RESUME(0)
 32   row = db.execute("SELECT updated,data FROM inventory WHERE id=1").fetchone()
      2 LOAD_FAST_BORROW(db)  4 LOAD_ATTR(execute + NULL|self)  24 LOAD_CONST('SELECT updated,data FROM inventory WHERE id=1')
      26 CALL(1)  34 LOAD_ATTR(fetchone + NULL|self)  54 CALL(0)  62 STORE_FAST(row)
 33   return dict(desired=specs(db), updated=row[0] if row else None,
      64 LOAD_GLOBAL(dict + NULL)  74 LOAD_GLOBAL(specs + NULL)  84 LOAD_FAST_BORROW(db)
      86 CALL(1)  94 LOAD_FAST_BORROW(row)  96 TO_BOOL  104 POP_JUMP_IF_FALSE(to 128)
      108 NOT_TAKEN  110 LOAD_FAST_BORROW(row)  112 LOAD_SMALL_INT(0)  114 BINARY_OP([])
      126 JUMP_FORWARD(to 130)
 33   return dict(desired=specs(db), updated=row[0] if row else None,
      128 LOAD_CONST(None)
 34   inventory=json.loads(row[1]) if row else None)
      130 LOAD_FAST_BORROW(row)  132 TO_BOOL  140 POP_JUMP_IF_FALSE(to 214)  144 NOT_TAKEN
      146 LOAD_GLOBAL(json)  156 LOAD_ATTR(loads)  176 PUSH_NULL  178 LOAD_FAST_BORROW(row)
      180 LOAD_SMALL_INT(1)  182 BINARY_OP([])  194 CALL(1)
 33   return dict(desired=specs(db), updated=row[0] if row else None,
      202 LOAD_CONST(('desired', 'updated', 'inventory'))  204 CALL_KW(3)  212 RETURN_VALUE
 34   inventory=json.loads(row[1]) if row else None)
      214 LOAD_CONST(None)
 33   return dict(desired=specs(db), updated=row[0] if row else None,
      216 LOAD_CONST(('desired', 'updated', 'inventory'))  218 CALL_KW(3)  226 RETURN_VALUE
```

#### `main`

```text
 37   def main():
      0 RESUME(0)
 38   parser = argparse.ArgumentParser()
      2 LOAD_GLOBAL(argparse)  12 LOAD_ATTR(ArgumentParser)  32 PUSH_NULL  34 CALL(0)
      42 STORE_FAST(parser)
 39   parser.add_argument("--db", default="cluster.db")
      44 LOAD_FAST_BORROW(parser)  46 LOAD_ATTR(add_argument + NULL|self)  66 LOAD_CONST('--db')
      68 LOAD_CONST('cluster.db')  70 LOAD_CONST(('default',))  72 CALL_KW(2)  80 POP_TOP
 40   actions = parser.add_subparsers(dest="action", required=True)
      82 LOAD_FAST_BORROW(parser)  84 LOAD_ATTR(add_subparsers + NULL|self)  104 LOAD_CONST('action')
      106 LOAD_CONST(True)  108 LOAD_CONST(('dest', 'required'))  110 CALL_KW(2)  118 STORE_FAST(actions)
 41   actions.add_parser("apply").add_argument("file", type=Path)
      120 LOAD_FAST_BORROW(actions)  122 LOAD_ATTR(add_parser + NULL|self)  142 LOAD_CONST('apply')
      144 CALL(1)  152 LOAD_ATTR(add_argument + NULL|self)  172 LOAD_CONST('file')
      174 LOAD_GLOBAL(Path)  184 LOAD_CONST(('type',))  186 CALL_KW(2)  194 POP_TOP
 42   scale = actions.add_parser("scale")
      196 LOAD_FAST_BORROW(actions)  198 LOAD_ATTR(add_parser + NULL|self)  218 LOAD_CONST('scale')
      220 CALL(1)  228 STORE_FAST(scale)
 43   scale.add_argument("name")
      230 LOAD_FAST_BORROW(scale)  232 LOAD_ATTR(add_argument + NULL|self)  252 LOAD_CONST('name')
      254 CALL(1)  262 POP_TOP
 44   scale.add_argument("count", type=int)
      264 LOAD_FAST_BORROW(scale)  266 LOAD_ATTR(add_argument + NULL|self)  286 LOAD_CONST('count')
      288 LOAD_GLOBAL(int)  298 LOAD_CONST(('type',))  300 CALL_KW(2)  308 POP_TOP
 45   actions.add_parser("status")
      310 LOAD_FAST_BORROW(actions)  312 LOAD_ATTR(add_parser + NULL|self)  332 LOAD_CONST('status')
      334 CALL(1)  342 POP_TOP
 46   args = parser.parse_args()
      344 LOAD_FAST_BORROW(parser)  346 LOAD_ATTR(parse_args + NULL|self)  366 CALL(0)
      374 STORE_FAST(args)
 47   with closing(connect(args.db)) as db:
      376 LOAD_GLOBAL(closing + NULL)  386 LOAD_GLOBAL(connect + NULL)  396 LOAD_FAST_BORROW(args)
      398 LOAD_ATTR(db)  418 CALL(1)  426 CALL(1)  434 COPY(1)  436 LOAD_SPECIAL(__exit__)
      438 SWAP(2)  440 SWAP(3)  442 LOAD_SPECIAL(__enter__)  444 CALL(0)  452 STORE_FAST(db)
 48   try:
      454 NOP
 49   if args.action != "status":
      456 LOAD_FAST_BORROW(args)  458 LOAD_ATTR(action)  478 LOAD_CONST('status')
      480 COMPARE_OP(bool(!=))  484 POP_JUMP_IF_FALSE(to 512)  488 NOT_TAKEN
 50   update(db, args)
      490 LOAD_GLOBAL(update + NULL)  500 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, args)
      502 CALL(2)  510 POP_TOP
 51   print(json.dumps(status(db), indent=2, sort_keys=True))
      512 LOAD_GLOBAL(print + NULL)  522 LOAD_GLOBAL(json)  532 LOAD_ATTR(dumps)  552 PUSH_NULL
      554 LOAD_GLOBAL(status + NULL)  564 LOAD_FAST_BORROW(db)  566 CALL(1)  574 LOAD_SMALL_INT(2)
      576 LOAD_CONST(True)  578 LOAD_CONST(('indent', 'sort_keys'))  580 CALL_KW(3)
      588 CALL(1)  596 POP_TOP
 47   with closing(connect(args.db)) as db:
      598 LOAD_CONST(None)  600 LOAD_CONST(None)  602 LOAD_CONST(None)  604 CALL(3)
      612 POP_TOP  614 LOAD_CONST(None)  616 RETURN_VALUE
  -   (compiler-generated)
      618 PUSH_EXC_INFO
 52   except (ValueError, KeyError, OSError) as error:
      620 LOAD_GLOBAL(ValueError)  630 LOAD_GLOBAL(KeyError)  640 LOAD_GLOBAL(OSError)
      650 BUILD_TUPLE(3)  652 CHECK_EXC_MATCH  654 POP_JUMP_IF_FALSE(to 732)  658 NOT_TAKEN
      660 STORE_FAST(error)
 53   parser.error(str(error))
      662 LOAD_FAST(parser)  664 LOAD_ATTR(error + NULL|self)  684 LOAD_GLOBAL(str + NULL)
      694 LOAD_FAST(error)  696 CALL(1)  704 CALL(1)  712 POP_TOP  714 POP_EXCEPT  716 LOAD_CONST(None)
      718 STORE_FAST(error)  720 DELETE_FAST(error)  722 JUMP_BACKWARD_NO_INTERRUPT(to 598)
  -   (compiler-generated)
      724 LOAD_CONST(None)  726 STORE_FAST(error)  728 DELETE_FAST(error)  730 RERAISE(1)
 52   except (ValueError, KeyError, OSError) as error:
      732 RERAISE(0)
  -   (compiler-generated)
      734 COPY(3)  736 POP_EXCEPT  738 RERAISE(1)
 47   with closing(connect(args.db)) as db:
      740 PUSH_EXC_INFO  742 WITH_EXCEPT_START  744 TO_BOOL  752 POP_JUMP_IF_TRUE(to 760)
      756 NOT_TAKEN  758 RERAISE(2)
 47   with closing(connect(args.db)) as db:
      760 POP_TOP  762 POP_EXCEPT  764 POP_TOP  766 POP_TOP  768 POP_TOP  770 LOAD_CONST(None)
      772 RETURN_VALUE
  -   (compiler-generated)
      774 COPY(3)  776 POP_EXCEPT  778 RERAISE(1)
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
 47   if __name__ == "__main__":
      118 LOAD_NAME(__name__)  120 LOAD_CONST('__main__')  122 COMPARE_OP(bool(==))
      126 POP_JUMP_IF_FALSE(to 150)  130 NOT_TAKEN
 48   main()
      132 LOAD_NAME(main)  134 PUSH_NULL  136 CALL(0)  144 POP_TOP  146 LOAD_CONST(None)
      148 RETURN_VALUE
 47   if __name__ == "__main__":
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
 32   delegation = delegated_root() if args.cgroups else None
      424 LOAD_FAST_BORROW(args)  426 LOAD_ATTR(cgroups)  446 TO_BOOL  454 POP_JUMP_IF_FALSE(to 480)
      458 NOT_TAKEN  460 LOAD_GLOBAL(delegated_root + NULL)  470 CALL(0)  478 JUMP_FORWARD(to 482)
 32   delegation = delegated_root() if args.cgroups else None
      480 LOAD_CONST(None)
 32   delegation = delegated_root() if args.cgroups else None
      482 STORE_FAST(delegation)
 33   stopped = []
      484 BUILD_LIST(0)  486 STORE_DEREF(stopped)
 34   for sig in (signal.SIGTERM, signal.SIGINT):
      488 LOAD_GLOBAL(signal)  498 LOAD_ATTR(SIGTERM)  518 LOAD_GLOBAL(signal)  528 LOAD_ATTR(SIGINT)
      548 BUILD_TUPLE(2)  550 GET_ITER
 34   for sig in (signal.SIGTERM, signal.SIGINT):
      552 FOR_ITER(to 616)  556 STORE_FAST(sig)
 35   signal.signal(sig, lambda *_: stopped.append(True))
      558 LOAD_GLOBAL(signal)  568 LOAD_ATTR(signal)  588 PUSH_NULL  590 LOAD_FAST_BORROW(sig)
      592 LOAD_FAST_BORROW(stopped)  594 BUILD_TUPLE(1)  596 LOAD_CONST(<lambda>)
      598 MAKE_FUNCTION  600 SET_FUNCTION_ATTRIBUTE(closure)  602 CALL(2)  610 POP_TOP
      612 JUMP_BACKWARD(to 552)
 34   for sig in (signal.SIGTERM, signal.SIGINT):
      616 END_FOR  618 POP_ITER
 36   with closing(Agent(delegation)) as agent:
      620 LOAD_GLOBAL(closing + NULL)  630 LOAD_GLOBAL(Agent + NULL)  640 LOAD_FAST_BORROW(delegation)
      642 CALL(1)  650 CALL(1)  658 COPY(1)  660 LOAD_SPECIAL(__exit__)  662 SWAP(2)  664 SWAP(3)
      666 LOAD_SPECIAL(__enter__)  668 CALL(0)  676 STORE_FAST(agent)
 37   try:
      678 NOP
 38   while not stopped:
      680 LOAD_DEREF(stopped)  682 TO_BOOL  690 POP_JUMP_IF_TRUE(to 864)  694 NOT_TAKEN
 39   services = specs(db)
      696 LOAD_GLOBAL(specs + NULL)  706 LOAD_FAST_BORROW(db)  708 CALL(1)  716 STORE_FAST(services)
 40   plan = place(services, [(100, 256)] * 10)
      718 LOAD_GLOBAL(place + NULL)  728 LOAD_FAST_BORROW(services)  730 LOAD_CONST((100, 256))
      732 BUILD_LIST(1)  734 LOAD_SMALL_INT(10)  736 BINARY_OP(*)  748 CALL(2)  756 STORE_FAST(plan)
 41   agent.reconcile(services, plan)
      758 LOAD_FAST_BORROW(agent)  760 LOAD_ATTR(reconcile + NULL|self)  780 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      782 CALL(2)  790 POP_TOP
 42   publish(db, agent, plan)
      792 LOAD_GLOBAL(publish + NULL)  802 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      804 LOAD_FAST_BORROW(plan)  806 CALL(3)  814 POP_TOP
 43   time.sleep(0.2)
      816 LOAD_GLOBAL(time)  826 LOAD_ATTR(sleep)  846 PUSH_NULL  848 LOAD_CONST(0.2)
      850 CALL(1)  858 POP_TOP  860 JUMP_BACKWARD(to 680)
 38   while not stopped:
      864 NOP
 45   publish(db, agent, {})
      866 LOAD_GLOBAL(publish + NULL)  876 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      878 BUILD_MAP(0)  880 CALL(3)  888 POP_TOP  890 NOP
 36   with closing(Agent(delegation)) as agent:
      892 LOAD_CONST(None)  894 LOAD_CONST(None)  896 LOAD_CONST(None)  898 CALL(3)
      906 POP_TOP
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      908 LOAD_CONST(None)  910 LOAD_CONST(None)  912 LOAD_CONST(None)  914 CALL(3)
      922 POP_TOP
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      924 LOAD_CONST(None)  926 LOAD_CONST(None)  928 LOAD_CONST(None)  930 CALL(3)
      938 POP_TOP  940 LOAD_CONST(None)  942 RETURN_VALUE
  -   (compiler-generated)
      944 PUSH_EXC_INFO
 45   publish(db, agent, {})
      946 LOAD_GLOBAL(publish + NULL)  956 LOAD_FAST_LOAD_FAST(db, agent)  958 BUILD_MAP(0)
      960 CALL(3)  968 POP_TOP  970 RERAISE(0)
  -   (compiler-generated)
      972 COPY(3)  974 POP_EXCEPT  976 RERAISE(1)
 36   with closing(Agent(delegation)) as agent:
      978 PUSH_EXC_INFO  980 WITH_EXCEPT_START  982 TO_BOOL  990 POP_JUMP_IF_TRUE(to 998)
      994 NOT_TAKEN  996 RERAISE(2)
 36   with closing(Agent(delegation)) as agent:
      998 POP_TOP  1000 POP_EXCEPT  1002 POP_TOP  1004 POP_TOP  1006 POP_TOP  1008 JUMP_BACKWARD_NO_INTERRUPT(to 908)
  -   (compiler-generated)
      1010 COPY(3)  1012 POP_EXCEPT  1014 RERAISE(1)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1016 PUSH_EXC_INFO  1018 WITH_EXCEPT_START  1020 TO_BOOL  1028 POP_JUMP_IF_TRUE(to 1036)
      1032 NOT_TAKEN  1034 RERAISE(2)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1036 POP_TOP  1038 POP_EXCEPT  1040 POP_TOP  1042 POP_TOP  1044 POP_TOP  1046 JUMP_BACKWARD_NO_INTERRUPT(to 924)
  -   (compiler-generated)
      1048 COPY(3)  1050 POP_EXCEPT  1052 RERAISE(1)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1054 PUSH_EXC_INFO  1056 WITH_EXCEPT_START  1058 TO_BOOL  1066 POP_JUMP_IF_TRUE(to 1074)
      1070 NOT_TAKEN  1072 RERAISE(2)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1074 POP_TOP  1076 POP_EXCEPT  1078 POP_TOP  1080 POP_TOP  1082 POP_TOP  1084 LOAD_CONST(None)
      1086 RETURN_VALUE
  -   (compiler-generated)
      1088 COPY(3)  1090 POP_EXCEPT  1092 RERAISE(1)
```

#### `main.<locals>.<lambda>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 35   signal.signal(sig, lambda *_: stopped.append(True))
      2 RESUME(0)  4 LOAD_DEREF(stopped)  6 LOAD_ATTR(append + NULL|self)  26 LOAD_CONST(True)
      28 CALL(1)  36 RETURN_VALUE
```

### `test_cluster.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import json
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(json)  8 STORE_NAME(json)
  2   import subprocess
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(subprocess)  16 STORE_NAME(subprocess)
  3   import sys
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(sys)  24 STORE_NAME(sys)
  4   import tempfile
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(tempfile)  32 STORE_NAME(tempfile)
  5   import time
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(time)  40 STORE_NAME(time)
  6   import unittest
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(None)  46 IMPORT_NAME(unittest)  48 STORE_NAME(unittest)
  7   from contextlib import ExitStack
      50 LOAD_SMALL_INT(0)  52 LOAD_CONST(('ExitStack',))  54 IMPORT_NAME(contextlib)
      56 IMPORT_FROM(ExitStack)  58 STORE_NAME(ExitStack)  60 POP_TOP
  8   from http.client import HTTPConnection
      62 LOAD_SMALL_INT(0)  64 LOAD_CONST(('HTTPConnection',))  66 IMPORT_NAME(http.client)
      68 IMPORT_FROM(HTTPConnection)  70 STORE_NAME(HTTPConnection)  72 POP_TOP
 10   class ClusterTest(unittest.TestCase):
      74 LOAD_BUILD_CLASS  76 PUSH_NULL  78 LOAD_CONST(ClusterTest)  80 MAKE_FUNCTION
      82 LOAD_CONST('ClusterTest')  84 LOAD_NAME(unittest)  86 LOAD_ATTR(TestCase)
      106 CALL(3)  114 STORE_NAME(ClusterTest)  116 LOAD_CONST(None)  118 RETURN_VALUE
```

#### `ClusterTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 10   class ClusterTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('ClusterTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(10)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 11   def test_scale(self):
      20 LOAD_CONST(test_scale)  22 MAKE_FUNCTION  24 STORE_NAME(test_scale)  26 LOAD_CONST(())
      28 STORE_NAME(__static_attributes__)  30 LOAD_FAST_BORROW(__classdict__)  32 STORE_NAME(__classdictcell__)
      34 LOAD_CONST(None)  36 RETURN_VALUE
```

#### `ClusterTest.test_scale`

```text
 11   def test_scale(self):
      0 RESUME(0)
 12   with ExitStack() as stack:
      2 LOAD_GLOBAL(ExitStack + NULL)  12 CALL(0)  20 COPY(1)  22 LOAD_SPECIAL(__exit__)
      24 SWAP(2)  26 SWAP(3)  28 LOAD_SPECIAL(__enter__)  30 CALL(0)  38 STORE_FAST(stack)
 13   py = [sys.executable, "-m"]
      40 LOAD_GLOBAL(sys)  50 LOAD_ATTR(executable)  70 LOAD_CONST('-m')  72 BUILD_LIST(2)
      74 STORE_FAST(py)
 14   db = ["--db", stack.enter_context(tempfile.TemporaryDirectory()) + "/state.db"]
      76 LOAD_CONST('--db')  78 LOAD_FAST_BORROW(stack)  80 LOAD_ATTR(enter_context + NULL|self)
      100 LOAD_GLOBAL(tempfile)  110 LOAD_ATTR(TemporaryDirectory)  130 PUSH_NULL
      132 CALL(0)  140 CALL(1)  148 LOAD_CONST('/state.db')  150 BINARY_OP(+)  162 BUILD_LIST(2)
      164 STORE_FAST(db)
 15   cli = py + ["minikube_py.cli"] + db
      166 LOAD_FAST_BORROW(py)  168 LOAD_CONST('minikube_py.cli')  170 BUILD_LIST(1)
      172 BINARY_OP(+)  184 LOAD_FAST_BORROW(db)  186 BINARY_OP(+)  198 STORE_FAST(cli)
 16   subprocess.check_output(cli + ["apply", "demo.json"])
      200 LOAD_GLOBAL(subprocess)  210 LOAD_ATTR(check_output)  230 PUSH_NULL  232 LOAD_FAST_BORROW(cli)
      234 LOAD_CONST('apply')  236 LOAD_CONST('demo.json')  238 BUILD_LIST(2)  240 BINARY_OP(+)
      252 CALL(1)  260 POP_TOP
 17   agent = stack.enter_context(subprocess.Popen(py + ["minikube_py.agent.run"] + db))
      262 LOAD_FAST_BORROW(stack)  264 LOAD_ATTR(enter_context + NULL|self)  284 LOAD_GLOBAL(subprocess)
      294 LOAD_ATTR(Popen)  314 PUSH_NULL  316 LOAD_FAST_BORROW(py)  318 LOAD_CONST('minikube_py.agent.run')
      320 BUILD_LIST(1)  322 BINARY_OP(+)  334 LOAD_FAST_BORROW(db)  336 BINARY_OP(+)
      348 CALL(1)  356 CALL(1)  364 STORE_FAST(agent)
 18   stack.callback(agent.terminate)
      366 LOAD_FAST_BORROW(stack)  368 LOAD_ATTR(callback + NULL|self)  388 LOAD_FAST_BORROW(agent)
      390 LOAD_ATTR(terminate)  410 CALL(1)  418 POP_TOP
 19   args = py + ["minikube_py.proxy.run", "demo", "--port", "0"] + db
      420 LOAD_FAST_BORROW(py)  422 BUILD_LIST(0)  424 LOAD_CONST(('minikube_py.proxy.run', 'demo', '--port', '0'))
      426 LIST_EXTEND(1)  428 BINARY_OP(+)  440 LOAD_FAST_BORROW(db)  442 BINARY_OP(+)
      454 STORE_FAST(args)
 20   proxy = stack.enter_context(subprocess.Popen(args, stdout=subprocess.PIPE))
      456 LOAD_FAST_BORROW(stack)  458 LOAD_ATTR(enter_context + NULL|self)  478 LOAD_GLOBAL(subprocess)
      488 LOAD_ATTR(Popen)  508 PUSH_NULL  510 LOAD_FAST_BORROW(args)  512 LOAD_GLOBAL(subprocess)
      522 LOAD_ATTR(PIPE)  542 LOAD_CONST(('stdout',))  544 CALL_KW(2)  552 CALL(1)
      560 STORE_FAST(proxy)
 21   stack.callback(proxy.terminate)
      562 LOAD_FAST_BORROW(stack)  564 LOAD_ATTR(callback + NULL|self)  584 LOAD_FAST_BORROW(proxy)
      586 LOAD_ATTR(terminate)  606 CALL(1)  614 POP_TOP
 22   port = int(proxy.stdout.readline())
      616 LOAD_GLOBAL(int + NULL)  626 LOAD_FAST_BORROW(proxy)  628 LOAD_ATTR(stdout)
      648 LOAD_ATTR(readline + NULL|self)  668 CALL(0)  676 CALL(1)  684 STORE_FAST(port)
 23   for count in (3, 1, 0):
      686 LOAD_CONST((3, 1, 0))  688 GET_ITER
 23   for count in (3, 1, 0):
      690 EXTENDED_ARG(1)  692 FOR_ITER(to 1696)  696 STORE_FAST(count)
 24   subprocess.check_output(cli + ["scale", "demo", str(count)])
      698 LOAD_GLOBAL(subprocess)  708 LOAD_ATTR(check_output)  728 PUSH_NULL  730 LOAD_FAST_BORROW(cli)
      732 LOAD_CONST('scale')  734 LOAD_CONST('demo')  736 LOAD_GLOBAL(str + NULL)
      746 LOAD_FAST_BORROW(count)  748 CALL(1)  756 BUILD_LIST(3)  758 BINARY_OP(+)
      770 CALL(1)  778 POP_TOP
 25   for _ in range(30):
      780 LOAD_GLOBAL(range + NULL)  790 LOAD_SMALL_INT(30)  792 CALL(1)  800 GET_ITER
 25   for _ in range(30):
      802 FOR_ITER(to 1138)  806 STORE_FAST(_)
 26   time.sleep(0.1)
      808 LOAD_GLOBAL(time)  818 LOAD_ATTR(sleep)  838 PUSH_NULL  840 LOAD_CONST(0.1)
      842 CALL(1)  850 POP_TOP
 27   rows = json.loads(subprocess.check_output(cli + ["status"]))["inventory"]
      852 LOAD_GLOBAL(json)  862 LOAD_ATTR(loads)  882 PUSH_NULL  884 LOAD_GLOBAL(subprocess)
      894 LOAD_ATTR(check_output)  914 PUSH_NULL  916 LOAD_FAST_BORROW(cli)  918 LOAD_CONST('status')
      920 BUILD_LIST(1)  922 BINARY_OP(+)  934 CALL(1)  942 CALL(1)  950 LOAD_CONST('inventory')
      952 BINARY_OP([])  964 STORE_FAST(rows)
 28   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      966 LOAD_FAST_BORROW(rows)  968 POP_JUMP_IF_NOT_NONE(to 978)  972 NOT_TAKEN
      974 JUMP_BACKWARD(to 802)
 28   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      978 LOAD_GLOBAL(len + NULL)  988 LOAD_FAST_BORROW(rows)  990 CALL(1)  998 LOAD_FAST_BORROW(count)
      1000 COMPARE_OP(bool(==))  1004 POP_JUMP_IF_TRUE(to 1014)  1008 NOT_TAKEN  1010 JUMP_BACKWARD(to 802)
 28   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      1014 LOAD_GLOBAL(all)  1024 COPY(1)  1026 LOAD_COMMON_CONSTANT(<built-in function all>)
      1028 IS_OP(is)  1030 POP_JUMP_IF_FALSE(to 1090)  1034 NOT_TAKEN  1036 POP_TOP
      1038 LOAD_CONST(<genexpr>)  1040 MAKE_FUNCTION  1042 LOAD_FAST_BORROW(rows)
      1044 GET_ITER  1046 CALL(0)
 28   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      1054 FOR_ITER(to 1082)  1058 TO_BOOL  1066 POP_JUMP_IF_FALSE(to 1076)  1070 NOT_TAKEN
      1072 JUMP_BACKWARD(to 1054)
 28   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      1076 POP_ITER  1078 LOAD_CONST(False)  1080 JUMP_FORWARD(to 1116)
 28   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      1082 END_FOR  1084 POP_ITER  1086 LOAD_CONST(True)  1088 JUMP_FORWARD(to 1116)
 28   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      1090 PUSH_NULL  1092 LOAD_CONST(<genexpr>)  1094 MAKE_FUNCTION  1096 LOAD_FAST_BORROW(rows)
      1098 GET_ITER  1100 CALL(0)  1108 CALL(1)
 28   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      1116 TO_BOOL  1124 POP_JUMP_IF_TRUE(to 1134)  1128 NOT_TAKEN  1130 JUMP_BACKWARD(to 802)
 29   break
      1134 POP_TOP  1136 JUMP_FORWARD(to 1176)
 25   for _ in range(30):
      1138 END_FOR  1140 POP_ITER
 31   self.fail("inventory failed to converge")
      1142 LOAD_FAST_BORROW(self)  1144 LOAD_ATTR(fail + NULL|self)  1164 LOAD_CONST('inventory failed to converge')
      1166 CALL(1)  1174 POP_TOP
 32   time.sleep(0.25)
      1176 LOAD_GLOBAL(time)  1186 LOAD_ATTR(sleep)  1206 PUSH_NULL  1208 LOAD_CONST(0.25)
      1210 CALL(1)  1218 POP_TOP
 33   seen = set()
      1220 LOAD_GLOBAL(set + NULL)  1230 CALL(0)  1238 STORE_FAST(seen)
 34   for _ in range(6):
      1240 LOAD_GLOBAL(range + NULL)  1250 LOAD_SMALL_INT(6)  1252 CALL(1)  1260 GET_ITER
 34   for _ in range(6):
      1262 FOR_ITER(to 1606)  1266 STORE_FAST(_)
 35   client = HTTPConnection("127.0.0.1", port, timeout=2)
      1268 LOAD_GLOBAL(HTTPConnection + NULL)  1278 LOAD_CONST('127.0.0.1')  1280 LOAD_FAST_BORROW(port)
      1282 LOAD_SMALL_INT(2)  1284 LOAD_CONST(('timeout',))  1286 CALL_KW(3)  1294 STORE_FAST(client)
 36   client.request("GET", "/")
      1296 LOAD_FAST_BORROW(client)  1298 LOAD_ATTR(request + NULL|self)  1318 LOAD_CONST('GET')
      1320 LOAD_CONST('/')  1322 CALL(2)  1330 POP_TOP
 37   with client.getresponse() as reply:
      1332 LOAD_FAST_BORROW(client)  1334 LOAD_ATTR(getresponse + NULL|self)  1354 CALL(0)
      1362 COPY(1)  1364 LOAD_SPECIAL(__exit__)  1366 SWAP(2)  1368 SWAP(3)  1370 LOAD_SPECIAL(__enter__)
      1372 CALL(0)  1380 STORE_FAST(reply)
 38   self.assertEqual(reply.status, 200 if count else 503)
      1382 LOAD_FAST(self)  1384 LOAD_ATTR(assertEqual + NULL|self)  1404 LOAD_FAST_BORROW(reply)
      1406 LOAD_ATTR(status)  1426 LOAD_FAST_BORROW(count)  1428 TO_BOOL  1436 POP_JUMP_IF_FALSE(to 1446)
      1440 NOT_TAKEN  1442 LOAD_SMALL_INT(200)  1444 JUMP_FORWARD(to 1448)
 38   self.assertEqual(reply.status, 200 if count else 503)
      1446 LOAD_CONST(503)
 38   self.assertEqual(reply.status, 200 if count else 503)
      1448 CALL(2)  1456 POP_TOP
 39   if count:
      1458 LOAD_FAST_BORROW(count)  1460 TO_BOOL  1468 POP_JUMP_IF_FALSE(to 1554)
      1472 NOT_TAKEN
 40   seen.add(int(reply.read()))
      1474 LOAD_FAST_BORROW(seen)  1476 LOAD_ATTR(add + NULL|self)  1496 LOAD_GLOBAL(int + NULL)
      1506 LOAD_FAST_BORROW(reply)  1508 LOAD_ATTR(read + NULL|self)  1528 CALL(0)
      1536 CALL(1)  1544 CALL(1)  1552 POP_TOP
 37   with client.getresponse() as reply:
      1554 LOAD_CONST(None)  1556 LOAD_CONST(None)  1558 LOAD_CONST(None)  1560 CALL(3)
      1568 POP_TOP
 41   client.close()
      1570 LOAD_FAST_BORROW(client)  1572 LOAD_ATTR(close + NULL|self)  1592 CALL(0)
      1600 POP_TOP  1602 JUMP_BACKWARD(to 1262)
 34   for _ in range(6):
      1606 END_FOR  1608 POP_ITER
 42   self.assertEqual(seen, {row["pid"] for row in rows})
      1610 LOAD_FAST(self)  1612 LOAD_ATTR(assertEqual + NULL|self)  1632 LOAD_FAST(seen)
      1634 LOAD_FAST_CHECK(rows)  1636 GET_ITER  1638 LOAD_FAST_AND_CLEAR(row)  1640 SWAP(2)
      1642 BUILD_SET(0)  1644 SWAP(2)
 42   self.assertEqual(seen, {row["pid"] for row in rows})
      1646 FOR_ITER(to 1672)  1650 STORE_FAST_LOAD_FAST(row, row)  1652 LOAD_CONST('pid')
      1654 BINARY_OP([])  1666 SET_ADD(2)  1668 JUMP_BACKWARD(to 1646)
 42   self.assertEqual(seen, {row["pid"] for row in rows})
      1672 END_FOR  1674 POP_ITER  1676 SWAP(2)  1678 STORE_FAST(row)  1680 CALL(2)  1688 POP_TOP
      1690 EXTENDED_ARG(1)  1692 JUMP_BACKWARD(to 690)
 23   for count in (3, 1, 0):
      1696 END_FOR  1698 POP_ITER
 12   with ExitStack() as stack:
      1700 LOAD_CONST(None)  1702 LOAD_CONST(None)  1704 LOAD_CONST(None)  1706 CALL(3)
      1714 POP_TOP  1716 LOAD_CONST(None)  1718 RETURN_VALUE
 37   with client.getresponse() as reply:
      1720 PUSH_EXC_INFO  1722 WITH_EXCEPT_START  1724 TO_BOOL  1732 POP_JUMP_IF_TRUE(to 1740)
      1736 NOT_TAKEN  1738 RERAISE(2)
 37   with client.getresponse() as reply:
      1740 POP_TOP  1742 POP_EXCEPT  1744 POP_TOP  1746 POP_TOP  1748 POP_TOP  1750 JUMP_BACKWARD_NO_INTERRUPT(to 1570)
  -   (compiler-generated)
      1752 COPY(3)  1754 POP_EXCEPT  1756 RERAISE(1)  1758 SWAP(2)  1760 POP_TOP
 42   self.assertEqual(seen, {row["pid"] for row in rows})
      1762 SWAP(2)  1764 STORE_FAST(row)  1766 RERAISE(0)
 12   with ExitStack() as stack:
      1768 PUSH_EXC_INFO  1770 WITH_EXCEPT_START  1772 TO_BOOL  1780 POP_JUMP_IF_TRUE(to 1788)
      1784 NOT_TAKEN  1786 RERAISE(2)
 12   with ExitStack() as stack:
      1788 POP_TOP  1790 POP_EXCEPT  1792 POP_TOP  1794 POP_TOP  1796 POP_TOP  1798 LOAD_CONST(None)
      1800 RETURN_VALUE
  -   (compiler-generated)
      1802 COPY(3)  1804 POP_EXCEPT  1806 RERAISE(1)
```

#### `ClusterTest.test_scale.<locals>.<genexpr>`

```text
 28   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 28   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      8 FOR_ITER(to 38)  12 STORE_FAST_LOAD_FAST(r, r)  14 LOAD_CONST('ready')  16 BINARY_OP([])
      28 YIELD_VALUE(0)  30 RESUME(5)  32 POP_TOP  34 JUMP_BACKWARD(to 8)
 28   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      38 END_FOR  40 POP_ITER  42 LOAD_CONST(None)  44 RETURN_VALUE
  -   (compiler-generated)
      46 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  48 RERAISE(1)
```
