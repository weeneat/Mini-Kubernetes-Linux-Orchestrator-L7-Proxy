# 028 — Wait for proxy withdrawal before stopping a replica

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `6c9f2f8`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/028-perf-drain.md`.

- `minikube_py/cli.py` at blob `c4c6082f4d0cd983bc3539adceaecd165c1ad7cc`
- `minikube_py/proxy/run.py` at blob `776c6499f02cab111318018cddb3c0f453db6d0c`
- `minikube_py/agent/node.py` at blob `a47dd7b9386a0201b2da46c27c89d5aff74b4528`
- `minikube_py/agent/run.py` at blob `2e54d73650dc689bb9e8a69b46fa497e7d64a66a`
- `test_drain.py` at blob `1bc70de93ec0dde81379466f2d4fabecb2d2fffc`

`python3 -m unittest -v test_cluster test_proxy test_drain` passed eight checks. A three-port SQLite acknowledgement averaged 262 µs.

One timing iteration opens SQLite, serializes three ports, replaces the
row, commits and closes. Filesystem and journal waits are included. Port
storage scales with selected and active endpoints. Drain latency also
depends on refresh intervals and any in-flight body. The simulated
drain test checks ordering independently of this write measurement.

[Step-by-step explanation](028-explain-drain.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 1,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 1000 -s 'from tempfile import TemporaryDirectory; from minikube_py.cli import connect; from minikube_py.proxy.run import acknowledge; tmp=TemporaryDirectory(); path=tmp.name+"/db"; db=connect(path)' 'acknowledge(path,"api",1.0,[8001,8002,8003])'
```

Batch times in ns were 257815404, 264576324, 250248219, 258830099, 266747324, 255864955, 288626798, 265468033, 251085533.

- Mean = 2,359,262,689 / 9,000 = **262,140.30 ns/op**.
- Idealized local target = fastest batch / 1,000 = **250,248.22 ns/op**.
  Gap = 11,892.08 ns/op or 4.75%.
