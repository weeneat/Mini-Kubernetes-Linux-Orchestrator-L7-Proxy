# 031 — Persist one vote per controller and election term

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `2739b7f`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/031-perf-votes.md`.

- `minikube_py/controlplane/votes.py` at blob `4ad46d101b86a0290d7ce3edd83e92295e66d8aa`
- `test_votes.py` at blob `efe50103c561acd7e95f3d611d62f04807be5faa`

`python3 -m unittest test_votes` passed. A file-backed reopen rejected a second choice. A repeated in-memory vote averaged 6.72 µs.

The timed repeat opens an immediate transaction, checks the latest term,
retrieves a prior vote and commits without changing the choice. Three rows
bound the scan. A disk commit for a new vote may block on storage. No
heartbeat traffic is measured. To reproduce persistence, open a temporary
SQLite file, call prepare and grant(db,0,1,0), close and reopen the file
and check that grant(db,0,1,1) returns False.

[Step-by-step explanation](031-explain-votes.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 10,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 10000 -s 'from minikube_py.controlplane.votes import prepare,grant; import sqlite3; db=sqlite3.connect(":memory:"); prepare(db); grant(db,1,1,0)' 'grant(db,1,1,0)'
```

Batch times in ns were 65839795, 62141583, 62830052, 63958512, 62710000, 67180395, 79966055, 67685718, 72605463.

- Mean = 604,917,573 / 90,000 = **6,721.31 ns/op**.
- Idealized local target = fastest batch / 10,000 = **6,214.16 ns/op**.
  Gap = 507.15 ns/op or 8.16%.
- Practical target = third fastest batch / 10,000 = **6,283.01 ns/op**.
  Gap = 438.30 ns/op or 6.98%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/controlplane/votes.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   def prepare(db):
      2 LOAD_CONST(prepare)  4 MAKE_FUNCTION  6 STORE_NAME(prepare)
  5   def latest(db):
      8 LOAD_CONST(latest)  10 MAKE_FUNCTION  12 STORE_NAME(latest)
  9   def grant(db, voter, term, choice):
      14 LOAD_CONST(grant)  16 MAKE_FUNCTION  18 STORE_NAME(grant)
 22   def majority(db, term, candidate):
      20 LOAD_CONST(majority)  22 MAKE_FUNCTION  24 STORE_NAME(majority)  26 LOAD_CONST(None)
      28 RETURN_VALUE
```

#### `prepare`

```text
  1   def prepare(db):
      0 RESUME(0)
  2   db.execute("CREATE TABLE IF NOT EXISTS votes(voter INTEGER PRIMARY KEY, term INTEGER, choice INTEGER)")
      2 LOAD_FAST_BORROW(db)  4 LOAD_ATTR(execute + NULL|self)  24 LOAD_CONST('CREATE TABLE IF NOT EXISTS votes(voter INTEGER PRIMARY KEY, term INTEGER, choice INTEGER)')
      26 CALL(1)  34 POP_TOP  36 LOAD_CONST(None)  38 RETURN_VALUE
```

#### `latest`

```text
  5   def latest(db):
      0 RESUME(0)
  6   return db.execute("SELECT COALESCE(max(term), 0) FROM votes").fetchone()[0]
      2 LOAD_FAST_BORROW(db)  4 LOAD_ATTR(execute + NULL|self)  24 LOAD_CONST('SELECT COALESCE(max(term), 0) FROM votes')
      26 CALL(1)  34 LOAD_ATTR(fetchone + NULL|self)  54 CALL(0)  62 LOAD_SMALL_INT(0)
      64 BINARY_OP([])  76 RETURN_VALUE
