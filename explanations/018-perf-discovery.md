# 018 — Route to fresh ready workers

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `1b41a3f`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/018-perf-discovery.md`.

- `minikube_py/proxy/run.py` at blob `4245a57496aeffd140519f6d9a6e2fc20ac31539`

The CLI, agent and proxy commands in README passed 36 loopback checks on port 41121 across scales 3, 1 and 0. The proxy returned three distinct PIDs, one retained PID, then 503. Reading a three-port snapshot averaged 151 µs.

The host integration test used a temporary database and waited a second
after each scale. On port 41121 it observed PIDs 3279829, 3279830 and
3279831, then only 3279829, then twelve 503 responses. The configured agent
sleep is 200 ms and proxy sleep 100 ms. Their sum gives about 300 ms of
possible polling delay before adding probe, scheduler and database delays.
This is an estimate. The test did not time convergence.

Each timed call opens a connection to a small file, reads one row, closes
the connection, decodes three entries and filters their ports. Memory and
parsing scale with inventory size. File I/O and SQLite locking can block
the reader thread. Thread dispatch and client requests are outside timing.

[Step-by-step explanation](018-explain-discovery.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 1,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 1000 -s 'from minikube_py.proxy.run import ready,sqlite3,time,json; from tempfile import TemporaryDirectory; tmp=TemporaryDirectory(); path=tmp.name+"/db"; db=sqlite3.connect(path); db.execute("CREATE TABLE inventory(id,updated,data)"); db.execute("INSERT INTO inventory VALUES (1,?,?)",(time.time(),json.dumps([dict(name="demo",port=p,ready=True) for p in (10101,10102,10103)]))); db.commit()' 'ready(path,"demo")'
```

Batch times in ns were 189008433, 146717585, 146850018, 151963721, 148582331, 144278218, 151258445, 142611333, 138384668.

- Mean = 1,359,654,752 / 9,000 = **151,072.75 ns/op**.
- Idealized local target = fastest batch / 1,000 = **138,384.67 ns/op**.
  Gap = 12,688.08 ns/op or 9.17%.
- Practical target = third fastest batch / 1,000 = **144,278.22 ns/op**.
  Gap = 6,794.53 ns/op or 4.71%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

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
  7   from itertools import cycle
      54 LOAD_SMALL_INT(0)  56 LOAD_CONST(('cycle',))  58 IMPORT_NAME(itertools)  60 IMPORT_FROM(cycle)
      62 STORE_NAME(cycle)  64 POP_TOP
  9   from minikube_py.proxy.server import listen
      66 LOAD_SMALL_INT(0)  68 LOAD_CONST(('listen',))  70 IMPORT_NAME(minikube_py.proxy.server)
      72 IMPORT_FROM(listen)  74 STORE_NAME(listen)  76 POP_TOP
 12   def ready(path, name):
      78 LOAD_CONST(ready)  80 MAKE_FUNCTION  82 STORE_NAME(ready)
 23   async def serve(args):
      84 LOAD_CONST(serve)  86 MAKE_FUNCTION  88 STORE_NAME(serve)
 40   if __name__ == "__main__":
      90 LOAD_NAME(__name__)  92 LOAD_CONST('__main__')  94 COMPARE_OP(bool(==))  98 POP_JUMP_IF_FALSE(to 332)
      102 NOT_TAKEN
 41   parser = argparse.ArgumentParser()
      104 LOAD_NAME(argparse)  106 LOAD_ATTR(ArgumentParser)  126 PUSH_NULL  128 CALL(0)
      136 STORE_NAME(parser)
 42   parser.add_argument("service")
      138 LOAD_NAME(parser)  140 LOAD_ATTR(add_argument + NULL|self)  160 LOAD_CONST('service')
      162 CALL(1)  170 POP_TOP
 43   parser.add_argument("--db", default="cluster.db")
      172 LOAD_NAME(parser)  174 LOAD_ATTR(add_argument + NULL|self)  194 LOAD_CONST('--db')
      196 LOAD_CONST('cluster.db')  198 LOAD_CONST(('default',))  200 CALL_KW(2)  208 POP_TOP
 44   parser.add_argument("--port", type=int, default=8080)
      210 LOAD_NAME(parser)  212 LOAD_ATTR(add_argument + NULL|self)  232 LOAD_CONST('--port')
      234 LOAD_NAME(int)  236 LOAD_CONST(8080)  238 LOAD_CONST(('type', 'default'))
      240 CALL_KW(3)  248 POP_TOP
 45   try:
      250 NOP
 46   asyncio.run(serve(parser.parse_args()))
      252 LOAD_NAME(asyncio)  254 LOAD_ATTR(run)  274 PUSH_NULL  276 LOAD_NAME(serve)
      278 PUSH_NULL  280 LOAD_NAME(parser)  282 LOAD_ATTR(parse_args + NULL|self)
      302 CALL(0)  310 CALL(1)  318 CALL(1)  326 POP_TOP  328 LOAD_CONST(None)  330 RETURN_VALUE
 40   if __name__ == "__main__":
      332 LOAD_CONST(None)  334 RETURN_VALUE
  -   (compiler-generated)
      336 PUSH_EXC_INFO
 47   except KeyboardInterrupt:
      338 LOAD_NAME(KeyboardInterrupt)  340 CHECK_EXC_MATCH  342 POP_JUMP_IF_FALSE(to 356)
      346 NOT_TAKEN  348 POP_TOP
 48   pass
      350 POP_EXCEPT  352 LOAD_CONST(None)  354 RETURN_VALUE
 47   except KeyboardInterrupt:
      356 RERAISE(0)
  -   (compiler-generated)
      358 COPY(3)  360 POP_EXCEPT  362 RERAISE(1)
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