- Practical target = third fastest batch / 1,000 = **255,864.95 ns/op**.
  Gap = 6,275.34 ns/op or 2.45%.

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
 17   def specs(db):
      68 LOAD_CONST(specs)  70 MAKE_FUNCTION  72 STORE_NAME(specs)
 20   def update(db, args):
      74 LOAD_CONST(update)  76 MAKE_FUNCTION  78 STORE_NAME(update)
 32   def status(db):
      80 LOAD_CONST(status)  82 MAKE_FUNCTION  84 STORE_NAME(status)
 38   def main():
      86 LOAD_CONST(main)  88 MAKE_FUNCTION  90 STORE_NAME(main)
 57   if __name__ == "__main__":
      92 LOAD_NAME(__name__)  94 LOAD_CONST('__main__')  96 COMPARE_OP(bool(==))  100 POP_JUMP_IF_FALSE(to 124)
      104 NOT_TAKEN
 58   main()
      106 LOAD_NAME(main)  108 PUSH_NULL  110 CALL(0)  118 POP_TOP  120 LOAD_CONST(None)
      122 RETURN_VALUE
 57   if __name__ == "__main__":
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
 34   return dict(desired=specs(db), updated=row[0] if row else None,
      64 LOAD_GLOBAL(dict + NULL)  74 LOAD_GLOBAL(specs + NULL)  84 LOAD_FAST_BORROW(db)
      86 CALL(1)  94 LOAD_FAST_BORROW(row)  96 TO_BOOL  104 POP_JUMP_IF_FALSE(to 128)
      108 NOT_TAKEN  110 LOAD_FAST_BORROW(row)  112 LOAD_SMALL_INT(0)  114 BINARY_OP([])
      126 JUMP_FORWARD(to 130)
 34   return dict(desired=specs(db), updated=row[0] if row else None,
      128 LOAD_CONST(None)
 35   inventory=json.loads(row[1]) if row else None)
      130 LOAD_FAST_BORROW(row)  132 TO_BOOL  140 POP_JUMP_IF_FALSE(to 214)  144 NOT_TAKEN
      146 LOAD_GLOBAL(json)  156 LOAD_ATTR(loads)  176 PUSH_NULL  178 LOAD_FAST_BORROW(row)
      180 LOAD_SMALL_INT(1)  182 BINARY_OP([])  194 CALL(1)
 34   return dict(desired=specs(db), updated=row[0] if row else None,
      202 LOAD_CONST(('desired', 'updated', 'inventory'))  204 CALL_KW(3)  212 RETURN_VALUE
 35   inventory=json.loads(row[1]) if row else None)
      214 LOAD_CONST(None)
 34   return dict(desired=specs(db), updated=row[0] if row else None,
      216 LOAD_CONST(('desired', 'updated', 'inventory'))  218 CALL_KW(3)  226 RETURN_VALUE
```

#### `main`

```text
 38   def main():
      0 RESUME(0)
 39   parser = argparse.ArgumentParser()
      2 LOAD_GLOBAL(argparse)  12 LOAD_ATTR(ArgumentParser)  32 PUSH_NULL  34 CALL(0)
      42 STORE_FAST(parser)
 40   parser.add_argument("--db", default="cluster.db")
      44 LOAD_FAST_BORROW(parser)  46 LOAD_ATTR(add_argument + NULL|self)  66 LOAD_CONST('--db')
      68 LOAD_CONST('cluster.db')  70 LOAD_CONST(('default',))  72 CALL_KW(2)  80 POP_TOP
 41   actions = parser.add_subparsers(dest="action", required=True)
      82 LOAD_FAST_BORROW(parser)  84 LOAD_ATTR(add_subparsers + NULL|self)  104 LOAD_CONST('action')
      106 LOAD_CONST(True)  108 LOAD_CONST(('dest', 'required'))  110 CALL_KW(2)  118 STORE_FAST(actions)
 42   actions.add_parser("apply").add_argument("file", type=Path)
      120 LOAD_FAST_BORROW(actions)  122 LOAD_ATTR(add_parser + NULL|self)  142 LOAD_CONST('apply')
      144 CALL(1)  152 LOAD_ATTR(add_argument + NULL|self)  172 LOAD_CONST('file')
      174 LOAD_GLOBAL(Path)  184 LOAD_CONST(('type',))  186 CALL_KW(2)  194 POP_TOP
 43   scale = actions.add_parser("scale")
      196 LOAD_FAST_BORROW(actions)  198 LOAD_ATTR(add_parser + NULL|self)  218 LOAD_CONST('scale')
      220 CALL(1)  228 STORE_FAST(scale)
 44   scale.add_argument("name")
      230 LOAD_FAST_BORROW(scale)  232 LOAD_ATTR(add_argument + NULL|self)  252 LOAD_CONST('name')
      254 CALL(1)  262 POP_TOP
 45   scale.add_argument("count", type=int)
      264 LOAD_FAST_BORROW(scale)  266 LOAD_ATTR(add_argument + NULL|self)  286 LOAD_CONST('count')
      288 LOAD_GLOBAL(int)  298 LOAD_CONST(('type',))  300 CALL_KW(2)  308 POP_TOP
 46   actions.add_parser("status")
      310 LOAD_FAST_BORROW(actions)  312 LOAD_ATTR(add_parser + NULL|self)  332 LOAD_CONST('status')
      334 CALL(1)  342 POP_TOP
 47   args = parser.parse_args()
      344 LOAD_FAST_BORROW(parser)  346 LOAD_ATTR(parse_args + NULL|self)  366 CALL(0)
      374 STORE_FAST(args)
 48   with closing(connect(args.db)) as db:
      376 LOAD_GLOBAL(closing + NULL)  386 LOAD_GLOBAL(connect + NULL)  396 LOAD_FAST_BORROW(args)
      398 LOAD_ATTR(db)  418 CALL(1)  426 CALL(1)  434 COPY(1)  436 LOAD_SPECIAL(__exit__)
      438 SWAP(2)  440 SWAP(3)  442 LOAD_SPECIAL(__enter__)  444 CALL(0)  452 STORE_FAST(db)
 49   try:
      454 NOP
 50   if args.action != "status":
      456 LOAD_FAST_BORROW(args)  458 LOAD_ATTR(action)  478 LOAD_CONST('status')
      480 COMPARE_OP(bool(!=))  484 POP_JUMP_IF_FALSE(to 512)  488 NOT_TAKEN
 51   update(db, args)
      490 LOAD_GLOBAL(update + NULL)  500 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, args)
      502 CALL(2)  510 POP_TOP
 52   print(json.dumps(status(db), indent=2, sort_keys=True))
      512 LOAD_GLOBAL(print + NULL)  522 LOAD_GLOBAL(json)  532 LOAD_ATTR(dumps)  552 PUSH_NULL
      554 LOAD_GLOBAL(status + NULL)  564 LOAD_FAST_BORROW(db)  566 CALL(1)  574 LOAD_SMALL_INT(2)
      576 LOAD_CONST(True)  578 LOAD_CONST(('indent', 'sort_keys'))  580 CALL_KW(3)
      588 CALL(1)  596 POP_TOP
 48   with closing(connect(args.db)) as db:
      598 LOAD_CONST(None)  600 LOAD_CONST(None)  602 LOAD_CONST(None)  604 CALL(3)
      612 POP_TOP  614 LOAD_CONST(None)  616 RETURN_VALUE
  -   (compiler-generated)
      618 PUSH_EXC_INFO
 53   except (ValueError, KeyError, OSError) as error:
      620 LOAD_GLOBAL(ValueError)  630 LOAD_GLOBAL(KeyError)  640 LOAD_GLOBAL(OSError)
      650 BUILD_TUPLE(3)  652 CHECK_EXC_MATCH  654 POP_JUMP_IF_FALSE(to 732)  658 NOT_TAKEN
      660 STORE_FAST(error)
 54   parser.error(str(error))
      662 LOAD_FAST(parser)  664 LOAD_ATTR(error + NULL|self)  684 LOAD_GLOBAL(str + NULL)
      694 LOAD_FAST(error)  696 CALL(1)  704 CALL(1)  712 POP_TOP  714 POP_EXCEPT  716 LOAD_CONST(None)
      718 STORE_FAST(error)  720 DELETE_FAST(error)  722 JUMP_BACKWARD_NO_INTERRUPT(to 598)
  -   (compiler-generated)
      724 LOAD_CONST(None)  726 STORE_FAST(error)  728 DELETE_FAST(error)  730 RERAISE(1)
 53   except (ValueError, KeyError, OSError) as error:
      732 RERAISE(0)
  -   (compiler-generated)
      734 COPY(3)  736 POP_EXCEPT  738 RERAISE(1)
 48   with closing(connect(args.db)) as db:
      740 PUSH_EXC_INFO  742 WITH_EXCEPT_START  744 TO_BOOL  752 POP_JUMP_IF_TRUE(to 760)
      756 NOT_TAKEN  758 RERAISE(2)
 48   with closing(connect(args.db)) as db:
      760 POP_TOP  762 POP_EXCEPT  764 POP_TOP  766 POP_TOP  768 POP_TOP  770 LOAD_CONST(None)
      772 RETURN_VALUE
  -   (compiler-generated)
      774 COPY(3)  776 POP_EXCEPT  778 RERAISE(1)
```

### `minikube_py/proxy/run.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import argparse
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(argparse)  8 STORE_NAME(argparse)
  2   import asyncio
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(asyncio)  16 STORE_NAME(asyncio)
  3   import json
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(json)  24 STORE_NAME(json)
  4   import sqlite3
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(sqlite3)  32 STORE_NAME(sqlite3)
  5   import time
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(time)  40 STORE_NAME(time)
  6   from contextlib import closing
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(('closing',))  46 IMPORT_NAME(contextlib)
      48 IMPORT_FROM(closing)  50 STORE_NAME(closing)  52 POP_TOP
  7   from minikube_py.proxy.routing import Routes
      54 LOAD_SMALL_INT(0)  56 LOAD_CONST(('Routes',))  58 IMPORT_NAME(minikube_py.proxy.routing)
      60 IMPORT_FROM(Routes)  62 STORE_NAME(Routes)  64 POP_TOP
  9   from minikube_py.proxy.server import listen
      66 LOAD_SMALL_INT(0)  68 LOAD_CONST(('listen',))  70 IMPORT_NAME(minikube_py.proxy.server)
      72 IMPORT_FROM(listen)  74 STORE_NAME(listen)  76 POP_TOP
 12   def ready(path, name):
      78 LOAD_CONST(ready)  80 MAKE_FUNCTION  82 STORE_NAME(ready)
 23   def acknowledge(path, name, seen, ports):
      84 LOAD_CONST(acknowledge)  86 MAKE_FUNCTION  88 STORE_NAME(acknowledge)
 31   async def serve(args):
      90 LOAD_CONST(serve)  92 MAKE_FUNCTION  94 STORE_NAME(serve)
 43   if __name__ == "__main__":
      96 LOAD_NAME(__name__)  98 LOAD_CONST('__main__')  100 COMPARE_OP(bool(==))
      104 POP_JUMP_IF_FALSE(to 496)  108 NOT_TAKEN
 44   parser = argparse.ArgumentParser()
      110 LOAD_NAME(argparse)  112 LOAD_ATTR(ArgumentParser)  132 PUSH_NULL  134 CALL(0)
      142 STORE_NAME(parser)
 45   parser.add_argument("service")
      144 LOAD_NAME(parser)  146 LOAD_ATTR(add_argument + NULL|self)  166 LOAD_CONST('service')
      168 CALL(1)  176 POP_TOP
 46   parser.add_argument("--db", default="cluster.db")
      178 LOAD_NAME(parser)  180 LOAD_ATTR(add_argument + NULL|self)  200 LOAD_CONST('--db')
      202 LOAD_CONST('cluster.db')  204 LOAD_CONST(('default',))  206 CALL_KW(2)  214 POP_TOP
 47   parser.add_argument("--rate", type=int, default=0, help="requests per second per IP")
      216 LOAD_NAME(parser)  218 LOAD_ATTR(add_argument + NULL|self)  238 LOAD_CONST('--rate')
      240 LOAD_NAME(int)  242 LOAD_SMALL_INT(0)  244 LOAD_CONST('requests per second per IP')
      246 LOAD_CONST(('type', 'default', 'help'))  248 CALL_KW(4)  256 POP_TOP
 48   parser.add_argument("--policy", choices=["round", "sticky", "least"], default="round")
      258 LOAD_NAME(parser)  260 LOAD_ATTR(add_argument + NULL|self)  280 LOAD_CONST('--policy')
      282 BUILD_LIST(0)  284 LOAD_CONST(('round', 'sticky', 'least'))  286 LIST_EXTEND(1)
      288 LOAD_CONST('round')  290 LOAD_CONST(('choices', 'default'))  292 CALL_KW(3)
      300 POP_TOP
 49   parser.add_argument("--port", type=int, default=8080)
      302 LOAD_NAME(parser)  304 LOAD_ATTR(add_argument + NULL|self)  324 LOAD_CONST('--port')
      326 LOAD_NAME(int)  328 LOAD_CONST(8080)  330 LOAD_CONST(('type', 'default'))
      332 CALL_KW(3)  340 POP_TOP
 50   args = parser.parse_args()
      342 LOAD_NAME(parser)  344 LOAD_ATTR(parse_args + NULL|self)  364 CALL(0)  372 STORE_NAME(args)
 51   if args.rate < 0:
      374 LOAD_NAME(args)  376 LOAD_ATTR(rate)  396 LOAD_SMALL_INT(0)  398 COMPARE_OP(bool(<))
      402 POP_JUMP_IF_FALSE(to 442)  406 NOT_TAKEN
 52   parser.error("negative rate")
      408 LOAD_NAME(parser)  410 LOAD_ATTR(error + NULL|self)  430 LOAD_CONST('negative rate')
      432 CALL(1)  440 POP_TOP
 53   try:
      442 NOP
 54   asyncio.run(serve(args))
      444 LOAD_NAME(asyncio)  446 LOAD_ATTR(run)  466 PUSH_NULL  468 LOAD_NAME(serve)
      470 PUSH_NULL  472 LOAD_NAME(args)  474 CALL(1)  482 CALL(1)  490 POP_TOP  492 LOAD_CONST(None)
      494 RETURN_VALUE
 43   if __name__ == "__main__":
      496 LOAD_CONST(None)  498 RETURN_VALUE
  -   (compiler-generated)
      500 PUSH_EXC_INFO
 55   except KeyboardInterrupt:
      502 LOAD_NAME(KeyboardInterrupt)  504 CHECK_EXC_MATCH  506 POP_JUMP_IF_FALSE(to 520)
      510 NOT_TAKEN  512 POP_TOP
 56   pass
      514 POP_EXCEPT  516 LOAD_CONST(None)  518 RETURN_VALUE
 55   except KeyboardInterrupt:
      520 RERAISE(0)
  -   (compiler-generated)
      522 COPY(3)  524 POP_EXCEPT  526 RERAISE(1)
```

#### `ready`

```text
 12   def ready(path, name):
      0 RESUME(0)
 13   try:
      2 NOP
 14   with closing(sqlite3.connect(path, timeout=0.2)) as db:
      4 LOAD_GLOBAL(closing + NULL)  14 LOAD_GLOBAL(sqlite3)  24 LOAD_ATTR(connect)
      44 PUSH_NULL  46 LOAD_FAST_BORROW(path)  48 LOAD_CONST(0.2)  50 LOAD_CONST(('timeout',))
      52 CALL_KW(2)  60 CALL(1)  68 COPY(1)  70 LOAD_SPECIAL(__exit__)  72 SWAP(2)  74 SWAP(3)
      76 LOAD_SPECIAL(__enter__)  78 CALL(0)  86 STORE_FAST(db)
 15   row = db.execute("SELECT updated,data FROM inventory WHERE id=1").fetchone()
      88 LOAD_FAST_BORROW(db)  90 LOAD_ATTR(execute + NULL|self)  110 LOAD_CONST('SELECT updated,data FROM inventory WHERE id=1')
      112 CALL(1)  120 LOAD_ATTR(fetchone + NULL|self)  140 CALL(0)  148 STORE_FAST(row)
 14   with closing(sqlite3.connect(path, timeout=0.2)) as db:
      150 LOAD_CONST(None)  152 LOAD_CONST(None)  154 LOAD_CONST(None)  156 CALL(3)
      164 POP_TOP
 18   if not row or not 0 <= time.time() - row[0] < 3:
      166 LOAD_FAST_CHECK(row)  168 TO_BOOL  176 POP_JUMP_IF_FALSE(to 286)  180 NOT_TAKEN
      182 LOAD_SMALL_INT(0)  184 LOAD_GLOBAL(time)  194 LOAD_ATTR(time)  214 PUSH_NULL
      216 CALL(0)  224 LOAD_FAST(row)  226 LOAD_SMALL_INT(0)  228 BINARY_OP([])  240 BINARY_OP(-)
      252 SWAP(2)  254 COPY(2)  256 COMPARE_OP(bool(<=))  260 POP_JUMP_IF_FALSE(to 284)
      264 NOT_TAKEN  266 LOAD_SMALL_INT(3)  268 COMPARE_OP(bool(<))  272 POP_JUMP_IF_TRUE(to 290)
      276 NOT_TAKEN  278 NOP
 19   return []
      280 BUILD_LIST(0)  282 RETURN_VALUE
 18   if not row or not 0 <= time.time() - row[0] < 3:
      284 POP_TOP
 19   return []
      286 BUILD_LIST(0)  288 RETURN_VALUE
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      290 LOAD_GLOBAL(json)  300 LOAD_ATTR(loads)  320 PUSH_NULL  322 LOAD_FAST(row)
      324 LOAD_SMALL_INT(1)  326 BINARY_OP([])  338 CALL(1)  346 GET_ITER  348 LOAD_FAST_AND_CLEAR(r)
      350 SWAP(2)  352 BUILD_LIST(0)  354 SWAP(2)
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      356 FOR_ITER(to 448)  360 STORE_FAST_LOAD_FAST(r, r)  362 LOAD_CONST('name')
      364 BINARY_OP([])  376 LOAD_FAST(name)  378 COMPARE_OP(bool(==))  382 POP_JUMP_IF_TRUE(to 392)
      386 NOT_TAKEN  388 JUMP_BACKWARD(to 356)
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      392 LOAD_FAST(r)  394 LOAD_CONST('ready')  396 BINARY_OP([])  408 TO_BOOL  416 POP_JUMP_IF_TRUE(to 426)
      420 NOT_TAKEN  422 JUMP_BACKWARD(to 356)
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      426 LOAD_FAST(r)  428 LOAD_CONST('port')  430 BINARY_OP([])  442 LIST_APPEND(2)
      444 JUMP_BACKWARD(to 356)
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      448 END_FOR  450 POP_ITER  452 SWAP(2)  454 STORE_FAST(r)  456 RETURN_VALUE
 14   with closing(sqlite3.connect(path, timeout=0.2)) as db:
      458 PUSH_EXC_INFO  460 WITH_EXCEPT_START  462 TO_BOOL  470 POP_JUMP_IF_TRUE(to 478)
      474 NOT_TAKEN  476 RERAISE(2)
 14   with closing(sqlite3.connect(path, timeout=0.2)) as db:
      478 POP_TOP  480 POP_EXCEPT  482 POP_TOP  484 POP_TOP  486 POP_TOP  488 JUMP_BACKWARD_NO_INTERRUPT(to 166)
  -   (compiler-generated)
      490 COPY(3)  492 POP_EXCEPT  494 RERAISE(1)  496 PUSH_EXC_INFO
 16   except sqlite3.OperationalError:
      498 LOAD_GLOBAL(sqlite3)  508 LOAD_ATTR(OperationalError)  528 CHECK_EXC_MATCH
      530 POP_JUMP_IF_FALSE(to 546)  534 NOT_TAKEN  536 POP_TOP
 17   return []
      538 BUILD_LIST(0)  540 SWAP(2)  542 POP_EXCEPT  544 RETURN_VALUE
 16   except sqlite3.OperationalError:
      546 RERAISE(0)
  -   (compiler-generated)
      548 COPY(3)  550 POP_EXCEPT  552 RERAISE(1)  554 SWAP(2)  556 POP_TOP
 20   return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]
      558 SWAP(2)  560 STORE_FAST(r)  562 RERAISE(0)
