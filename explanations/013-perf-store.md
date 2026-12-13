# 013 — Persist the desired replica count

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `6e04fac`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/013-perf-store.md`.

- `minikube_py/cli.py` at blob `6d4e7bfae4bcd42e64e7f2dbe9ac58da607ca83a`

Using `python3 -m minikube_py.cli --db "$db"` with `apply demo.json`, `scale demo 2`, `scale demo -1` and `status` in order, the invalid update failed and a new process still read 2. Repeated local apply averaged 140.40 µs.

Each measured call reads the demo file, decodes JSON, validates, serializes
and commits one row. Each batch starts with a new temporary database and
open connection. File cache, SQLite journaling and filesystem synchronization
can affect elapsed time. The benchmark excludes Python startup, CLI parsing
and status rendering. Working memory grows with the spec. No filesystem
latency breakdown or crash-durability claim follows from these measurements.

To repeat the correctness check, set `db=$(mktemp -d)/test.db` before the
four commands above. The third command must exit with code 2.

[Step-by-step explanation](013-explain-store.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 30 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 30 -s 'from tempfile import TemporaryDirectory; from minikube_py.cli import connect,update,Path; from argparse import Namespace; tmp=TemporaryDirectory(); db=connect(tmp.name+"/cluster.db"); args=Namespace(action="apply",file=Path("demo.json"))' 'update(db,args)'
```

Batch times in ns were 4029555, 4039539, 3865663, 4003658, 4019876, 3978592, 5082410, 4572028, 4315782.

- Mean = 37,907,103 / 270 = **140,396.68 ns/op**.
- Idealized local target = fastest batch / 30 = **128,855.43 ns/op**.
  Gap = 11,541.24 ns/op or 8.96%.
- Practical target = third fastest batch / 30 = **133,455.27 ns/op**.
  Gap = 6,941.41 ns/op or 5.20%.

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
 15   def specs(db):
      68 LOAD_CONST(specs)  70 MAKE_FUNCTION  72 STORE_NAME(specs)
 18   def update(db, args):
      74 LOAD_CONST(update)  76 MAKE_FUNCTION  78 STORE_NAME(update)
 30   def main():
      80 LOAD_CONST(main)  82 MAKE_FUNCTION  84 STORE_NAME(main)
 49   if __name__ == "__main__":
      86 LOAD_NAME(__name__)  88 LOAD_CONST('__main__')  90 COMPARE_OP(bool(==))  94 POP_JUMP_IF_FALSE(to 118)
      98 NOT_TAKEN
 50   main()
      100 LOAD_NAME(main)  102 PUSH_NULL  104 CALL(0)  112 POP_TOP  114 LOAD_CONST(None)
      116 RETURN_VALUE
 49   if __name__ == "__main__":
      118 LOAD_CONST(None)  120 RETURN_VALUE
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
 13   return db
      80 LOAD_FAST_BORROW(db)  82 RETURN_VALUE
```

#### `specs`

```text
 15   def specs(db):
      0 RESUME(0)
 16   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      2 LOAD_FAST_BORROW(db)  4 LOAD_ATTR(execute + NULL|self)  24 LOAD_CONST('SELECT name,spec FROM services')
      26 CALL(1)  34 GET_ITER  36 LOAD_FAST_AND_CLEAR(name)  38 LOAD_FAST_AND_CLEAR(data)
      40 SWAP(3)  42 BUILD_MAP(0)  44 SWAP(2)
 16   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      46 FOR_ITER(to 106)  50 UNPACK_SEQUENCE(2)  54 STORE_FAST_STORE_FAST(name, data)
      56 LOAD_FAST_BORROW(name)  58 LOAD_GLOBAL(json)  68 LOAD_ATTR(loads)  88 PUSH_NULL
      90 LOAD_FAST_BORROW(data)  92 CALL(1)  100 MAP_ADD(2)  102 JUMP_BACKWARD(to 46)
 16   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      106 END_FOR  108 POP_ITER  110 SWAP(3)  112 STORE_FAST(data)  114 STORE_FAST(name)
      116 RETURN_VALUE
  -   (compiler-generated)
      118 SWAP(2)  120 POP_TOP
 16   return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}
      122 SWAP(3)  124 STORE_FAST(data)  126 STORE_FAST(name)  128 RERAISE(0)