#### `serve`

```text
  -   (compiler-generated)
      0 MAKE_CELL(sequence)
 23   async def serve(args):
      2 RETURN_GENERATOR  4 POP_TOP  6 RESUME(0)
 24   ports = []
      8 BUILD_LIST(0)  10 STORE_FAST(ports)
 25   sequence = cycle(ports)
      12 LOAD_GLOBAL(cycle + NULL)  22 LOAD_FAST_BORROW(ports)  24 CALL(1)  32 STORE_DEREF(sequence)
 27   def choose():
      34 LOAD_FAST_BORROW(sequence)  36 BUILD_TUPLE(1)  38 LOAD_CONST(choose)  40 MAKE_FUNCTION
      42 SET_FUNCTION_ATTRIBUTE(closure)  44 STORE_FAST(choose)
 30   async with await listen(choose, args.port) as server:
      46 LOAD_GLOBAL(listen + NULL)  56 LOAD_FAST_BORROW_LOAD_FAST_BORROW(choose, args)
      58 LOAD_ATTR(port)  78 CALL(2)  86 GET_AWAITABLE(0)  88 LOAD_CONST(None)
 30   async with await listen(choose, args.port) as server:
      90 SEND(to 100)  94 YIELD_VALUE(1)  96 RESUME(3)  98 JUMP_BACKWARD_NO_INTERRUPT(to 90)
 30   async with await listen(choose, args.port) as server:
      100 END_SEND  102 COPY(1)  104 LOAD_SPECIAL(__aexit__)  106 SWAP(2)  108 SWAP(3)
      110 LOAD_SPECIAL(__aenter__)  112 CALL(0)  120 GET_AWAITABLE(1)  122 LOAD_CONST(None)
 30   async with await listen(choose, args.port) as server:
      124 SEND(to 134)  128 YIELD_VALUE(1)  130 RESUME(3)  132 JUMP_BACKWARD_NO_INTERRUPT(to 124)
 30   async with await listen(choose, args.port) as server:
      134 END_SEND  136 STORE_FAST(server)
 31   print(server.sockets[0].getsockname()[1], flush=True)
      138 LOAD_GLOBAL(print + NULL)  148 LOAD_FAST_BORROW(server)  150 LOAD_ATTR(sockets)
      170 LOAD_SMALL_INT(0)  172 BINARY_OP([])  184 LOAD_ATTR(getsockname + NULL|self)
      204 CALL(0)  212 LOAD_SMALL_INT(1)  214 BINARY_OP([])  226 LOAD_CONST(True)  228 LOAD_CONST(('flush',))
      230 CALL_KW(2)  238 POP_TOP
 32   while True:
      240 NOP
 33   current = await asyncio.to_thread(ready, args.db, args.service)
      242 LOAD_GLOBAL(asyncio)  252 LOAD_ATTR(to_thread)  272 PUSH_NULL  274 LOAD_GLOBAL(ready)
      284 LOAD_FAST_BORROW(args)  286 LOAD_ATTR(db)  306 LOAD_FAST_BORROW(args)  308 LOAD_ATTR(service)
      328 CALL(3)  336 GET_AWAITABLE(0)  338 LOAD_CONST(None)
 33   current = await asyncio.to_thread(ready, args.db, args.service)
      340 SEND(to 350)  344 YIELD_VALUE(1)  346 RESUME(3)  348 JUMP_BACKWARD_NO_INTERRUPT(to 340)
 33   current = await asyncio.to_thread(ready, args.db, args.service)
      350 END_SEND  352 STORE_FAST(current)
 34   if current != ports:
      354 LOAD_FAST_BORROW_LOAD_FAST_BORROW(current, ports)  356 COMPARE_OP(bool(!=))
      360 POP_JUMP_IF_FALSE(to 392)  364 NOT_TAKEN
 35   ports = current
      366 LOAD_FAST(current)  368 STORE_FAST(ports)
 36   sequence = cycle(ports)
      370 LOAD_GLOBAL(cycle + NULL)  380 LOAD_FAST_BORROW(ports)  382 CALL(1)  390 STORE_DEREF(sequence)
 37   await asyncio.sleep(0.1)
      392 LOAD_GLOBAL(asyncio)  402 LOAD_ATTR(sleep)  422 PUSH_NULL  424 LOAD_CONST(0.1)
      426 CALL(1)  434 GET_AWAITABLE(0)  436 LOAD_CONST(None)
 37   await asyncio.sleep(0.1)
      438 SEND(to 448)  442 YIELD_VALUE(1)  444 RESUME(3)  446 JUMP_BACKWARD_NO_INTERRUPT(to 438)
 37   await asyncio.sleep(0.1)
      448 END_SEND  450 POP_TOP  452 JUMP_BACKWARD(to 240)
 30   async with await listen(choose, args.port) as server:
      456 CLEANUP_THROW  458 JUMP_BACKWARD_NO_INTERRUPT(to 100)  460 CLEANUP_THROW
      462 JUMP_BACKWARD_NO_INTERRUPT(to 134)
 33   current = await asyncio.to_thread(ready, args.db, args.service)
      464 CLEANUP_THROW  466 JUMP_BACKWARD_NO_INTERRUPT(to 350)
 37   await asyncio.sleep(0.1)
      468 CLEANUP_THROW  470 JUMP_BACKWARD_NO_INTERRUPT(to 448)
 30   async with await listen(choose, args.port) as server:
      472 PUSH_EXC_INFO  474 WITH_EXCEPT_START  476 GET_AWAITABLE(2)  478 LOAD_CONST(None)
 30   async with await listen(choose, args.port) as server:
      480 SEND(to 492)  484 YIELD_VALUE(1)  486 RESUME(3)  488 JUMP_BACKWARD_NO_INTERRUPT(to 480)
      490 CLEANUP_THROW
 30   async with await listen(choose, args.port) as server:
      492 END_SEND  494 TO_BOOL  502 POP_JUMP_IF_TRUE(to 510)  506 NOT_TAKEN  508 RERAISE(2)
 30   async with await listen(choose, args.port) as server:
      510 POP_TOP  512 POP_EXCEPT  514 POP_TOP  516 POP_TOP  518 POP_TOP  520 LOAD_CONST(None)
      522 RETURN_VALUE
  -   (compiler-generated)
      524 COPY(3)  526 POP_EXCEPT  528 RERAISE(1)  530 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      532 RERAISE(1)
```

#### `serve.<locals>.choose`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 27   def choose():
      2 RESUME(0)
 28   return next(sequence, None)
      4 LOAD_GLOBAL(next + NULL)  14 LOAD_DEREF(sequence)  16 LOAD_CONST(None)  18 CALL(2)
      26 RETURN_VALUE
```