```

#### `acknowledge`

```text
 23   def acknowledge(path, name, seen, ports):
      0 RESUME(0)
 24   try:
      2 NOP
 25   with closing(sqlite3.connect(path, timeout=0.2)) as db, db:
      4 LOAD_GLOBAL(closing + NULL)  14 LOAD_GLOBAL(sqlite3)  24 LOAD_ATTR(connect)
      44 PUSH_NULL  46 LOAD_FAST_BORROW(path)  48 LOAD_CONST(0.2)  50 LOAD_CONST(('timeout',))
      52 CALL_KW(2)  60 CALL(1)  68 COPY(1)  70 LOAD_SPECIAL(__exit__)  72 SWAP(2)  74 SWAP(3)
      76 LOAD_SPECIAL(__enter__)  78 CALL(0)  86 STORE_FAST_LOAD_FAST(db, db)  88 COPY(1)
      90 LOAD_SPECIAL(__exit__)  92 SWAP(2)  94 SWAP(3)  96 LOAD_SPECIAL(__enter__)
      98 CALL(0)  106 POP_TOP
 26   db.execute("REPLACE INTO traffic VALUES (?,?,?)", (name, seen, json.dumps(ports)))
      108 LOAD_FAST_BORROW(db)  110 LOAD_ATTR(execute + NULL|self)  130 LOAD_CONST('REPLACE INTO traffic VALUES (?,?,?)')
      132 LOAD_FAST_BORROW_LOAD_FAST_BORROW(name, seen)  134 LOAD_GLOBAL(json)  144 LOAD_ATTR(dumps)
      164 PUSH_NULL  166 LOAD_FAST_BORROW(ports)  168 CALL(1)  176 BUILD_TUPLE(3)  178 CALL(2)
      186 POP_TOP
 25   with closing(sqlite3.connect(path, timeout=0.2)) as db, db:
      188 LOAD_CONST(None)  190 LOAD_CONST(None)  192 LOAD_CONST(None)  194 CALL(3)
      202 POP_TOP
 25   with closing(sqlite3.connect(path, timeout=0.2)) as db, db:
      204 LOAD_CONST(None)  206 LOAD_CONST(None)  208 LOAD_CONST(None)  210 CALL(3)
      218 POP_TOP  220 LOAD_CONST(None)  222 RETURN_VALUE  224 PUSH_EXC_INFO  226 WITH_EXCEPT_START
      228 TO_BOOL  236 POP_JUMP_IF_TRUE(to 244)  240 NOT_TAKEN  242 RERAISE(2)
 25   with closing(sqlite3.connect(path, timeout=0.2)) as db, db:
      244 POP_TOP  246 POP_EXCEPT  248 POP_TOP  250 POP_TOP  252 POP_TOP  254 JUMP_BACKWARD_NO_INTERRUPT(to 204)
  -   (compiler-generated)
      256 COPY(3)  258 POP_EXCEPT  260 RERAISE(1)
 25   with closing(sqlite3.connect(path, timeout=0.2)) as db, db:
      262 PUSH_EXC_INFO  264 WITH_EXCEPT_START  266 TO_BOOL  274 POP_JUMP_IF_TRUE(to 282)
      278 NOT_TAKEN  280 RERAISE(2)
 25   with closing(sqlite3.connect(path, timeout=0.2)) as db, db:
      282 POP_TOP  284 POP_EXCEPT  286 POP_TOP  288 POP_TOP  290 POP_TOP  292 LOAD_CONST(None)
      294 RETURN_VALUE
  -   (compiler-generated)
      296 COPY(3)  298 POP_EXCEPT  300 RERAISE(1)  302 PUSH_EXC_INFO
 27   except sqlite3.OperationalError:
      304 LOAD_GLOBAL(sqlite3)  314 LOAD_ATTR(OperationalError)  334 CHECK_EXC_MATCH
      336 POP_JUMP_IF_FALSE(to 350)  340 NOT_TAKEN  342 POP_TOP
 28   return  # Retry after the next membership refresh.
      344 POP_EXCEPT  346 LOAD_CONST(None)  348 RETURN_VALUE
 27   except sqlite3.OperationalError:
      350 RERAISE(0)
  -   (compiler-generated)
      352 COPY(3)  354 POP_EXCEPT  356 RERAISE(1)
