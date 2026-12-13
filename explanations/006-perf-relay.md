# 006 — Serve one GET per proxy connection

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `f82762f`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/006-perf-relay.md`.

- `minikube_py/proxy/server.py` at blob `4ce31cf7de30878e4148cf7e2135df1ec4b29a99`
- `test_proxy.py` at blob `7f7ba3a9a2305384851462aae132286904427f12`

`python3 -m unittest -v test_proxy` passed in 0.010 s. With no ready backend the listener returned 503. The in-memory path averaged 16.33 µs including event-loop dispatch.

Each iteration feeds one complete GET into a reader, runs the coroutine and
overwrites a reusable in-memory buffer with 503. The measured time includes
task setup and selector dispatch. It excludes TCP, workers and the timeout
wrapper. Header scanning and copying grow with header length. Reply streaming
uses bounded chunks and can suspend on either socket. The loopback test above
checks actual I/O separately. No syscall-level timings or heap profile were taken.

[Step-by-step explanation](006-explain-relay.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 10,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 10000 -s 'from minikube_py.proxy.server import exchange; from io import BytesIO; from asyncio import StreamReader, new_event_loop; loop=new_event_loop(); r=StreamReader(loop=loop); out=BytesIO(); choose=lambda: None' 'r.feed_data(b"GET / HTTP/1.1\r\nHost: local\r\n\r\n"); out.seek(0); loop.run_until_complete(exchange(r,out,choose))'
```

Batch times in ns were 170926732, 157417476, 184662493, 159021535, 160123450, 155907658, 163101407, 159934446, 158610950.

- Mean = 1,469,706,147 / 90,000 = **16,330.07 ns/op**.
- Idealized local target = fastest batch / 10,000 = **15,590.77 ns/op**.
  Gap = 739.30 ns/op or 4.74%.
- Practical target = third fastest batch / 10,000 = **15,861.09 ns/op**.
  Gap = 468.97 ns/op or 2.96%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/proxy/server.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import asyncio
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(asyncio)  8 STORE_NAME(asyncio)
  2   from functools import partial
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(('partial',))  14 IMPORT_NAME(functools)
      16 IMPORT_FROM(partial)  18 STORE_NAME(partial)  20 POP_TOP
  4   HOST = "127.0.0.1"
      22 LOAD_CONST('127.0.0.1')  24 STORE_NAME(HOST)
  6   async def exchange(client, reply, choose):
      26 LOAD_CONST(exchange)  28 MAKE_FUNCTION  30 STORE_NAME(exchange)
 26   async def handle(client, reply, choose, timeout):
      32 LOAD_CONST(handle)  34 MAKE_FUNCTION  36 STORE_NAME(handle)
 37   async def listen(choose, port=0, timeout=5):
      38 LOAD_CONST((0, 5))  40 LOAD_CONST(listen)  42 MAKE_FUNCTION  44 SET_FUNCTION_ATTRIBUTE(defaults)
      46 STORE_NAME(listen)  48 LOAD_CONST(None)  50 RETURN_VALUE