```

#### `update`

```text
 18   def update(db, args):
      0 RESUME(0)
 19   if args.action == "apply":
      2 LOAD_FAST_BORROW(args)  4 LOAD_ATTR(action)  24 LOAD_CONST('apply')  26 COMPARE_OP(bool(==))
      30 POP_JUMP_IF_FALSE(to 146)  34 NOT_TAKEN
 20   spec = validate(json.loads(args.file.read_text()))
      36 LOAD_GLOBAL(validate + NULL)  46 LOAD_GLOBAL(json)  56 LOAD_ATTR(loads)  76 PUSH_NULL
      78 LOAD_FAST_BORROW(args)  80 LOAD_ATTR(file)  100 LOAD_ATTR(read_text + NULL|self)
      120 CALL(0)  128 CALL(1)  136 CALL(1)  144 STORE_FAST(spec)
 21   with db:
      146 LOAD_FAST(db)  148 COPY(1)  150 LOAD_SPECIAL(__exit__)  152 SWAP(2)  154 SWAP(3)
      156 LOAD_SPECIAL(__enter__)  158 CALL(0)  166 POP_TOP
 22   db.execute("BEGIN IMMEDIATE")
      168 LOAD_FAST_BORROW(db)  170 LOAD_ATTR(execute + NULL|self)  190 LOAD_CONST('BEGIN IMMEDIATE')
      192 CALL(1)  200 POP_TOP
 23   if args.action == "scale":
      202 LOAD_FAST_BORROW(args)  204 LOAD_ATTR(action)  224 LOAD_CONST('scale')  226 COMPARE_OP(bool(==))
      230 POP_JUMP_IF_FALSE(to 344)  234 NOT_TAKEN
 24   spec = specs(db)[args.name]
      236 LOAD_GLOBAL(specs + NULL)  246 LOAD_FAST_BORROW(db)  248 CALL(1)  256 LOAD_FAST_BORROW(args)
      258 LOAD_ATTR(name)  278 BINARY_OP([])  290 STORE_FAST(spec)
 25   spec["replicas"] = args.count
      292 LOAD_FAST_BORROW(args)  294 LOAD_ATTR(count)  314 LOAD_FAST_BORROW(spec)
      316 LOAD_CONST('replicas')  318 STORE_SUBSCR
 26   validate(spec)
      322 LOAD_GLOBAL(validate + NULL)  332 LOAD_FAST_BORROW(spec)  334 CALL(1)  342 POP_TOP
 27   db.execute("INSERT OR REPLACE INTO services VALUES (?,?)", (spec["name"], json.dumps(spec)))
      344 LOAD_FAST_BORROW(db)  346 LOAD_ATTR(execute + NULL|self)  366 LOAD_CONST('INSERT OR REPLACE INTO services VALUES (?,?)')
      368 LOAD_FAST_CHECK(spec)  370 LOAD_CONST('name')  372 BINARY_OP([])  384 LOAD_GLOBAL(json)
      394 LOAD_ATTR(dumps)  414 PUSH_NULL  416 LOAD_FAST_BORROW(spec)  418 CALL(1)  426 BUILD_TUPLE(2)
      428 CALL(2)  436 POP_TOP
 21   with db:
      438 LOAD_CONST(None)  440 LOAD_CONST(None)  442 LOAD_CONST(None)  444 CALL(3)
      452 POP_TOP  454 LOAD_CONST(None)  456 RETURN_VALUE  458 PUSH_EXC_INFO  460 WITH_EXCEPT_START
      462 TO_BOOL  470 POP_JUMP_IF_TRUE(to 478)  474 NOT_TAKEN  476 RERAISE(2)
 21   with db:
      478 POP_TOP  480 POP_EXCEPT  482 POP_TOP  484 POP_TOP  486 POP_TOP  488 LOAD_CONST(None)
      490 RETURN_VALUE
  -   (compiler-generated)
      492 COPY(3)  494 POP_EXCEPT  496 RERAISE(1)