```

#### `serve`

```text
 31   async def serve(args):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 32   routes = Routes(args.policy, args.rate)
      6 LOAD_GLOBAL(Routes + NULL)  16 LOAD_FAST_BORROW(args)  18 LOAD_ATTR(policy)
      38 LOAD_FAST_BORROW(args)  40 LOAD_ATTR(rate)  60 CALL(2)  68 STORE_FAST(routes)
 33   async with await listen(routes, args.port) as server:
      70 LOAD_GLOBAL(listen + NULL)  80 LOAD_FAST_BORROW_LOAD_FAST_BORROW(routes, args)
      82 LOAD_ATTR(port)  102 CALL(2)  110 GET_AWAITABLE(0)  112 LOAD_CONST(None)
 33   async with await listen(routes, args.port) as server:
      114 SEND(to 124)  118 YIELD_VALUE(1)  120 RESUME(3)  122 JUMP_BACKWARD_NO_INTERRUPT(to 114)
 33   async with await listen(routes, args.port) as server:
      124 END_SEND  126 COPY(1)  128 LOAD_SPECIAL(__aexit__)  130 SWAP(2)  132 SWAP(3)
      134 LOAD_SPECIAL(__aenter__)  136 CALL(0)  144 GET_AWAITABLE(1)  146 LOAD_CONST(None)
 33   async with await listen(routes, args.port) as server:
      148 SEND(to 158)  152 YIELD_VALUE(1)  154 RESUME(3)  156 JUMP_BACKWARD_NO_INTERRUPT(to 148)
 33   async with await listen(routes, args.port) as server:
      158 END_SEND  160 STORE_FAST(server)
 34   print(server.sockets[0].getsockname()[1], flush=True)
      162 LOAD_GLOBAL(print + NULL)  172 LOAD_FAST_BORROW(server)  174 LOAD_ATTR(sockets)
      194 LOAD_SMALL_INT(0)  196 BINARY_OP([])  208 LOAD_ATTR(getsockname + NULL|self)
      228 CALL(0)  236 LOAD_SMALL_INT(1)  238 BINARY_OP([])  250 LOAD_CONST(True)  252 LOAD_CONST(('flush',))
      254 CALL_KW(2)  262 POP_TOP
 35   while True:
      264 NOP
 36   seen = time.monotonic()
      266 LOAD_GLOBAL(time)  276 LOAD_ATTR(monotonic)  296 PUSH_NULL  298 CALL(0)  306 STORE_FAST(seen)
 37   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      308 LOAD_FAST(routes)  310 LOAD_ATTR(update + NULL|self)  330 LOAD_GLOBAL(asyncio)
      340 LOAD_ATTR(to_thread)  360 PUSH_NULL  362 LOAD_GLOBAL(ready)  372 LOAD_FAST_BORROW(args)
      374 LOAD_ATTR(db)  394 LOAD_FAST_BORROW(args)  396 LOAD_ATTR(service)  416 CALL(3)
      424 GET_AWAITABLE(0)  426 LOAD_CONST(None)
 37   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      428 SEND(to 438)  432 YIELD_VALUE(1)  434 RESUME(3)  436 JUMP_BACKWARD_NO_INTERRUPT(to 428)
 37   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      438 END_SEND  440 CALL(1)  448 POP_TOP
 38   held = list(set(routes.ports) | routes.active.keys())
      450 LOAD_GLOBAL(list + NULL)  460 LOAD_GLOBAL(set + NULL)  470 LOAD_FAST_BORROW(routes)
      472 LOAD_ATTR(ports)  492 CALL(1)  500 LOAD_FAST_BORROW(routes)  502 LOAD_ATTR(active)
      522 LOAD_ATTR(keys + NULL|self)  542 CALL(0)  550 BINARY_OP(|)  562 CALL(1)  570 STORE_FAST(held)
 39   await asyncio.to_thread(acknowledge, args.db, args.service, seen, held)
      572 LOAD_GLOBAL(asyncio)  582 LOAD_ATTR(to_thread)  602 PUSH_NULL  604 LOAD_GLOBAL(acknowledge)
      614 LOAD_FAST_BORROW(args)  616 LOAD_ATTR(db)  636 LOAD_FAST_BORROW(args)  638 LOAD_ATTR(service)
      658 LOAD_FAST_BORROW_LOAD_FAST_BORROW(seen, held)  660 CALL(5)  668 GET_AWAITABLE(0)
      670 LOAD_CONST(None)
 39   await asyncio.to_thread(acknowledge, args.db, args.service, seen, held)
      672 SEND(to 682)  676 YIELD_VALUE(1)  678 RESUME(3)  680 JUMP_BACKWARD_NO_INTERRUPT(to 672)
 39   await asyncio.to_thread(acknowledge, args.db, args.service, seen, held)
      682 END_SEND  684 POP_TOP
 40   await asyncio.sleep(0.1)
      686 LOAD_GLOBAL(asyncio)  696 LOAD_ATTR(sleep)  716 PUSH_NULL  718 LOAD_CONST(0.1)
      720 CALL(1)  728 GET_AWAITABLE(0)  730 LOAD_CONST(None)
 40   await asyncio.sleep(0.1)
      732 SEND(to 742)  736 YIELD_VALUE(1)  738 RESUME(3)  740 JUMP_BACKWARD_NO_INTERRUPT(to 732)
 40   await asyncio.sleep(0.1)
      742 END_SEND  744 POP_TOP  746 JUMP_BACKWARD(to 264)
 33   async with await listen(routes, args.port) as server:
      750 CLEANUP_THROW  752 EXTENDED_ARG(1)  754 JUMP_BACKWARD_NO_INTERRUPT(to 124)
      756 CLEANUP_THROW  758 EXTENDED_ARG(1)  760 JUMP_BACKWARD_NO_INTERRUPT(to 158)
 37   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      762 CLEANUP_THROW  764 JUMP_BACKWARD_NO_INTERRUPT(to 438)
 39   await asyncio.to_thread(acknowledge, args.db, args.service, seen, held)
      766 CLEANUP_THROW  768 JUMP_BACKWARD_NO_INTERRUPT(to 682)
 40   await asyncio.sleep(0.1)
      770 CLEANUP_THROW  772 JUMP_BACKWARD_NO_INTERRUPT(to 742)
 33   async with await listen(routes, args.port) as server:
      774 PUSH_EXC_INFO  776 WITH_EXCEPT_START  778 GET_AWAITABLE(2)  780 LOAD_CONST(None)
 33   async with await listen(routes, args.port) as server:
      782 SEND(to 794)  786 YIELD_VALUE(1)  788 RESUME(3)  790 JUMP_BACKWARD_NO_INTERRUPT(to 782)
      792 CLEANUP_THROW
 33   async with await listen(routes, args.port) as server:
      794 END_SEND  796 TO_BOOL  804 POP_JUMP_IF_TRUE(to 812)  808 NOT_TAKEN  810 RERAISE(2)
 33   async with await listen(routes, args.port) as server:
      812 POP_TOP  814 POP_EXCEPT  816 POP_TOP  818 POP_TOP  820 POP_TOP  822 LOAD_CONST(None)
      824 RETURN_VALUE
  -   (compiler-generated)
      826 COPY(3)  828 POP_EXCEPT  830 RERAISE(1)  832 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      834 RERAISE(1)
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
  9   def __init__(self, root=None):
      20 LOAD_CONST((None,))  22 LOAD_CONST(__init__)  24 MAKE_FUNCTION  26 SET_FUNCTION_ATTRIBUTE(defaults)
      28 STORE_NAME(__init__)
 15   def launch(self, spec, bucket):
      30 LOAD_CONST(launch)  32 MAKE_FUNCTION  34 STORE_NAME(launch)
 26   def reconcile(self, services, plan):
      36 LOAD_CONST(reconcile)  38 MAKE_FUNCTION  40 STORE_NAME(reconcile)
 47   def retire(self, name, worker):
      42 LOAD_CONST(retire)  44 MAKE_FUNCTION  46 STORE_NAME(retire)
 50   def drain(self, traffic):
      48 LOAD_CONST(drain)  50 MAKE_FUNCTION  52 STORE_NAME(drain)
 60   def close(self):
      54 LOAD_CONST(close)  56 MAKE_FUNCTION  58 STORE_NAME(close)  60 LOAD_CONST(('health', 'retiring', 'root', 'workers'))
      62 STORE_NAME(__static_attributes__)  64 LOAD_FAST_BORROW(__classdict__)  66 STORE_NAME(__classdictcell__)
      68 LOAD_CONST(None)  70 RETURN_VALUE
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
      42 BUILD_MAP(0)  44 LOAD_FAST_BORROW(self)  46 STORE_ATTR(retiring)  56 LOAD_CONST(None)
      58 RETURN_VALUE