```

#### `exchange`

```text
  6   async def exchange(client, reply, choose):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
  7   header = await client.readuntil(b"\r\n\r\n")
      6 LOAD_FAST_BORROW(client)  8 LOAD_ATTR(readuntil + NULL|self)  28 LOAD_CONST(b'\r\n\r\n')
      30 CALL(1)  38 GET_AWAITABLE(0)  40 LOAD_CONST(None)
  7   header = await client.readuntil(b"\r\n\r\n")
      42 SEND(to 52)  46 YIELD_VALUE(1)  48 RESUME(3)  50 JUMP_BACKWARD_NO_INTERRUPT(to 42)
  7   header = await client.readuntil(b"\r\n\r\n")
      52 END_SEND  54 STORE_FAST(header)
  8   line, _, _ = header.partition(b"\r\n")
      56 LOAD_FAST_BORROW(header)  58 LOAD_ATTR(partition + NULL|self)  78 LOAD_CONST(b'\r\n')
      80 CALL(1)  88 UNPACK_SEQUENCE(3)  92 STORE_FAST(line)  94 POP_TOP  96 STORE_FAST(_)
  9   method, target, version = line.split(b" ")
      98 LOAD_FAST_BORROW(line)  100 LOAD_ATTR(split + NULL|self)  120 LOAD_CONST(b' ')
      122 CALL(1)  130 UNPACK_SEQUENCE(3)  134 STORE_FAST_STORE_FAST(method, target)
      136 STORE_FAST(version)
 10   if method != b"GET" or not target.startswith(b"/") or version != b"HTTP/1.1":
      138 LOAD_FAST_BORROW(method)  140 LOAD_CONST(b'GET')  142 COMPARE_OP(bool(!=))
      146 POP_JUMP_IF_TRUE(to 212)  150 NOT_TAKEN  152 LOAD_FAST_BORROW(target)  154 LOAD_ATTR(startswith + NULL|self)
      174 LOAD_CONST(b'/')  176 CALL(1)  184 TO_BOOL  192 POP_JUMP_IF_FALSE(to 212)
      196 NOT_TAKEN  198 LOAD_FAST_BORROW(version)  200 LOAD_CONST(b'HTTP/1.1')  202 COMPARE_OP(bool(!=))
      206 POP_JUMP_IF_FALSE(to 234)  210 NOT_TAKEN
 11   raise ValueError("expected HTTP/1.1 GET")
      212 LOAD_GLOBAL(ValueError + NULL)  222 LOAD_CONST('expected HTTP/1.1 GET')
      224 CALL(1)  232 RAISE_VARARGS(1)
 12   port = choose()
      234 LOAD_FAST_BORROW(choose)  236 PUSH_NULL  238 CALL(0)  246 STORE_FAST(port)
 13   if port is None:
      248 LOAD_FAST_BORROW(port)  250 POP_JUMP_IF_NOT_NONE(to 294)  254 NOT_TAKEN
 14   reply.write(b"HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n")
      256 LOAD_FAST_BORROW(reply)  258 LOAD_ATTR(write + NULL|self)  278 LOAD_CONST(b'HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n')
      280 CALL(1)  288 POP_TOP
 15   return
      290 LOAD_CONST(None)  292 RETURN_VALUE
 16   source, upstream = await asyncio.open_connection(HOST, port)
      294 LOAD_GLOBAL(asyncio)  304 LOAD_ATTR(open_connection)  324 PUSH_NULL  326 LOAD_GLOBAL(HOST)
      336 LOAD_FAST_BORROW(port)  338 CALL(2)  346 GET_AWAITABLE(0)  348 LOAD_CONST(None)
 16   source, upstream = await asyncio.open_connection(HOST, port)
      350 SEND(to 360)  354 YIELD_VALUE(1)  356 RESUME(3)  358 JUMP_BACKWARD_NO_INTERRUPT(to 350)
 16   source, upstream = await asyncio.open_connection(HOST, port)
      360 END_SEND  362 UNPACK_SEQUENCE(2)  366 STORE_FAST_STORE_FAST(source, upstream)
 17   try:
      368 NOP
 18   upstream.write(line + b"\r\nHost: localhost\r\nConnection: close\r\n\r\n")
      370 LOAD_FAST_BORROW(upstream)  372 LOAD_ATTR(write + NULL|self)  392 LOAD_FAST_BORROW(line)
      394 LOAD_CONST(b'\r\nHost: localhost\r\nConnection: close\r\n\r\n')  396 BINARY_OP(+)
      408 CALL(1)  416 POP_TOP
 19   await upstream.drain()
      418 LOAD_FAST_BORROW(upstream)  420 LOAD_ATTR(drain + NULL|self)  440 CALL(0)
      448 GET_AWAITABLE(0)  450 LOAD_CONST(None)
 19   await upstream.drain()
      452 SEND(to 462)  456 YIELD_VALUE(1)  458 RESUME(3)  460 JUMP_BACKWARD_NO_INTERRUPT(to 452)
 19   await upstream.drain()
      462 END_SEND  464 POP_TOP
 20   while chunk := await source.read(65536):
      466 LOAD_FAST_BORROW(source)  468 LOAD_ATTR(read + NULL|self)  488 LOAD_CONST(65536)
      490 CALL(1)  498 GET_AWAITABLE(0)  500 LOAD_CONST(None)
 20   while chunk := await source.read(65536):
      502 SEND(to 512)  506 YIELD_VALUE(1)  508 RESUME(3)  510 JUMP_BACKWARD_NO_INTERRUPT(to 502)
 20   while chunk := await source.read(65536):
      512 END_SEND  514 COPY(1)  516 STORE_FAST(chunk)  518 TO_BOOL  526 POP_JUMP_IF_FALSE(to 618)
      530 NOT_TAKEN
 21   reply.write(chunk)
      532 LOAD_FAST_BORROW(reply)  534 LOAD_ATTR(write + NULL|self)  554 LOAD_FAST_BORROW(chunk)
      556 CALL(1)  564 POP_TOP
 22   await reply.drain()
      566 LOAD_FAST_BORROW(reply)  568 LOAD_ATTR(drain + NULL|self)  588 CALL(0)  596 GET_AWAITABLE(0)
      598 LOAD_CONST(None)
 22   await reply.drain()
      600 SEND(to 610)  604 YIELD_VALUE(1)  606 RESUME(3)  608 JUMP_BACKWARD_NO_INTERRUPT(to 600)
 22   await reply.drain()
      610 END_SEND  612 POP_TOP  614 JUMP_BACKWARD(to 466)
 20   while chunk := await source.read(65536):
      618 NOP
 24   upstream.close()
      620 LOAD_FAST_BORROW(upstream)  622 LOAD_ATTR(close + NULL|self)  642 CALL(0)
      650 POP_TOP  652 LOAD_CONST(None)  654 RETURN_VALUE
  7   header = await client.readuntil(b"\r\n\r\n")
      656 CLEANUP_THROW  658 EXTENDED_ARG(1)  660 JUMP_BACKWARD_NO_INTERRUPT(to 52)
 16   source, upstream = await asyncio.open_connection(HOST, port)
      662 CLEANUP_THROW  664 JUMP_BACKWARD_NO_INTERRUPT(to 360)
 19   await upstream.drain()
      666 CLEANUP_THROW  668 JUMP_BACKWARD_NO_INTERRUPT(to 462)
 20   while chunk := await source.read(65536):
      670 CLEANUP_THROW  672 JUMP_BACKWARD_NO_INTERRUPT(to 512)
 22   await reply.drain()
      674 CLEANUP_THROW  676 JUMP_BACKWARD_NO_INTERRUPT(to 610)
  -   (compiler-generated)
      678 PUSH_EXC_INFO
 24   upstream.close()
      680 LOAD_FAST(upstream)  682 LOAD_ATTR(close + NULL|self)  702 CALL(0)  710 POP_TOP
      712 RERAISE(0)
  -   (compiler-generated)
      714 COPY(3)  716 POP_EXCEPT  718 RERAISE(1)  720 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      722 RERAISE(1)