```

#### `main`

```text
 30   def main():
      0 RESUME(0)
 31   parser = argparse.ArgumentParser()
      2 LOAD_GLOBAL(argparse)  12 LOAD_ATTR(ArgumentParser)  32 PUSH_NULL  34 CALL(0)
      42 STORE_FAST(parser)
 32   parser.add_argument("--db", default="cluster.db")
      44 LOAD_FAST_BORROW(parser)  46 LOAD_ATTR(add_argument + NULL|self)  66 LOAD_CONST('--db')
      68 LOAD_CONST('cluster.db')  70 LOAD_CONST(('default',))  72 CALL_KW(2)  80 POP_TOP
 33   actions = parser.add_subparsers(dest="action", required=True)
      82 LOAD_FAST_BORROW(parser)  84 LOAD_ATTR(add_subparsers + NULL|self)  104 LOAD_CONST('action')
      106 LOAD_CONST(True)  108 LOAD_CONST(('dest', 'required'))  110 CALL_KW(2)  118 STORE_FAST(actions)
 34   actions.add_parser("apply").add_argument("file", type=Path)
      120 LOAD_FAST_BORROW(actions)  122 LOAD_ATTR(add_parser + NULL|self)  142 LOAD_CONST('apply')
      144 CALL(1)  152 LOAD_ATTR(add_argument + NULL|self)  172 LOAD_CONST('file')
      174 LOAD_GLOBAL(Path)  184 LOAD_CONST(('type',))  186 CALL_KW(2)  194 POP_TOP
 35   scale = actions.add_parser("scale")
      196 LOAD_FAST_BORROW(actions)  198 LOAD_ATTR(add_parser + NULL|self)  218 LOAD_CONST('scale')
      220 CALL(1)  228 STORE_FAST(scale)
 36   scale.add_argument("name")
      230 LOAD_FAST_BORROW(scale)  232 LOAD_ATTR(add_argument + NULL|self)  252 LOAD_CONST('name')
      254 CALL(1)  262 POP_TOP
 37   scale.add_argument("count", type=int)
      264 LOAD_FAST_BORROW(scale)  266 LOAD_ATTR(add_argument + NULL|self)  286 LOAD_CONST('count')
      288 LOAD_GLOBAL(int)  298 LOAD_CONST(('type',))  300 CALL_KW(2)  308 POP_TOP
 38   actions.add_parser("status")
      310 LOAD_FAST_BORROW(actions)  312 LOAD_ATTR(add_parser + NULL|self)  332 LOAD_CONST('status')
      334 CALL(1)  342 POP_TOP
 39   args = parser.parse_args()
      344 LOAD_FAST_BORROW(parser)  346 LOAD_ATTR(parse_args + NULL|self)  366 CALL(0)
      374 STORE_FAST(args)
 40   with closing(connect(args.db)) as db:
      376 LOAD_GLOBAL(closing + NULL)  386 LOAD_GLOBAL(connect + NULL)  396 LOAD_FAST_BORROW(args)
      398 LOAD_ATTR(db)  418 CALL(1)  426 CALL(1)  434 COPY(1)  436 LOAD_SPECIAL(__exit__)
      438 SWAP(2)  440 SWAP(3)  442 LOAD_SPECIAL(__enter__)  444 CALL(0)  452 STORE_FAST(db)
 41   try:
      454 NOP
 42   if args.action != "status":
      456 LOAD_FAST_BORROW(args)  458 LOAD_ATTR(action)  478 LOAD_CONST('status')
      480 COMPARE_OP(bool(!=))  484 POP_JUMP_IF_FALSE(to 512)  488 NOT_TAKEN
 43   update(db, args)
      490 LOAD_GLOBAL(update + NULL)  500 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, args)
      502 CALL(2)  510 POP_TOP
 44   print(json.dumps(specs(db), indent=2, sort_keys=True))
      512 LOAD_GLOBAL(print + NULL)  522 LOAD_GLOBAL(json)  532 LOAD_ATTR(dumps)  552 PUSH_NULL
      554 LOAD_GLOBAL(specs + NULL)  564 LOAD_FAST_BORROW(db)  566 CALL(1)  574 LOAD_SMALL_INT(2)
      576 LOAD_CONST(True)  578 LOAD_CONST(('indent', 'sort_keys'))  580 CALL_KW(3)
      588 CALL(1)  596 POP_TOP
 40   with closing(connect(args.db)) as db:
      598 LOAD_CONST(None)  600 LOAD_CONST(None)  602 LOAD_CONST(None)  604 CALL(3)
      612 POP_TOP  614 LOAD_CONST(None)  616 RETURN_VALUE
  -   (compiler-generated)
      618 PUSH_EXC_INFO
 45   except (ValueError, KeyError, OSError) as error:
      620 LOAD_GLOBAL(ValueError)  630 LOAD_GLOBAL(KeyError)  640 LOAD_GLOBAL(OSError)
      650 BUILD_TUPLE(3)  652 CHECK_EXC_MATCH  654 POP_JUMP_IF_FALSE(to 732)  658 NOT_TAKEN
      660 STORE_FAST(error)
 46   parser.error(str(error))
      662 LOAD_FAST(parser)  664 LOAD_ATTR(error + NULL|self)  684 LOAD_GLOBAL(str + NULL)
      694 LOAD_FAST(error)  696 CALL(1)  704 CALL(1)  712 POP_TOP  714 POP_EXCEPT  716 LOAD_CONST(None)
      718 STORE_FAST(error)  720 DELETE_FAST(error)  722 JUMP_BACKWARD_NO_INTERRUPT(to 598)
  -   (compiler-generated)
      724 LOAD_CONST(None)  726 STORE_FAST(error)  728 DELETE_FAST(error)  730 RERAISE(1)
 45   except (ValueError, KeyError, OSError) as error:
      732 RERAISE(0)
  -   (compiler-generated)
      734 COPY(3)  736 POP_EXCEPT  738 RERAISE(1)
 40   with closing(connect(args.db)) as db:
      740 PUSH_EXC_INFO  742 WITH_EXCEPT_START  744 TO_BOOL  752 POP_JUMP_IF_TRUE(to 760)
      756 NOT_TAKEN  758 RERAISE(2)
 40   with closing(connect(args.db)) as db:
      760 POP_TOP  762 POP_EXCEPT  764 POP_TOP  766 POP_TOP  768 POP_TOP  770 LOAD_CONST(None)
      772 RETURN_VALUE
  -   (compiler-generated)
      774 COPY(3)  776 POP_EXCEPT  778 RERAISE(1)
```