```

#### `Agent.launch`

```text
 15   def launch(self, spec, bucket):
      0 RESUME(0)
 16   group = None
      2 LOAD_CONST(None)  4 STORE_FAST(group)
 17   if self.root:
      6 LOAD_FAST_BORROW(self)  8 LOAD_ATTR(root)  28 TO_BOOL  36 POP_JUMP_IF_FALSE(to 118)
      40 NOT_TAKEN
 18   group = create(self.root, spec["cpu_pct"], spec["mem_mb"], 32)
      42 LOAD_GLOBAL(create + NULL)  52 LOAD_FAST_BORROW(self)  54 LOAD_ATTR(root)
      74 LOAD_FAST_BORROW(spec)  76 LOAD_CONST('cpu_pct')  78 BINARY_OP([])  90 LOAD_FAST_BORROW(spec)
      92 LOAD_CONST('mem_mb')  94 BINARY_OP([])  106 LOAD_SMALL_INT(32)  108 CALL(4)
      116 STORE_FAST(group)
 19   try:
      118 NOP
 20   return Replica(spec, bucket, group)
      120 LOAD_GLOBAL(Replica + NULL)  130 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, bucket)
      132 LOAD_FAST_BORROW(group)  134 CALL(3)  142 RETURN_VALUE
  -   (compiler-generated)
      144 PUSH_EXC_INFO
 21   except OSError:
      146 LOAD_GLOBAL(OSError)  156 CHECK_EXC_MATCH  158 POP_JUMP_IF_FALSE(to 216)
      162 NOT_TAKEN  164 POP_TOP
 22   if group:
      166 LOAD_FAST(group)  168 TO_BOOL  176 POP_JUMP_IF_FALSE(to 214)  180 NOT_TAKEN
 23   group.rmdir()
      182 LOAD_FAST(group)  184 LOAD_ATTR(rmdir + NULL|self)  204 CALL(0)  212 POP_TOP
 24   raise
      214 RAISE_VARARGS(0)
 21   except OSError:
      216 RERAISE(0)
  -   (compiler-generated)
      218 COPY(3)  220 POP_EXCEPT  222 RERAISE(1)