```

#### `handle`

```text
 26   async def handle(client, reply, choose, timeout):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 27   try:
      6 NOP
 28   await asyncio.wait_for(exchange(client, reply, choose), timeout)
      8 LOAD_GLOBAL(asyncio)  18 LOAD_ATTR(wait_for)  38 PUSH_NULL  40 LOAD_GLOBAL(exchange + NULL)
      50 LOAD_FAST_BORROW_LOAD_FAST_BORROW(client, reply)  52 LOAD_FAST_BORROW(choose)
      54 CALL(3)  62 LOAD_FAST_BORROW(timeout)  64 CALL(2)  72 GET_AWAITABLE(0)  74 LOAD_CONST(None)
 28   await asyncio.wait_for(exchange(client, reply, choose), timeout)
      76 SEND(to 86)  80 YIELD_VALUE(1)  82 RESUME(3)  84 JUMP_BACKWARD_NO_INTERRUPT(to 76)
 28   await asyncio.wait_for(exchange(client, reply, choose), timeout)
      86 END_SEND  88 POP_TOP
 34   reply.close()
      90 LOAD_FAST_BORROW(reply)  92 LOAD_ATTR(close + NULL|self)  112 CALL(0)  120 POP_TOP
      122 LOAD_CONST(None)  124 RETURN_VALUE
 28   await asyncio.wait_for(exchange(client, reply, choose), timeout)
      126 CLEANUP_THROW  128 JUMP_BACKWARD_NO_INTERRUPT(to 86)
  -   (compiler-generated)
      130 PUSH_EXC_INFO
 29   except (ValueError, asyncio.LimitOverrunError):
      132 LOAD_GLOBAL(ValueError)  142 LOAD_GLOBAL(asyncio)  152 LOAD_ATTR(LimitOverrunError)
      172 BUILD_TUPLE(2)  174 CHECK_EXC_MATCH  176 POP_JUMP_IF_FALSE(to 222)  180 NOT_TAKEN
      182 POP_TOP
 30   reply.write(b"HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n")
      184 LOAD_FAST(reply)  186 LOAD_ATTR(write + NULL|self)  206 LOAD_CONST(b'HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n')
      208 CALL(1)  216 POP_TOP  218 POP_EXCEPT  220 JUMP_BACKWARD_NO_INTERRUPT(to 90)
 31   except (OSError, asyncio.IncompleteReadError, asyncio.TimeoutError):
      222 LOAD_GLOBAL(OSError)  232 LOAD_GLOBAL(asyncio)  242 LOAD_ATTR(IncompleteReadError)
      262 LOAD_GLOBAL(asyncio)  272 LOAD_ATTR(TimeoutError)  292 BUILD_TUPLE(3)  294 CHECK_EXC_MATCH
      296 POP_JUMP_IF_FALSE(to 308)  300 NOT_TAKEN  302 POP_TOP
 32   pass  # The response may already have started.
      304 POP_EXCEPT  306 JUMP_BACKWARD_NO_INTERRUPT(to 90)
 31   except (OSError, asyncio.IncompleteReadError, asyncio.TimeoutError):
      308 RERAISE(0)
  -   (compiler-generated)
      310 COPY(3)  312 POP_EXCEPT  314 RERAISE(1)  316 PUSH_EXC_INFO
 34   reply.close()
      318 LOAD_FAST(reply)  320 LOAD_ATTR(close + NULL|self)  340 CALL(0)  348 POP_TOP
      350 RERAISE(0)
  -   (compiler-generated)
      352 COPY(3)  354 POP_EXCEPT  356 RERAISE(1)  358 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      360 RERAISE(1)
