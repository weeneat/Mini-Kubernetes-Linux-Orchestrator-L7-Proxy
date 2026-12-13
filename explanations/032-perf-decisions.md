# 032 — Fence placement decisions by term and service specification

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `af03192`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/032-perf-decisions.md`.

- `minikube_py/controlplane/decision.py` at blob `0ac09c2f89b1a0ecec079d7b79f9afc5a267919a`

The in-memory check in the report rejected a minority, a changed spec and an older term. A full publish and read of three slots averaged 90.38 µs.

A full cycle queries votes, sorts services, assigns three replicas across
ten buckets, encodes and decodes the full snapshot, then rechecks inputs.
Work and storage scale with specs and plan size. The in-memory database
excludes filesystem synchronization, interprocess contention and UDP waits.

[Step-by-step explanation](032-explain-decisions.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 1,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 1000 -s 'from minikube_py.controlplane.decision import initialize,publish,read; from minikube_py.controlplane.votes import grant; from minikube_py.cli import connect,update,Path,argparse; db=connect(":memory:"); initialize(db); grant(db,0,1,0); grant(db,1,1,0); update(db,argparse.Namespace(action="apply",file=Path("demo.json")))' 'publish(db,1,0); read(db)'
```

Batch times in ns were 90926408, 89468251, 87429634, 90270687, 87010852, 88537110, 95956650, 93779399, 90064474.

- Mean = 813,443,465 / 9,000 = **90,382.61 ns/op**.
- Idealized local target = fastest batch / 1,000 = **87,010.85 ns/op**.
  Gap = 3,371.76 ns/op or 3.88%.
- Practical target = third fastest batch / 1,000 = **88,537.11 ns/op**.
  Gap = 1,845.50 ns/op or 2.08%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.


### Fencing check

```sh
python3 - <<'PY'
from minikube_py.controlplane.decision import *
from minikube_py.controlplane.votes import grant
from minikube_py.cli import connect,update
from argparse import Namespace
from pathlib import Path
db=connect(":memory:")
initialize(db)
assert read(db) is None
grant(db,0,1,0)
assert not publish(db,1,0)
grant(db,1,1,0)
assert publish(db,1,0)
assert read(db)==({}, {})
update(db,Namespace(action="apply",file=Path("demo.json")))
assert read(db) is None
assert publish(db,1,0)
assert len(read(db)[1])==3
grant(db,2,2,2)
assert read(db) is None and not publish(db,1,0)
print("minority, stale spec and stale term rejected")
PY
```

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/controlplane/decision.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import json
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(json)  8 STORE_NAME(json)
  2   import os
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(os)  16 STORE_NAME(os)
  3   import time
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(time)  24 STORE_NAME(time)
  5   from minikube_py.cli import specs
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('specs',))  30 IMPORT_NAME(minikube_py.cli)
      32 IMPORT_FROM(specs)  34 STORE_NAME(specs)  36 POP_TOP
  6   from minikube_py.controlplane.scheduler import place
      38 LOAD_SMALL_INT(0)  40 LOAD_CONST(('place',))  42 IMPORT_NAME(minikube_py.controlplane.scheduler)
      44 IMPORT_FROM(place)  46 STORE_NAME(place)  48 POP_TOP
  7   from minikube_py.controlplane.votes import majority, prepare
      50 LOAD_SMALL_INT(0)  52 LOAD_CONST(('majority', 'prepare'))  54 IMPORT_NAME(minikube_py.controlplane.votes)
      56 IMPORT_FROM(majority)  58 STORE_NAME(majority)  60 IMPORT_FROM(prepare)  62 STORE_NAME(prepare)
      64 POP_TOP
 10   def initialize(db):
      66 LOAD_CONST(initialize)  68 MAKE_FUNCTION  70 STORE_NAME(initialize)
 17   def publish(db, term, leader):
      72 LOAD_CONST(publish)  74 MAKE_FUNCTION  76 STORE_NAME(publish)
 30   def read(db):
      78 LOAD_CONST(read)  80 MAKE_FUNCTION  82 STORE_NAME(read)  84 LOAD_CONST(None)
      86 RETURN_VALUE