```

#### `Agent.reconcile`

```text
 26   def reconcile(self, services, plan):
      0 RESUME(0)
 27   desired = {key for key, bucket in plan.items() if bucket is not None}
      2 LOAD_FAST_BORROW(plan)  4 LOAD_ATTR(items + NULL|self)  24 CALL(0)  32 GET_ITER
      34 LOAD_FAST_AND_CLEAR(key)  36 LOAD_FAST_AND_CLEAR(bucket)  38 SWAP(3)  40 BUILD_SET(0)
      42 SWAP(2)
 27   desired = {key for key, bucket in plan.items() if bucket is not None}
      44 FOR_ITER(to 74)  48 UNPACK_SEQUENCE(2)  52 STORE_FAST_STORE_FAST(key, bucket)
      54 LOAD_FAST_BORROW(bucket)  56 POP_JUMP_IF_NOT_NONE(to 66)  60 NOT_TAKEN  62 JUMP_BACKWARD(to 44)
 27   desired = {key for key, bucket in plan.items() if bucket is not None}
      66 LOAD_FAST_BORROW(key)  68 SET_ADD(2)  70 JUMP_BACKWARD(to 44)
 27   desired = {key for key, bucket in plan.items() if bucket is not None}
      74 END_FOR  76 POP_ITER  78 STORE_FAST(desired)  80 STORE_FAST(key)  82 STORE_FAST(bucket)
 28   for key, worker in list(self.workers.items()):
      84 LOAD_GLOBAL(list + NULL)  94 LOAD_FAST_BORROW(self)  96 LOAD_ATTR(workers)
      116 LOAD_ATTR(items + NULL|self)  136 CALL(0)  144 CALL(1)  152 GET_ITER
 28   for key, worker in list(self.workers.items()):
      154 FOR_ITER(to 482)  158 UNPACK_SEQUENCE(2)  162 STORE_FAST_STORE_FAST(key, worker)
 29   record = self.health[key]
      164 LOAD_FAST_BORROW(self)  166 LOAD_ATTR(health)  186 LOAD_FAST_BORROW(key)
      188 BINARY_OP([])  200 STORE_FAST(record)
 30   if worker.poll() is not None:
      202 LOAD_FAST_BORROW(worker)  204 LOAD_ATTR(poll + NULL|self)  224 CALL(0)  232 POP_JUMP_IF_NONE(to 272)
      236 NOT_TAKEN
 31   record.crashed()
      238 LOAD_FAST_BORROW(record)  240 LOAD_ATTR(crashed + NULL|self)  260 CALL(0)
      268 POP_TOP  270 JUMP_FORWARD(to 452)
 32   elif key not in desired:
      272 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, desired)  274 CONTAINS_OP(not in)
      278 POP_JUMP_IF_FALSE(to 336)  282 NOT_TAKEN
 33   self.retire(key[0], worker)
      284 LOAD_FAST_BORROW(self)  286 LOAD_ATTR(retire + NULL|self)  306 LOAD_FAST_BORROW(key)
      308 LOAD_SMALL_INT(0)  310 BINARY_OP([])  322 LOAD_FAST_BORROW(worker)  324 CALL(2)
      332 POP_TOP  334 JUMP_FORWARD(to 452)
 34   elif record.check(worker):
      336 LOAD_FAST_BORROW(record)  338 LOAD_ATTR(check + NULL|self)  358 LOAD_FAST_BORROW(worker)
      360 CALL(1)  368 TO_BOOL  376 POP_JUMP_IF_FALSE(to 448)  380 NOT_TAKEN
 35   worker.terminate()
      382 LOAD_FAST_BORROW(worker)  384 LOAD_ATTR(terminate + NULL|self)  404 CALL(0)
      412 POP_TOP
 36   record.crashed()
      414 LOAD_FAST_BORROW(record)  416 LOAD_ATTR(crashed + NULL|self)  436 CALL(0)
      444 POP_TOP  446 JUMP_FORWARD(to 452)
 38   continue
      448 JUMP_BACKWARD(to 154)
 39   del self.workers[key]
      452 LOAD_FAST_BORROW(self)  454 LOAD_ATTR(workers)  474 LOAD_FAST_BORROW(key)
      476 DELETE_SUBSCR  478 JUMP_BACKWARD(to 154)
 28   for key, worker in list(self.workers.items()):
      482 END_FOR  484 POP_ITER
 40   for key in self.health.keys() - desired:
      486 LOAD_FAST_BORROW(self)  488 LOAD_ATTR(health)  508 LOAD_ATTR(keys + NULL|self)
      528 CALL(0)  536 LOAD_FAST_BORROW(desired)  538 BINARY_OP(-)  550 GET_ITER
 40   for key in self.health.keys() - desired:
      552 FOR_ITER(to 588)  556 STORE_FAST(key)
 41   del self.health[key]
      558 LOAD_FAST_BORROW(self)  560 LOAD_ATTR(health)  580 LOAD_FAST_BORROW(key)
      582 DELETE_SUBSCR  584 JUMP_BACKWARD(to 552)
 40   for key in self.health.keys() - desired:
      588 END_FOR  590 POP_ITER
 42   for key in sorted(desired - self.workers.keys()):
      592 LOAD_GLOBAL(sorted + NULL)  602 LOAD_FAST_BORROW_LOAD_FAST_BORROW(desired, self)
      604 LOAD_ATTR(workers)  624 LOAD_ATTR(keys + NULL|self)  644 CALL(0)  652 BINARY_OP(-)
      664 CALL(1)  672 GET_ITER
 42   for key in sorted(desired - self.workers.keys()):
      674 FOR_ITER(to 932)  678 STORE_FAST(key)
 43   record = self.health.setdefault(key, Health())
      680 LOAD_FAST_BORROW(self)  682 LOAD_ATTR(health)  702 LOAD_ATTR(setdefault + NULL|self)
      722 LOAD_FAST_BORROW(key)  724 LOAD_GLOBAL(Health + NULL)  734 CALL(0)  742 CALL(2)
      750 STORE_FAST(record)
 44   if time.monotonic() >= record.retry_at:
      752 LOAD_GLOBAL(time)  762 LOAD_ATTR(monotonic)  782 PUSH_NULL  784 CALL(0)  792 LOAD_FAST_BORROW(record)
      794 LOAD_ATTR(retry_at)  814 COMPARE_OP(bool(>=))  818 POP_JUMP_IF_TRUE(to 828)
      822 NOT_TAKEN  824 JUMP_BACKWARD(to 674)
 45   self.workers[key] = self.launch(services[key[0]], plan[key])
      828 LOAD_FAST_BORROW(self)  830 LOAD_ATTR(launch + NULL|self)  850 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, key)
      852 LOAD_SMALL_INT(0)  854 BINARY_OP([])  866 BINARY_OP([])  878 LOAD_FAST_BORROW_LOAD_FAST_BORROW(plan, key)
      880 BINARY_OP([])  892 CALL(2)  900 LOAD_FAST_BORROW(self)  902 LOAD_ATTR(workers)
      922 LOAD_FAST_BORROW(key)  924 STORE_SUBSCR  928 JUMP_BACKWARD(to 674)
 42   for key in sorted(desired - self.workers.keys()):
      932 END_FOR  934 POP_ITER  936 LOAD_CONST(None)  938 RETURN_VALUE
  -   (compiler-generated)
      940 SWAP(2)  942 POP_TOP
 27   desired = {key for key, bucket in plan.items() if bucket is not None}
      944 SWAP(3)  946 STORE_FAST(bucket)  948 STORE_FAST(key)  950 RERAISE(0)