```

#### `listen`

```text
 37   async def listen(choose, port=0, timeout=5):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 38   handler = partial(handle, choose=choose, timeout=timeout)
      6 LOAD_GLOBAL(partial + NULL)  16 LOAD_GLOBAL(handle)  26 LOAD_FAST_BORROW_LOAD_FAST_BORROW(choose, timeout)
      28 LOAD_CONST(('choose', 'timeout'))  30 CALL_KW(3)  38 STORE_FAST(handler)
 39   return await asyncio.start_server(handler, HOST, port, limit=16384)
      40 LOAD_GLOBAL(asyncio)  50 LOAD_ATTR(start_server)  70 PUSH_NULL  72 LOAD_FAST_BORROW(handler)
      74 LOAD_GLOBAL(HOST)  84 LOAD_FAST_BORROW(port)  86 LOAD_CONST(16384)  88 LOAD_CONST(('limit',))
      90 CALL_KW(4)  98 GET_AWAITABLE(0)  100 LOAD_CONST(None)
 39   return await asyncio.start_server(handler, HOST, port, limit=16384)
      102 SEND(to 112)  106 YIELD_VALUE(1)  108 RESUME(3)  110 JUMP_BACKWARD_NO_INTERRUPT(to 102)
 39   return await asyncio.start_server(handler, HOST, port, limit=16384)
      112 END_SEND  114 RETURN_VALUE  116 CLEANUP_THROW  118 JUMP_BACKWARD_NO_INTERRUPT(to 112)
  -   (compiler-generated)
      120 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  122 RERAISE(1)