```

#### `initialize`

```text
 10   def initialize(db):
      0 RESUME(0)
 11   prepare(db)
      2 LOAD_GLOBAL(prepare + NULL)  12 LOAD_FAST_BORROW(db)  14 CALL(1)  22 POP_TOP
 12   db.execute("""CREATE TABLE IF NOT EXISTS decision(
      24 LOAD_FAST_BORROW(db)  26 LOAD_ATTR(execute + NULL|self)  46 LOAD_CONST('CREATE TABLE IF NOT EXISTS decision(\n        id INTEGER PRIMARY KEY, term INTEGER, leader INTEGER, pid INTEGER,\n        updated REAL, services TEXT, plan TEXT)')
      48 CALL(1)  56 POP_TOP  58 LOAD_CONST(None)  60 RETURN_VALUE
```

#### `publish`

```text
 17   def publish(db, term, leader):
      0 RESUME(0)
 18   with db:
      2 LOAD_FAST(db)  4 COPY(1)  6 LOAD_SPECIAL(__exit__)  8 SWAP(2)  10 SWAP(3)  12 LOAD_SPECIAL(__enter__)
      14 CALL(0)  22 POP_TOP
 19   db.execute("BEGIN IMMEDIATE")
      24 LOAD_FAST_BORROW(db)  26 LOAD_ATTR(execute + NULL|self)  46 LOAD_CONST('BEGIN IMMEDIATE')
      48 CALL(1)  56 POP_TOP
 20   if not majority(db, term, leader):
      58 LOAD_GLOBAL(majority + NULL)  68 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, term)
      70 LOAD_FAST_BORROW(leader)  72 CALL(3)  80 TO_BOOL  88 POP_JUMP_IF_TRUE(to 116)
      92 NOT_TAKEN
 21   return False
      94 NOP
 18   with db:
      96 LOAD_CONST(None)  98 LOAD_CONST(None)  100 LOAD_CONST(None)  102 CALL(3)  110 POP_TOP
      112 LOAD_CONST(False)  114 RETURN_VALUE
 22   services = specs(db)
      116 LOAD_GLOBAL(specs + NULL)  126 LOAD_FAST_BORROW(db)  128 CALL(1)  136 STORE_FAST(services)
 23   placement = place(services, [(100, 256)] * 10)
      138 LOAD_GLOBAL(place + NULL)  148 LOAD_FAST_BORROW(services)  150 LOAD_CONST((100, 256))
      152 BUILD_LIST(1)  154 LOAD_SMALL_INT(10)  156 BINARY_OP(*)  168 CALL(2)  176 STORE_FAST(placement)
 24   rows = [[name, slot, bucket] for (name, slot), bucket in placement.items()]
      178 LOAD_FAST_BORROW(placement)  180 LOAD_ATTR(items + NULL|self)  200 CALL(0)
      208 GET_ITER  210 LOAD_FAST_AND_CLEAR(name)  212 LOAD_FAST_AND_CLEAR(slot)  214 LOAD_FAST_AND_CLEAR(bucket)
      216 SWAP(4)  218 BUILD_LIST(0)  220 SWAP(2)
 24   rows = [[name, slot, bucket] for (name, slot), bucket in placement.items()]
      222 FOR_ITER(to 248)  226 UNPACK_SEQUENCE(2)  230 UNPACK_SEQUENCE(2)  234 STORE_FAST_STORE_FAST(name, slot)
      236 STORE_FAST_LOAD_FAST(bucket, name)  238 LOAD_FAST_BORROW_LOAD_FAST_BORROW(slot, bucket)
      240 BUILD_LIST(3)  242 LIST_APPEND(2)  244 JUMP_BACKWARD(to 222)
 24   rows = [[name, slot, bucket] for (name, slot), bucket in placement.items()]
      248 END_FOR  250 POP_ITER  252 STORE_FAST(rows)  254 STORE_FAST(slot)  256 STORE_FAST(name)
      258 STORE_FAST(bucket)
 25   db.execute("REPLACE INTO decision VALUES (1,?,?,?,?,?,?)",
      260 LOAD_FAST_BORROW(db)  262 LOAD_ATTR(execute + NULL|self)  282 LOAD_CONST('REPLACE INTO decision VALUES (1,?,?,?,?,?,?)')
 26   (term, leader, os.getpid(), time.monotonic(), json.dumps(services), json.dumps(rows)))
      284 LOAD_FAST_BORROW_LOAD_FAST_BORROW(term, leader)  286 LOAD_GLOBAL(os)  296 LOAD_ATTR(getpid)
      316 PUSH_NULL  318 CALL(0)  326 LOAD_GLOBAL(time)  336 LOAD_ATTR(monotonic)  356 PUSH_NULL
      358 CALL(0)  366 LOAD_GLOBAL(json)  376 LOAD_ATTR(dumps)  396 PUSH_NULL  398 LOAD_FAST_BORROW(services)
      400 CALL(1)  408 LOAD_GLOBAL(json)  418 LOAD_ATTR(dumps)  438 PUSH_NULL  440 LOAD_FAST_BORROW(rows)
      442 CALL(1)  450 BUILD_TUPLE(6)
 25   db.execute("REPLACE INTO decision VALUES (1,?,?,?,?,?,?)",
      452 CALL(2)  460 POP_TOP
 27   return True
      462 NOP
 18   with db:
      464 LOAD_CONST(None)  466 LOAD_CONST(None)  468 LOAD_CONST(None)  470 CALL(3)
      478 POP_TOP  480 LOAD_CONST(True)  482 RETURN_VALUE
  -   (compiler-generated)
      484 SWAP(2)  486 POP_TOP
 24   rows = [[name, slot, bucket] for (name, slot), bucket in placement.items()]
      488 SWAP(4)  490 STORE_FAST(bucket)  492 STORE_FAST(slot)  494 STORE_FAST(name)
      496 RERAISE(0)
 18   with db:
      498 PUSH_EXC_INFO  500 WITH_EXCEPT_START  502 TO_BOOL  510 POP_JUMP_IF_TRUE(to 518)
      514 NOT_TAKEN  516 RERAISE(2)
 18   with db:
      518 POP_TOP  520 POP_EXCEPT  522 POP_TOP  524 POP_TOP  526 POP_TOP  528 LOAD_CONST(None)
      530 RETURN_VALUE
  -   (compiler-generated)
      532 COPY(3)  534 POP_EXCEPT  536 RERAISE(1)
```

#### `read`

```text
 30   def read(db):
      0 RESUME(0)
 31   with db:
      2 LOAD_FAST(db)  4 COPY(1)  6 LOAD_SPECIAL(__exit__)  8 SWAP(2)  10 SWAP(3)  12 LOAD_SPECIAL(__enter__)
      14 CALL(0)  22 POP_TOP
 32   db.execute("BEGIN")
      24 LOAD_FAST_BORROW(db)  26 LOAD_ATTR(execute + NULL|self)  46 LOAD_CONST('BEGIN')
      48 CALL(1)  56 POP_TOP
 33   row = db.execute("SELECT term,leader,updated,services,plan FROM decision").fetchone()
      58 LOAD_FAST_BORROW(db)  60 LOAD_ATTR(execute + NULL|self)  80 LOAD_CONST('SELECT term,leader,updated,services,plan FROM decision')
      82 CALL(1)  90 LOAD_ATTR(fetchone + NULL|self)  110 CALL(0)  118 STORE_FAST(row)
 34   if not row:
      120 LOAD_FAST_BORROW(row)  122 TO_BOOL  130 POP_JUMP_IF_TRUE(to 158)  134 NOT_TAKEN
 35   return None
      136 NOP
 31   with db:
      138 LOAD_CONST(None)  140 LOAD_CONST(None)  142 LOAD_CONST(None)  144 CALL(3)
      152 POP_TOP  154 LOAD_CONST(None)  156 RETURN_VALUE
 36   term, leader, updated, raw, plan = row
      158 LOAD_FAST_BORROW(row)  160 UNPACK_SEQUENCE(5)  164 STORE_FAST_STORE_FAST(term, leader)
      166 STORE_FAST_STORE_FAST(updated, raw)  168 STORE_FAST(plan)
 37   if not 0 <= time.monotonic() - updated < 1 or not majority(db, term, leader):
      170 LOAD_SMALL_INT(0)  172 LOAD_GLOBAL(time)  182 LOAD_ATTR(monotonic)  202 PUSH_NULL
      204 CALL(0)  212 LOAD_FAST_BORROW(updated)  214 BINARY_OP(-)  226 SWAP(2)  228 COPY(2)
      230 COMPARE_OP(bool(<=))  234 POP_JUMP_IF_FALSE(to 254)  238 NOT_TAKEN  240 LOAD_SMALL_INT(1)
      242 COMPARE_OP(bool(<))  246 POP_JUMP_IF_FALSE(to 294)  250 NOT_TAKEN  252 JUMP_FORWARD(to 258)
 37   if not 0 <= time.monotonic() - updated < 1 or not majority(db, term, leader):
      254 POP_TOP  256 JUMP_FORWARD(to 294)
 37   if not 0 <= time.monotonic() - updated < 1 or not majority(db, term, leader):
      258 LOAD_GLOBAL(majority + NULL)  268 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, term)
      270 LOAD_FAST_BORROW(leader)  272 CALL(3)  280 TO_BOOL  288 POP_JUMP_IF_TRUE(to 316)
      292 NOT_TAKEN
 38   return None
      294 NOP
 31   with db:
      296 LOAD_CONST(None)  298 LOAD_CONST(None)  300 LOAD_CONST(None)  302 CALL(3)
      310 POP_TOP  312 LOAD_CONST(None)  314 RETURN_VALUE
 39   services = json.loads(raw)
      316 LOAD_GLOBAL(json)  326 LOAD_ATTR(loads)  346 PUSH_NULL  348 LOAD_FAST_BORROW(raw)
      350 CALL(1)  358 STORE_FAST(services)
 40   if services != specs(db):
      360 LOAD_FAST_BORROW(services)  362 LOAD_GLOBAL(specs + NULL)  372 LOAD_FAST_BORROW(db)
      374 CALL(1)  382 COMPARE_OP(bool(!=))  386 POP_JUMP_IF_FALSE(to 414)  390 NOT_TAKEN
 41   return None
      392 NOP
 31   with db:
      394 LOAD_CONST(None)  396 LOAD_CONST(None)  398 LOAD_CONST(None)  400 CALL(3)
      408 POP_TOP  410 LOAD_CONST(None)  412 RETURN_VALUE
 42   return services, {(n, i): b for n, i, b in json.loads(plan)}
      414 LOAD_FAST(services)  416 LOAD_GLOBAL(json)  426 LOAD_ATTR(loads)  446 PUSH_NULL
      448 LOAD_FAST_BORROW(plan)  450 CALL(1)  458 GET_ITER  460 LOAD_FAST_AND_CLEAR(n)
      462 LOAD_FAST_AND_CLEAR(i)  464 LOAD_FAST_AND_CLEAR(b)  466 SWAP(4)  468 BUILD_MAP(0)
      470 SWAP(2)
 42   return services, {(n, i): b for n, i, b in json.loads(plan)}
      472 FOR_ITER(to 496)  476 UNPACK_SEQUENCE(3)  480 STORE_FAST_STORE_FAST(n, i)
      482 STORE_FAST_LOAD_FAST(b, n)  484 LOAD_FAST_BORROW(i)  486 BUILD_TUPLE(2)
      488 LOAD_FAST_BORROW(b)  490 MAP_ADD(2)  492 JUMP_BACKWARD(to 472)
 42   return services, {(n, i): b for n, i, b in json.loads(plan)}
      496 END_FOR  498 POP_ITER  500 SWAP(4)  502 STORE_FAST(b)  504 STORE_FAST(i)  506 STORE_FAST(n)
      508 BUILD_TUPLE(2)
 31   with db:
      510 SWAP(3)  512 SWAP(2)  514 LOAD_CONST(None)  516 LOAD_CONST(None)  518 LOAD_CONST(None)
      520 CALL(3)  528 POP_TOP  530 RETURN_VALUE
  -   (compiler-generated)
      532 SWAP(2)  534 POP_TOP
 42   return services, {(n, i): b for n, i, b in json.loads(plan)}
      536 SWAP(4)  538 STORE_FAST(b)  540 STORE_FAST(i)  542 STORE_FAST(n)  544 RERAISE(0)
 31   with db:
      546 PUSH_EXC_INFO  548 WITH_EXCEPT_START  550 TO_BOOL  558 POP_JUMP_IF_TRUE(to 566)
      562 NOT_TAKEN  564 RERAISE(2)
 31   with db:
      566 POP_TOP  568 POP_EXCEPT  570 POP_TOP  572 POP_TOP  574 POP_TOP  576 LOAD_CONST(None)
      578 RETURN_VALUE
  -   (compiler-generated)
      580 COPY(3)  582 POP_EXCEPT  584 RERAISE(1)
```