```

#### `Agent.retire`

```text
 47   def retire(self, name, worker):
      0 RESUME(0)
 48   self.retiring[worker.pid] = (name, worker, time.monotonic())
      2 LOAD_FAST_BORROW_LOAD_FAST_BORROW(name, worker)  4 LOAD_GLOBAL(time)  14 LOAD_ATTR(monotonic)
      34 PUSH_NULL  36 CALL(0)  44 BUILD_TUPLE(3)  46 LOAD_FAST_BORROW(self)  48 LOAD_ATTR(retiring)
      68 LOAD_FAST_BORROW(worker)  70 LOAD_ATTR(pid)  90 STORE_SUBSCR  94 LOAD_CONST(None)
      96 RETURN_VALUE
```

#### `Agent.drain`

```text
 50   def drain(self, traffic):
      0 RESUME(0)
 51   for pid, (name, worker, since) in list(self.retiring.items()):
      2 LOAD_GLOBAL(list + NULL)  12 LOAD_FAST_BORROW(self)  14 LOAD_ATTR(retiring)
      34 LOAD_ATTR(items + NULL|self)  54 CALL(0)  62 CALL(1)  70 GET_ITER
 51   for pid, (name, worker, since) in list(self.retiring.items()):
      72 FOR_ITER(to 444)  76 UNPACK_SEQUENCE(2)  80 STORE_FAST(pid)  82 UNPACK_SEQUENCE(3)
      86 STORE_FAST_STORE_FAST(name, worker)  88 STORE_FAST(since)
 52   seen, held = traffic.get(name, (0, []))
      90 LOAD_FAST_BORROW(traffic)  92 LOAD_ATTR(get + NULL|self)  112 LOAD_FAST_BORROW(name)
      114 LOAD_SMALL_INT(0)  116 BUILD_LIST(0)  118 BUILD_TUPLE(2)  120 CALL(2)  128 UNPACK_SEQUENCE(2)
      132 STORE_FAST_STORE_FAST(seen, held)
 53   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      134 LOAD_FAST_LOAD_FAST(since, seen)  136 SWAP(2)  138 COPY(2)  140 COMPARE_OP(<=)
      144 COPY(1)  146 TO_BOOL  154 POP_JUMP_IF_FALSE(to 208)  158 NOT_TAKEN  160 POP_TOP
      162 LOAD_GLOBAL(time)  172 LOAD_ATTR(monotonic)  192 PUSH_NULL  194 CALL(0)  202 COMPARE_OP(<=)
      206 JUMP_FORWARD(to 212)
 53   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      208 SWAP(2)  210 POP_TOP
 53   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      212 COPY(1)  214 TO_BOOL  222 POP_JUMP_IF_FALSE(to 258)  226 NOT_TAKEN  228 POP_TOP
      230 LOAD_FAST_BORROW(worker)  232 LOAD_ATTR(port)  252 LOAD_FAST_BORROW(held)
      254 CONTAINS_OP(not in)
 53   acknowledged = since <= seen <= time.monotonic() and worker.port not in held
      258 STORE_FAST(acknowledged)
 54   if worker.poll() is None:
      260 LOAD_FAST_BORROW(worker)  262 LOAD_ATTR(poll + NULL|self)  282 CALL(0)  290 POP_JUMP_IF_NOT_NONE(to 414)
      294 NOT_TAKEN
 55   if not acknowledged and time.monotonic() - since < 9:
      296 LOAD_FAST_BORROW(acknowledged)  298 TO_BOOL  306 POP_JUMP_IF_TRUE(to 382)
      310 NOT_TAKEN  312 LOAD_GLOBAL(time)  322 LOAD_ATTR(monotonic)  342 PUSH_NULL
      344 CALL(0)  352 LOAD_FAST_BORROW(since)  354 BINARY_OP(-)  366 LOAD_SMALL_INT(9)
      368 COMPARE_OP(bool(<))  372 POP_JUMP_IF_FALSE(to 382)  376 NOT_TAKEN
 56   continue
      378 JUMP_BACKWARD(to 72)
 57   worker.terminate()
      382 LOAD_FAST_BORROW(worker)  384 LOAD_ATTR(terminate + NULL|self)  404 CALL(0)
      412 POP_TOP
 58   del self.retiring[pid]
      414 LOAD_FAST_BORROW(self)  416 LOAD_ATTR(retiring)  436 LOAD_FAST_BORROW(pid)
      438 DELETE_SUBSCR  440 JUMP_BACKWARD(to 72)
 51   for pid, (name, worker, since) in list(self.retiring.items()):
      444 END_FOR  446 POP_ITER  448 LOAD_CONST(None)  450 RETURN_VALUE