```

#### `grant`

```text
  9   def grant(db, voter, term, choice):
      0 RESUME(0)
 11   with db:
      2 LOAD_FAST(db)  4 COPY(1)  6 LOAD_SPECIAL(__exit__)  8 SWAP(2)  10 SWAP(3)  12 LOAD_SPECIAL(__enter__)
      14 CALL(0)  22 POP_TOP
 12   db.execute("BEGIN IMMEDIATE")
      24 LOAD_FAST_BORROW(db)  26 LOAD_ATTR(execute + NULL|self)  46 LOAD_CONST('BEGIN IMMEDIATE')
      48 CALL(1)  56 POP_TOP
 13   if term < latest(db):
      58 LOAD_FAST_BORROW(term)  60 LOAD_GLOBAL(latest + NULL)  70 LOAD_FAST_BORROW(db)
      72 CALL(1)  80 COMPARE_OP(bool(<))  84 POP_JUMP_IF_FALSE(to 112)  88 NOT_TAKEN
 14   return False
      90 NOP
 11   with db:
      92 LOAD_CONST(None)  94 LOAD_CONST(None)  96 LOAD_CONST(None)  98 CALL(3)  106 POP_TOP
      108 LOAD_CONST(False)  110 RETURN_VALUE
 15   row = db.execute("SELECT term,choice FROM votes WHERE voter=?", (voter,)).fetchone()
      112 LOAD_FAST_BORROW(db)  114 LOAD_ATTR(execute + NULL|self)  134 LOAD_CONST('SELECT term,choice FROM votes WHERE voter=?')
      136 LOAD_FAST_BORROW(voter)  138 BUILD_TUPLE(1)  140 CALL(2)  148 LOAD_ATTR(fetchone + NULL|self)
      168 CALL(0)  176 STORE_FAST(row)
 16   if row and row[0] == term:
      178 LOAD_FAST_BORROW(row)  180 TO_BOOL  188 POP_JUMP_IF_FALSE(to 266)  192 NOT_TAKEN
      194 LOAD_FAST_BORROW(row)  196 LOAD_SMALL_INT(0)  198 BINARY_OP([])  210 LOAD_FAST_BORROW(term)
      212 COMPARE_OP(bool(==))  216 POP_JUMP_IF_FALSE(to 266)  220 NOT_TAKEN
 17   return row[1] == choice
      222 LOAD_FAST_BORROW(row)  224 LOAD_SMALL_INT(1)  226 BINARY_OP([])  238 LOAD_FAST_BORROW(choice)
      240 COMPARE_OP(==)
 11   with db:
      244 SWAP(3)  246 SWAP(2)  248 LOAD_CONST(None)  250 LOAD_CONST(None)  252 LOAD_CONST(None)
      254 CALL(3)  262 POP_TOP  264 RETURN_VALUE
 18   db.execute("REPLACE INTO votes VALUES (?,?,?)", (voter, term, choice))
      266 LOAD_FAST_BORROW(db)  268 LOAD_ATTR(execute + NULL|self)  288 LOAD_CONST('REPLACE INTO votes VALUES (?,?,?)')
      290 LOAD_FAST_BORROW_LOAD_FAST_BORROW(voter, term)  292 LOAD_FAST_BORROW(choice)
      294 BUILD_TUPLE(3)  296 CALL(2)  304 POP_TOP
 19   return True
      306 NOP
 11   with db:
      308 LOAD_CONST(None)  310 LOAD_CONST(None)  312 LOAD_CONST(None)  314 CALL(3)
      322 POP_TOP  324 LOAD_CONST(True)  326 RETURN_VALUE  328 PUSH_EXC_INFO  330 WITH_EXCEPT_START
      332 TO_BOOL  340 POP_JUMP_IF_TRUE(to 348)  344 NOT_TAKEN  346 RERAISE(2)
 11   with db:
      348 POP_TOP  350 POP_EXCEPT  352 POP_TOP  354 POP_TOP  356 POP_TOP  358 LOAD_CONST(None)
      360 RETURN_VALUE
  -   (compiler-generated)
      362 COPY(3)  364 POP_EXCEPT  366 RERAISE(1)
```

#### `majority`

```text
 22   def majority(db, term, candidate):
      0 RESUME(0)
 23   count = db.execute("SELECT count(*) FROM votes WHERE term=? AND choice=?",
      2 LOAD_FAST_BORROW(db)  4 LOAD_ATTR(execute + NULL|self)  24 LOAD_CONST('SELECT count(*) FROM votes WHERE term=? AND choice=?')
 24   (term, candidate)).fetchone()[0]
      26 LOAD_FAST_BORROW_LOAD_FAST_BORROW(term, candidate)  28 BUILD_TUPLE(2)
 23   count = db.execute("SELECT count(*) FROM votes WHERE term=? AND choice=?",
      30 CALL(2)
 24   (term, candidate)).fetchone()[0]
      38 LOAD_ATTR(fetchone + NULL|self)  58 CALL(0)  66 LOAD_SMALL_INT(0)
 23   count = db.execute("SELECT count(*) FROM votes WHERE term=? AND choice=?",
      68 BINARY_OP([])  80 STORE_FAST(count)
 25   return count >= 2 and term == latest(db)
      82 LOAD_FAST_BORROW(count)  84 LOAD_SMALL_INT(2)  86 COMPARE_OP(>=)  90 COPY(1)
      92 TO_BOOL  100 POP_JUMP_IF_FALSE(to 134)  104 NOT_TAKEN  106 POP_TOP  108 LOAD_FAST_BORROW(term)
      110 LOAD_GLOBAL(latest + NULL)  120 LOAD_FAST_BORROW(db)  122 CALL(1)  130 COMPARE_OP(==)
 25   return count >= 2 and term == latest(db)
      134 RETURN_VALUE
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
      20 LOAD_CONST(test_fencing)  22 MAKE_FUNCTION  24 STORE_NAME(test_fencing)  26 LOAD_CONST(())
      28 STORE_NAME(__static_attributes__)  30 LOAD_FAST_BORROW(__classdict__)  32 STORE_NAME(__classdictcell__)
      34 LOAD_CONST(None)  36 RETURN_VALUE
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