```

### `test_proxy.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import asyncio
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(asyncio)  8 STORE_NAME(asyncio)
  2   import unittest
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(unittest)  16 STORE_NAME(unittest)
  3   from minikube_py.proxy.server import listen
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(('listen',))  22 IMPORT_NAME(minikube_py.proxy.server)
      24 IMPORT_FROM(listen)  26 STORE_NAME(listen)  28 POP_TOP
  5   class ProxyTest(unittest.IsolatedAsyncioTestCase):
      30 LOAD_BUILD_CLASS  32 PUSH_NULL  34 LOAD_CONST(ProxyTest)  36 MAKE_FUNCTION
      38 LOAD_CONST('ProxyTest')  40 LOAD_NAME(unittest)  42 LOAD_ATTR(IsolatedAsyncioTestCase)
      62 CALL(3)  70 STORE_NAME(ProxyTest)  72 LOAD_CONST(None)  74 RETURN_VALUE
```

#### `ProxyTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  5   class ProxyTest(unittest.IsolatedAsyncioTestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('ProxyTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(5)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  6   async def test_unavailable(self):
      20 LOAD_CONST(test_unavailable)  22 MAKE_FUNCTION  24 STORE_NAME(test_unavailable)
      26 LOAD_CONST(())  28 STORE_NAME(__static_attributes__)  30 LOAD_FAST_BORROW(__classdict__)
      32 STORE_NAME(__classdictcell__)  34 LOAD_CONST(None)  36 RETURN_VALUE
```

#### `ProxyTest.test_unavailable`

```text
  6   async def test_unavailable(self):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
  7   async with await listen(lambda: None) as server:
      6 LOAD_GLOBAL(listen + NULL)  16 LOAD_CONST(<lambda>)  18 MAKE_FUNCTION  20 CALL(1)
      28 GET_AWAITABLE(0)  30 LOAD_CONST(None)
  7   async with await listen(lambda: None) as server:
      32 SEND(to 42)  36 YIELD_VALUE(1)  38 RESUME(3)  40 JUMP_BACKWARD_NO_INTERRUPT(to 32)
  7   async with await listen(lambda: None) as server:
      42 END_SEND  44 COPY(1)  46 LOAD_SPECIAL(__aexit__)  48 SWAP(2)  50 SWAP(3)  52 LOAD_SPECIAL(__aenter__)
      54 CALL(0)  62 GET_AWAITABLE(1)  64 LOAD_CONST(None)
  7   async with await listen(lambda: None) as server:
      66 SEND(to 76)  70 YIELD_VALUE(1)  72 RESUME(3)  74 JUMP_BACKWARD_NO_INTERRUPT(to 66)
  7   async with await listen(lambda: None) as server:
      76 END_SEND  78 STORE_FAST(server)
  8   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      80 LOAD_GLOBAL(asyncio)  90 LOAD_ATTR(open_connection)  110 PUSH_NULL  112 LOAD_FAST_BORROW(server)
      114 LOAD_ATTR(sockets)  134 LOAD_SMALL_INT(0)  136 BINARY_OP([])  148 LOAD_ATTR(getsockname + NULL|self)
      168 CALL(0)  176 PUSH_NULL  178 CALL_FUNCTION_EX  180 GET_AWAITABLE(0)  182 LOAD_CONST(None)
  8   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      184 SEND(to 194)  188 YIELD_VALUE(1)  190 RESUME(3)  192 JUMP_BACKWARD_NO_INTERRUPT(to 184)
  8   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      194 END_SEND  196 UNPACK_SEQUENCE(2)  200 STORE_FAST_STORE_FAST(reader, writer)
  9   writer.write(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
      202 LOAD_FAST_BORROW(writer)  204 LOAD_ATTR(write + NULL|self)  224 LOAD_CONST(b'GET / HTTP/1.1\r\nHost: localhost\r\n\r\n')
      226 CALL(1)  234 POP_TOP
 10   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      236 LOAD_FAST(self)  238 LOAD_ATTR(assertTrue + NULL|self)  258 LOAD_GLOBAL(asyncio)
      268 LOAD_ATTR(wait_for)  288 PUSH_NULL  290 LOAD_FAST_BORROW(reader)  292 LOAD_ATTR(read + NULL|self)
      312 CALL(0)  320 LOAD_SMALL_INT(1)  322 CALL(2)  330 GET_AWAITABLE(0)  332 LOAD_CONST(None)
 10   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      334 SEND(to 344)  338 YIELD_VALUE(1)  340 RESUME(3)  342 JUMP_BACKWARD_NO_INTERRUPT(to 334)
 10   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      344 END_SEND  346 LOAD_ATTR(startswith + NULL|self)  366 LOAD_CONST(b'HTTP/1.1 503')
      368 CALL(1)  376 CALL(1)  384 POP_TOP
 11   writer.close()
      386 LOAD_FAST_BORROW(writer)  388 LOAD_ATTR(close + NULL|self)  408 CALL(0)
      416 POP_TOP
  7   async with await listen(lambda: None) as server:
      418 LOAD_CONST(None)  420 LOAD_CONST(None)  422 LOAD_CONST(None)  424 CALL(3)
      432 GET_AWAITABLE(2)  434 LOAD_CONST(None)
  7   async with await listen(lambda: None) as server:
      436 SEND(to 446)  440 YIELD_VALUE(1)  442 RESUME(3)  444 JUMP_BACKWARD_NO_INTERRUPT(to 436)
  7   async with await listen(lambda: None) as server:
      446 END_SEND  448 POP_TOP  450 LOAD_CONST(None)  452 RETURN_VALUE  454 CLEANUP_THROW
      456 JUMP_BACKWARD_NO_INTERRUPT(to 42)  458 CLEANUP_THROW  460 JUMP_BACKWARD_NO_INTERRUPT(to 76)
  8   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      462 CLEANUP_THROW  464 JUMP_BACKWARD_NO_INTERRUPT(to 194)
 10   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      466 CLEANUP_THROW  468 JUMP_BACKWARD_NO_INTERRUPT(to 344)
  7   async with await listen(lambda: None) as server:
      470 CLEANUP_THROW  472 JUMP_BACKWARD_NO_INTERRUPT(to 446)  474 PUSH_EXC_INFO
      476 WITH_EXCEPT_START  478 GET_AWAITABLE(2)  480 LOAD_CONST(None)
  7   async with await listen(lambda: None) as server:
      482 SEND(to 494)  486 YIELD_VALUE(1)  488 RESUME(3)  490 JUMP_BACKWARD_NO_INTERRUPT(to 482)
      492 CLEANUP_THROW
  7   async with await listen(lambda: None) as server:
      494 END_SEND  496 TO_BOOL  504 POP_JUMP_IF_TRUE(to 512)  508 NOT_TAKEN  510 RERAISE(2)
  7   async with await listen(lambda: None) as server:
      512 POP_TOP  514 POP_EXCEPT  516 POP_TOP  518 POP_TOP  520 POP_TOP  522 LOAD_CONST(None)
      524 RETURN_VALUE
  -   (compiler-generated)
      526 COPY(3)  528 POP_EXCEPT  530 RERAISE(1)  532 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      534 RERAISE(1)
```

#### `ProxyTest.test_unavailable.<locals>.<lambda>`

```text
  7   async with await listen(lambda: None) as server:
      0 RESUME(0)  2 LOAD_CONST(None)  4 RETURN_VALUE
```