```

#### `Agent.close`

```text
 60   def close(self):
      0 RESUME(0)
 61   self.reconcile({}, {})
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(reconcile + NULL|self)  24 BUILD_MAP(0)
      26 BUILD_MAP(0)  28 CALL(2)  36 POP_TOP
 62   for _, worker, _ in self.retiring.values():
      38 LOAD_FAST_BORROW(self)  40 LOAD_ATTR(retiring)  60 LOAD_ATTR(values + NULL|self)
      80 CALL(0)  88 GET_ITER
 62   for _, worker, _ in self.retiring.values():
      90 FOR_ITER(to 138)  94 UNPACK_SEQUENCE(3)  98 STORE_FAST_STORE_FAST(_, worker)
      100 STORE_FAST(_)
 63   worker.terminate()
      102 LOAD_FAST_BORROW(worker)  104 LOAD_ATTR(terminate + NULL|self)  124 CALL(0)
      132 POP_TOP  134 JUMP_BACKWARD(to 90)
 62   for _, worker, _ in self.retiring.values():
      138 END_FOR  140 POP_ITER
 64   self.retiring.clear()
      142 LOAD_FAST_BORROW(self)  144 LOAD_ATTR(retiring)  164 LOAD_ATTR(clear + NULL|self)
      184 CALL(0)  192 POP_TOP  194 LOAD_CONST(None)  196 RETURN_VALUE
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
 49   if __name__ == "__main__":
      118 LOAD_NAME(__name__)  120 LOAD_CONST('__main__')  122 COMPARE_OP(bool(==))
      126 POP_JUMP_IF_FALSE(to 150)  130 NOT_TAKEN
 50   main()
      132 LOAD_NAME(main)  134 PUSH_NULL  136 CALL(0)  144 POP_TOP  146 LOAD_CONST(None)
      148 RETURN_VALUE
 49   if __name__ == "__main__":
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
      680 LOAD_DEREF(stopped)  682 TO_BOOL  690 POP_JUMP_IF_TRUE(to 1022)  694 NOT_TAKEN
 39   services = specs(db)
      696 LOAD_GLOBAL(specs + NULL)  706 LOAD_FAST_BORROW(db)  708 CALL(1)  716 STORE_FAST(services)
 40   plan = place(services, [(100, 256)] * 10)
      718 LOAD_GLOBAL(place + NULL)  728 LOAD_FAST_BORROW(services)  730 LOAD_CONST((100, 256))
      732 BUILD_LIST(1)  734 LOAD_SMALL_INT(10)  736 BINARY_OP(*)  748 CALL(2)  756 STORE_FAST(plan)
 41   rows = db.execute("SELECT name,seen,ports FROM traffic")
      758 LOAD_FAST_BORROW(db)  760 LOAD_ATTR(execute + NULL|self)  780 LOAD_CONST('SELECT name,seen,ports FROM traffic')
      782 CALL(1)  790 STORE_FAST(rows)
 42   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      792 LOAD_FAST(agent)  794 LOAD_ATTR(drain + NULL|self)  814 LOAD_FAST_BORROW(rows)
      816 GET_ITER  818 LOAD_FAST_AND_CLEAR(n)  820 LOAD_FAST_AND_CLEAR(seen)  822 LOAD_FAST_AND_CLEAR(ports)
      824 SWAP(4)  826 BUILD_MAP(0)  828 SWAP(2)
 42   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      830 FOR_ITER(to 894)  834 UNPACK_SEQUENCE(3)  838 STORE_FAST_STORE_FAST(n, seen)
      840 STORE_FAST_LOAD_FAST(ports, n)  842 LOAD_FAST_BORROW(seen)  844 LOAD_GLOBAL(json)
      854 LOAD_ATTR(loads)  874 PUSH_NULL  876 LOAD_FAST_BORROW(ports)  878 CALL(1)
      886 BUILD_TUPLE(2)  888 MAP_ADD(2)  890 JUMP_BACKWARD(to 830)
 42   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      894 END_FOR  896 POP_ITER  898 SWAP(4)  900 STORE_FAST(ports)  902 STORE_FAST(seen)
      904 STORE_FAST(n)  906 CALL(1)  914 POP_TOP
 43   agent.reconcile(services, plan)
      916 LOAD_FAST_BORROW(agent)  918 LOAD_ATTR(reconcile + NULL|self)  938 LOAD_FAST_BORROW_LOAD_FAST_BORROW(services, plan)
      940 CALL(2)  948 POP_TOP
 44   publish(db, agent, plan)
      950 LOAD_GLOBAL(publish + NULL)  960 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      962 LOAD_FAST_BORROW(plan)  964 CALL(3)  972 POP_TOP
 45   time.sleep(0.2)
      974 LOAD_GLOBAL(time)  984 LOAD_ATTR(sleep)  1004 PUSH_NULL  1006 LOAD_CONST(0.2)
      1008 CALL(1)  1016 POP_TOP  1018 JUMP_BACKWARD(to 680)
 38   while not stopped:
      1022 NOP
 47   publish(db, agent, {})
      1024 LOAD_GLOBAL(publish + NULL)  1034 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, agent)
      1036 BUILD_MAP(0)  1038 CALL(3)  1046 POP_TOP  1048 NOP
 36   with closing(Agent(delegation)) as agent:
      1050 LOAD_CONST(None)  1052 LOAD_CONST(None)  1054 LOAD_CONST(None)  1056 CALL(3)
      1064 POP_TOP
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1066 LOAD_CONST(None)  1068 LOAD_CONST(None)  1070 LOAD_CONST(None)  1072 CALL(3)
      1080 POP_TOP
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1082 LOAD_CONST(None)  1084 LOAD_CONST(None)  1086 LOAD_CONST(None)  1088 CALL(3)
      1096 POP_TOP  1098 LOAD_CONST(None)  1100 RETURN_VALUE
  -   (compiler-generated)
      1102 SWAP(2)  1104 POP_TOP
 42   agent.drain({n: (seen, json.loads(ports)) for n, seen, ports in rows})
      1106 SWAP(4)  1108 STORE_FAST(ports)  1110 STORE_FAST(seen)  1112 STORE_FAST(n)
      1114 RERAISE(0)
  -   (compiler-generated)
      1116 PUSH_EXC_INFO
 47   publish(db, agent, {})
      1118 LOAD_GLOBAL(publish + NULL)  1128 LOAD_FAST_LOAD_FAST(db, agent)  1130 BUILD_MAP(0)
      1132 CALL(3)  1140 POP_TOP  1142 RERAISE(0)
  -   (compiler-generated)
      1144 COPY(3)  1146 POP_EXCEPT  1148 RERAISE(1)
 36   with closing(Agent(delegation)) as agent:
      1150 PUSH_EXC_INFO  1152 WITH_EXCEPT_START  1154 TO_BOOL  1162 POP_JUMP_IF_TRUE(to 1170)
      1166 NOT_TAKEN  1168 RERAISE(2)
 36   with closing(Agent(delegation)) as agent:
      1170 POP_TOP  1172 POP_EXCEPT  1174 POP_TOP  1176 POP_TOP  1178 POP_TOP  1180 JUMP_BACKWARD_NO_INTERRUPT(to 1066)
  -   (compiler-generated)
      1182 COPY(3)  1184 POP_EXCEPT  1186 RERAISE(1)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1188 PUSH_EXC_INFO  1190 WITH_EXCEPT_START  1192 TO_BOOL  1200 POP_JUMP_IF_TRUE(to 1208)
      1204 NOT_TAKEN  1206 RERAISE(2)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1208 POP_TOP  1210 POP_EXCEPT  1212 POP_TOP  1214 POP_TOP  1216 POP_TOP  1218 JUMP_BACKWARD_NO_INTERRUPT(to 1082)
  -   (compiler-generated)
      1220 COPY(3)  1222 POP_EXCEPT  1224 RERAISE(1)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1226 PUSH_EXC_INFO  1228 WITH_EXCEPT_START  1230 TO_BOOL  1238 POP_JUMP_IF_TRUE(to 1246)
      1242 NOT_TAKEN  1244 RERAISE(2)
 30   with open(args.db + ".lock", "a") as lock, closing(connect(args.db)) as db:
      1246 POP_TOP  1248 POP_EXCEPT  1250 POP_TOP  1252 POP_TOP  1254 POP_TOP  1256 LOAD_CONST(None)
      1258 RETURN_VALUE
  -   (compiler-generated)
      1260 COPY(3)  1262 POP_EXCEPT  1264 RERAISE(1)
```

#### `main.<locals>.<lambda>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 35   signal.signal(sig, lambda *_: stopped.append(True))
      2 RESUME(0)  4 LOAD_DEREF(stopped)  6 LOAD_ATTR(append + NULL|self)  26 LOAD_CONST(True)
      28 CALL(1)  36 RETURN_VALUE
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
      20 LOAD_CONST(test_active)  22 MAKE_FUNCTION  24 STORE_NAME(test_active)  26 LOAD_CONST(())
      28 STORE_NAME(__static_attributes__)  30 LOAD_FAST_BORROW(__classdict__)  32 STORE_NAME(__classdictcell__)
      34 LOAD_CONST(None)  36 RETURN_VALUE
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
