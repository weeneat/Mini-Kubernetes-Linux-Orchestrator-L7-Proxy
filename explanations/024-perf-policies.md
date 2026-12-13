# 024 — Use selectable routing policies in the live proxy

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `8819f2d`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/024-perf-policies.md`.

- `minikube_py/proxy/server.py` at blob `54aeebe141cb085be8123ed61bfd3336babf07dc`
- `minikube_py/proxy/run.py` at blob `26ba57fdb28b616b086c70635fb90fe63275e978`
- `minikube_py/bench.py` at blob `bc4be5d0c5db2186a97150ef736baa2d7255eedc`
- `test_proxy.py` at blob `59e08ae77444139b1488be0c3a570b59bed9d1fc`

`python3 -m unittest -v test_cluster test_proxy test_framing` passed six tests. The default route handled 900 measured GETs at 967 requests/s with zero failures.

The default timed path rotates a port and increments and decrements
one counter per request. Header conversion costs work proportional to
field count. Transient request state grows with concurrent exchanges.
The client and both TCP legs contribute wall time. This sequential GET
measurement does not estimate saturated least-connections performance.

[Step-by-step explanation](024-explain-policies.md)

### Measured loopback traffic

Run `python3 -m minikube_py.bench` on the host. The first row identifies the selector and PID to port mapping. Following rows give request count and elapsed ns. Exclude the 20 warm-up GETs. Each timed batch checked 100 status codes and PIDs with one fresh connection per request.

```text
EpollSelector {3298904: 44481, 3298905: 39105}
20 25908042
100 116495419
100 108020803
100 93482662
100 103000735
100 114193322
100 101489991
100 99310811
100 95964526
100 98365464
```

Observed 900 × 10⁹ / 930323733 = **967.41 requests/s** with no failures. Mean elapsed time was 1033.69 µs/request.

- Idealized best batch gives 100 × 10⁹ / 93482662 = 1069.72 requests/s. Gap = 102.31 requests/s (9.56%).
- Practical third-fastest batch gives 100 × 10⁹ / 98365464 = 1016.62 requests/s. Gap = 49.21 requests/s (4.84%).

The ideal scenario assumes all nine batches sustain the best observed rate. This is a workload-specific estimate. The hardware limit remains unknown. At least three batches met the practical target. Percentage gaps divide target minus measured throughput by target.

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
  3   from types import SimpleNamespace
      22 LOAD_SMALL_INT(0)  24 LOAD_CONST(('SimpleNamespace',))  26 IMPORT_NAME(types)
      28 IMPORT_FROM(SimpleNamespace)  30 STORE_NAME(SimpleNamespace)  32 POP_TOP
  5   from minikube_py.proxy.framing import copy_body, parse
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(('copy_body', 'parse'))  38 IMPORT_NAME(minikube_py.proxy.framing)
      40 IMPORT_FROM(copy_body)  42 STORE_NAME(copy_body)  44 IMPORT_FROM(parse)  46 STORE_NAME(parse)
      48 POP_TOP
  7   HOST = "127.0.0.1"
      50 LOAD_CONST('127.0.0.1')  52 STORE_NAME(HOST)
 10   def head(line, headers):
      54 LOAD_CONST(head)  56 MAKE_FUNCTION  58 STORE_NAME(head)
 15   async def exchange(client, reply, routes, state):
      60 LOAD_CONST(exchange)  62 MAKE_FUNCTION  64 STORE_NAME(exchange)
 49   async def handle(client, reply, routes, timeout):
      66 LOAD_CONST(handle)  68 MAKE_FUNCTION  70 STORE_NAME(handle)
 63   async def listen(routes, port=0, timeout=5):
      72 LOAD_CONST((0, 5))  74 LOAD_CONST(listen)  76 MAKE_FUNCTION  78 SET_FUNCTION_ATTRIBUTE(defaults)
      80 STORE_NAME(listen)  82 LOAD_CONST(None)  84 RETURN_VALUE
```

#### `head`

```text
 10   def head(line, headers):
      0 RESUME(0)
 11   fields = [k + b": " + v for k, v in headers]
      2 LOAD_FAST_BORROW(headers)  4 GET_ITER  6 LOAD_FAST_AND_CLEAR(k)  8 LOAD_FAST_AND_CLEAR(v)
      10 SWAP(3)  12 BUILD_LIST(0)  14 SWAP(2)
 11   fields = [k + b": " + v for k, v in headers]
      16 FOR_ITER(to 62)  20 UNPACK_SEQUENCE(2)  24 STORE_FAST_STORE_FAST(k, v)  26 LOAD_FAST_BORROW(k)
      28 LOAD_CONST(b': ')  30 BINARY_OP(+)  42 LOAD_FAST_BORROW(v)  44 BINARY_OP(+)
      56 LIST_APPEND(2)  58 JUMP_BACKWARD(to 16)
 11   fields = [k + b": " + v for k, v in headers]
      62 END_FOR  64 POP_ITER  66 STORE_FAST(fields)  68 STORE_FAST(k)  70 STORE_FAST(v)
 12   return b"\r\n".join([line, *fields, b"Connection: close", b"", b""])
      72 LOAD_CONST(b'\r\n')  74 LOAD_ATTR(join + NULL|self)  94 LOAD_FAST_BORROW(line)
      96 BUILD_LIST(1)  98 LOAD_FAST_BORROW(fields)  100 LIST_EXTEND(1)  102 LOAD_CONST(b'Connection: close')
      104 LIST_APPEND(1)  106 LOAD_CONST(b'')  108 LIST_APPEND(1)  110 LOAD_CONST(b'')
      112 LIST_APPEND(1)  114 CALL(1)  122 RETURN_VALUE
  -   (compiler-generated)
      124 SWAP(2)  126 POP_TOP
 11   fields = [k + b": " + v for k, v in headers]
      128 SWAP(3)  130 STORE_FAST(v)  132 STORE_FAST(k)  134 RERAISE(0)
```

#### `exchange`

```text
 15   async def exchange(client, reply, routes, state):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 16   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      6 LOAD_GLOBAL(parse + NULL)  16 LOAD_FAST_BORROW(client)  18 LOAD_ATTR(readuntil + NULL|self)
      38 LOAD_CONST(b'\r\n\r\n')  40 CALL(1)  48 GET_AWAITABLE(0)  50 LOAD_CONST(None)
 16   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      52 SEND(to 62)  56 YIELD_VALUE(1)  58 RESUME(3)  60 JUMP_BACKWARD_NO_INTERRUPT(to 52)
 16   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      62 END_SEND  64 CALL(1)  72 UNPACK_SEQUENCE(4)  76 STORE_FAST_STORE_FAST(line, headers)
      78 STORE_FAST_STORE_FAST(length, _)
 17   method, target, version = line.split(b" ")
      80 LOAD_FAST_BORROW(line)  82 LOAD_ATTR(split + NULL|self)  102 LOAD_CONST(b' ')
      104 CALL(1)  112 UNPACK_SEQUENCE(3)  116 STORE_FAST_STORE_FAST(method, target)
      118 STORE_FAST(version)
 18   if method not in (b"GET", b"POST") or not target.startswith(b"/") or version != b"HTTP/1.1":
      120 LOAD_FAST_BORROW(method)  122 LOAD_CONST((b'GET', b'POST'))  124 CONTAINS_OP(not in)
      128 POP_JUMP_IF_TRUE(to 194)  132 NOT_TAKEN  134 LOAD_FAST_BORROW(target)  136 LOAD_ATTR(startswith + NULL|self)
      156 LOAD_CONST(b'/')  158 CALL(1)  166 TO_BOOL  174 POP_JUMP_IF_FALSE(to 194)
      178 NOT_TAKEN  180 LOAD_FAST_BORROW(version)  182 LOAD_CONST(b'HTTP/1.1')  184 COMPARE_OP(bool(!=))
      188 POP_JUMP_IF_FALSE(to 216)  192 NOT_TAKEN
 19   raise ValueError("expected HTTP/1.1 GET or POST")
      194 LOAD_GLOBAL(ValueError + NULL)  204 LOAD_CONST('expected HTTP/1.1 GET or POST')
      206 CALL(1)  214 RAISE_VARARGS(1)
 20   hosts = [v for k, v in headers if k == b"host"]
      216 LOAD_FAST_BORROW(headers)  218 GET_ITER  220 LOAD_FAST_AND_CLEAR(k)  222 LOAD_FAST_AND_CLEAR(v)
      224 SWAP(3)  226 BUILD_LIST(0)  228 SWAP(2)
 20   hosts = [v for k, v in headers if k == b"host"]
      230 FOR_ITER(to 266)  234 UNPACK_SEQUENCE(2)  238 STORE_FAST_STORE_FAST(k, v)
      240 LOAD_FAST_BORROW(k)  242 LOAD_CONST(b'host')  244 COMPARE_OP(bool(==))  248 POP_JUMP_IF_TRUE(to 258)
      252 NOT_TAKEN  254 JUMP_BACKWARD(to 230)
 20   hosts = [v for k, v in headers if k == b"host"]
      258 LOAD_FAST_BORROW(v)  260 LIST_APPEND(2)  262 JUMP_BACKWARD(to 230)
 20   hosts = [v for k, v in headers if k == b"host"]
      266 END_FOR  268 POP_ITER  270 STORE_FAST(hosts)  272 STORE_FAST(k)  274 STORE_FAST(v)
 21   if len(hosts) != 1 or not hosts[0]:
      276 LOAD_GLOBAL(len + NULL)  286 LOAD_FAST_BORROW(hosts)  288 CALL(1)  296 LOAD_SMALL_INT(1)
      298 COMPARE_OP(bool(!=))  302 POP_JUMP_IF_TRUE(to 338)  306 NOT_TAKEN  308 LOAD_FAST_BORROW(hosts)
      310 LOAD_SMALL_INT(0)  312 BINARY_OP([])  324 TO_BOOL  332 POP_JUMP_IF_TRUE(to 360)
      336 NOT_TAKEN
 22   raise ValueError("expected one Host")
      338 LOAD_GLOBAL(ValueError + NULL)  348 LOAD_CONST('expected one Host')  350 CALL(1)
      358 RAISE_VARARGS(1)
 23   port = routes.choose(dict(headers))
      360 LOAD_FAST_BORROW(routes)  362 LOAD_ATTR(choose + NULL|self)  382 LOAD_GLOBAL(dict + NULL)
      392 LOAD_FAST_BORROW(headers)  394 CALL(1)  402 CALL(1)  410 STORE_FAST(port)
 24   state.port = port
      412 LOAD_FAST_BORROW_LOAD_FAST_BORROW(port, state)  414 STORE_ATTR(port)
 25   if port is None:
      424 LOAD_FAST_BORROW(port)  426 POP_JUMP_IF_NOT_NONE(to 470)  430 NOT_TAKEN
 26   reply.write(b"HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n")
      432 LOAD_FAST_BORROW(reply)  434 LOAD_ATTR(write + NULL|self)  454 LOAD_CONST(b'HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n')
      456 CALL(1)  464 POP_TOP
 27   return
      466 LOAD_CONST(None)  468 RETURN_VALUE
 28   state.error = 502
      470 LOAD_CONST(502)  472 LOAD_FAST_BORROW(state)  474 STORE_ATTR(error)
 29   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      484 LOAD_GLOBAL(asyncio)  494 LOAD_ATTR(open_connection)  514 PUSH_NULL  516 LOAD_GLOBAL(HOST)
      526 LOAD_FAST_BORROW(port)  528 LOAD_CONST(16384)  530 LOAD_CONST(('limit',))
      532 CALL_KW(3)  540 GET_AWAITABLE(0)  542 LOAD_CONST(None)
 29   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      544 SEND(to 554)  548 YIELD_VALUE(1)  550 RESUME(3)  552 JUMP_BACKWARD_NO_INTERRUPT(to 544)
 29   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      554 END_SEND  556 UNPACK_SEQUENCE(2)  560 STORE_FAST(source)  562 STORE_FAST(upstream)
 30   try:
      564 NOP
 31   upstream.write(head(line, headers))
      566 LOAD_FAST_BORROW(upstream)  568 LOAD_ATTR(write + NULL|self)  588 LOAD_GLOBAL(head + NULL)
      598 LOAD_FAST_BORROW_LOAD_FAST_BORROW(line, headers)  600 CALL(2)  608 CALL(1)
      616 POP_TOP
 32   await upstream.drain()
      618 LOAD_FAST_BORROW(upstream)  620 LOAD_ATTR(drain + NULL|self)  640 CALL(0)
      648 GET_AWAITABLE(0)  650 LOAD_CONST(None)
 32   await upstream.drain()
      652 SEND(to 662)  656 YIELD_VALUE(1)  658 RESUME(3)  660 JUMP_BACKWARD_NO_INTERRUPT(to 652)
 32   await upstream.drain()
      662 END_SEND  664 POP_TOP
 33   state.error = 400
      666 LOAD_CONST(400)  668 LOAD_FAST_BORROW(state)  670 STORE_ATTR(error)
 34   await copy_body(client, upstream, length or 0)
      680 LOAD_GLOBAL(copy_body + NULL)  690 LOAD_FAST(client)  692 LOAD_FAST(upstream)
      694 LOAD_FAST(length)  696 COPY(1)  698 TO_BOOL  706 POP_JUMP_IF_TRUE(to 716)
      710 NOT_TAKEN  712 POP_TOP  714 LOAD_SMALL_INT(0)
 34   await copy_body(client, upstream, length or 0)
      716 CALL(3)  724 GET_AWAITABLE(0)  726 LOAD_CONST(None)
 34   await copy_body(client, upstream, length or 0)
      728 SEND(to 738)  732 YIELD_VALUE(1)  734 RESUME(3)  736 JUMP_BACKWARD_NO_INTERRUPT(to 728)
 34   await copy_body(client, upstream, length or 0)
      738 END_SEND  740 POP_TOP
 35   state.error = 502
      742 LOAD_CONST(502)  744 LOAD_FAST_BORROW(state)  746 STORE_ATTR(error)
 36   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      756 LOAD_GLOBAL(parse + NULL)  766 LOAD_FAST_BORROW(source)  768 LOAD_ATTR(readuntil + NULL|self)
      788 LOAD_CONST(b'\r\n\r\n')  790 CALL(1)  798 GET_AWAITABLE(0)  800 LOAD_CONST(None)
 36   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      802 SEND(to 812)  806 YIELD_VALUE(1)  808 RESUME(3)  810 JUMP_BACKWARD_NO_INTERRUPT(to 802)
 36   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      812 END_SEND  814 CALL(1)  822 UNPACK_SEQUENCE(4)  826 STORE_FAST(status)  828 STORE_FAST(fields)
      830 STORE_FAST(size)  832 STORE_FAST(close)
 37   protocol, code, *_ = status.split(b" ")
      834 LOAD_FAST_BORROW(status)  836 LOAD_ATTR(split + NULL|self)  856 LOAD_CONST(b' ')
      858 CALL(1)  866 UNPACK_EX(2)  868 STORE_FAST(protocol)  870 STORE_FAST(code)
      872 STORE_FAST(_)
 38   if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit() or len(code) != 3 or not 200 <= int(code) <= 599:
      874 LOAD_FAST_BORROW(protocol)  876 LOAD_CONST((b'HTTP/1.0', b'HTTP/1.1'))
      878 CONTAINS_OP(not in)  882 POP_JUMP_IF_TRUE(to 1016)  886 NOT_TAKEN  888 LOAD_FAST_BORROW(code)
      890 LOAD_ATTR(isdigit + NULL|self)  910 CALL(0)  918 TO_BOOL  926 POP_JUMP_IF_FALSE(to 1016)
      930 NOT_TAKEN  932 LOAD_GLOBAL(len + NULL)  942 LOAD_FAST_BORROW(code)  944 CALL(1)
      952 LOAD_SMALL_INT(3)  954 COMPARE_OP(bool(!=))  958 POP_JUMP_IF_TRUE(to 1016)
      962 NOT_TAKEN  964 LOAD_SMALL_INT(200)  966 LOAD_GLOBAL(int + NULL)  976 LOAD_FAST_BORROW(code)
      978 CALL(1)  986 SWAP(2)  988 COPY(2)  990 COMPARE_OP(bool(<=))  994 POP_JUMP_IF_FALSE(to 1014)
      998 NOT_TAKEN  1000 LOAD_CONST(599)  1002 COMPARE_OP(bool(<=))  1006 POP_JUMP_IF_TRUE(to 1038)
      1010 NOT_TAKEN  1012 JUMP_FORWARD(to 1016)
 38   if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit() or len(code) != 3 or not 200 <= int(code) <= 599:
      1014 POP_TOP
 39   raise ValueError("unsupported upstream status")
      1016 LOAD_GLOBAL(ValueError + NULL)  1026 LOAD_CONST('unsupported upstream status')
      1028 CALL(1)  1036 RAISE_VARARGS(1)
 40   state.error = None
      1038 LOAD_CONST(None)  1040 LOAD_FAST_BORROW(state)  1042 STORE_ATTR(error)
 41   reply.write(head(status, fields))
      1052 LOAD_FAST_BORROW(reply)  1054 LOAD_ATTR(write + NULL|self)  1074 LOAD_GLOBAL(head + NULL)
      1084 LOAD_FAST_BORROW(status)  1086 LOAD_FAST_BORROW(fields)  1088 CALL(2)  1096 CALL(1)
      1104 POP_TOP
 42   await reply.drain()
      1106 LOAD_FAST_BORROW(reply)  1108 LOAD_ATTR(drain + NULL|self)  1128 CALL(0)
      1136 GET_AWAITABLE(0)  1138 LOAD_CONST(None)
 42   await reply.drain()
      1140 SEND(to 1150)  1144 YIELD_VALUE(1)  1146 RESUME(3)  1148 JUMP_BACKWARD_NO_INTERRUPT(to 1140)
 42   await reply.drain()
      1150 END_SEND  1152 POP_TOP
 43   if int(code) not in (204, 304):
      1154 LOAD_GLOBAL(int + NULL)  1164 LOAD_FAST_BORROW(code)  1166 CALL(1)  1174 LOAD_CONST((204, 304))
      1176 CONTAINS_OP(not in)  1180 POP_JUMP_IF_FALSE(to 1226)  1184 NOT_TAKEN
 44   await copy_body(source, reply, size)
      1186 LOAD_GLOBAL(copy_body + NULL)  1196 LOAD_FAST_BORROW_LOAD_FAST_BORROW(source, reply)
      1198 LOAD_FAST_BORROW(size)  1200 CALL(3)  1208 GET_AWAITABLE(0)  1210 LOAD_CONST(None)
 44   await copy_body(source, reply, size)
      1212 SEND(to 1222)  1216 YIELD_VALUE(1)  1218 RESUME(3)  1220 JUMP_BACKWARD_NO_INTERRUPT(to 1212)
 44   await copy_body(source, reply, size)
      1222 END_SEND  1224 POP_TOP
 46   upstream.close()
      1226 LOAD_FAST_BORROW(upstream)  1228 LOAD_ATTR(close + NULL|self)  1248 CALL(0)
      1256 POP_TOP  1258 LOAD_CONST(None)  1260 RETURN_VALUE
 16   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      1262 CLEANUP_THROW  1264 EXTENDED_ARG(2)  1266 JUMP_BACKWARD_NO_INTERRUPT(to 62)
  -   (compiler-generated)
      1268 SWAP(2)  1270 POP_TOP
 20   hosts = [v for k, v in headers if k == b"host"]
      1272 SWAP(3)  1274 STORE_FAST(v)  1276 STORE_FAST(k)  1278 RERAISE(0)
 29   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      1280 CLEANUP_THROW  1282 EXTENDED_ARG(1)  1284 JUMP_BACKWARD_NO_INTERRUPT(to 554)
 32   await upstream.drain()
      1286 CLEANUP_THROW  1288 EXTENDED_ARG(1)  1290 JUMP_BACKWARD_NO_INTERRUPT(to 662)
 34   await copy_body(client, upstream, length or 0)
      1292 CLEANUP_THROW  1294 EXTENDED_ARG(1)  1296 JUMP_BACKWARD_NO_INTERRUPT(to 738)
 36   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      1298 CLEANUP_THROW  1300 JUMP_BACKWARD_NO_INTERRUPT(to 812)
 42   await reply.drain()
      1302 CLEANUP_THROW  1304 JUMP_BACKWARD_NO_INTERRUPT(to 1150)
 44   await copy_body(source, reply, size)
      1306 CLEANUP_THROW  1308 JUMP_BACKWARD_NO_INTERRUPT(to 1222)
  -   (compiler-generated)
      1310 PUSH_EXC_INFO
 46   upstream.close()
      1312 LOAD_FAST(upstream)  1314 LOAD_ATTR(close + NULL|self)  1334 CALL(0)  1342 POP_TOP
      1344 RERAISE(0)
  -   (compiler-generated)
      1346 COPY(3)  1348 POP_EXCEPT  1350 RERAISE(1)  1352 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      1354 RERAISE(1)
```

#### `handle`

```text
 49   async def handle(client, reply, routes, timeout):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 50   state = SimpleNamespace(error=400, port=None)
      6 LOAD_GLOBAL(SimpleNamespace + NULL)  16 LOAD_CONST(400)  18 LOAD_CONST(None)
      20 LOAD_CONST(('error', 'port'))  22 CALL_KW(2)  30 STORE_FAST(state)
 51   try:
      32 NOP
 52   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      34 LOAD_GLOBAL(asyncio)  44 LOAD_ATTR(wait_for)  64 PUSH_NULL  66 LOAD_GLOBAL(exchange + NULL)
      76 LOAD_FAST_BORROW_LOAD_FAST_BORROW(client, reply)  78 LOAD_FAST_BORROW_LOAD_FAST_BORROW(routes, state)
      80 CALL(4)  88 LOAD_FAST_BORROW(timeout)  90 CALL(2)  98 GET_AWAITABLE(0)  100 LOAD_CONST(None)
 52   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      102 SEND(to 112)  106 YIELD_VALUE(1)  108 RESUME(3)  110 JUMP_BACKWARD_NO_INTERRUPT(to 102)
 52   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      112 END_SEND  114 POP_TOP
 58   if state.port is not None:
      116 LOAD_FAST_BORROW(state)  118 LOAD_ATTR(port)  138 POP_JUMP_IF_NONE(to 198)
      142 NOT_TAKEN
 59   routes.finish(state.port)
      144 LOAD_FAST_BORROW(routes)  146 LOAD_ATTR(finish + NULL|self)  166 LOAD_FAST_BORROW(state)
      168 LOAD_ATTR(port)  188 CALL(1)  196 POP_TOP
 60   reply.close()
      198 LOAD_FAST_BORROW(reply)  200 LOAD_ATTR(close + NULL|self)  220 CALL(0)  228 POP_TOP
      230 LOAD_CONST(None)  232 RETURN_VALUE
 52   await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
      234 CLEANUP_THROW  236 JUMP_BACKWARD_NO_INTERRUPT(to 112)
  -   (compiler-generated)
      238 PUSH_EXC_INFO
 53   except (OSError, EOFError, ValueError, asyncio.LimitOverrunError, asyncio.TimeoutError) as error:
      240 LOAD_GLOBAL(OSError)  250 LOAD_GLOBAL(EOFError)  260 LOAD_GLOBAL(ValueError)
      270 LOAD_GLOBAL(asyncio)  280 LOAD_ATTR(LimitOverrunError)  300 LOAD_GLOBAL(asyncio)
      310 LOAD_ATTR(TimeoutError)  330 BUILD_TUPLE(5)  332 CHECK_EXC_MATCH  334 POP_JUMP_IF_FALSE(to 622)
      338 NOT_TAKEN  340 STORE_FAST(error)
 54   if state.error and not reply.is_closing():
      342 LOAD_FAST(state)  344 LOAD_ATTR(error)  364 TO_BOOL  372 POP_JUMP_IF_FALSE(to 604)
      376 NOT_TAKEN  378 LOAD_FAST(reply)  380 LOAD_ATTR(is_closing + NULL|self)  400 CALL(0)
      408 TO_BOOL  416 POP_JUMP_IF_TRUE(to 604)  420 NOT_TAKEN
 55   code = 504 if isinstance(error, asyncio.TimeoutError) else state.error
      422 LOAD_GLOBAL(isinstance + NULL)  432 LOAD_FAST(error)  434 LOAD_GLOBAL(asyncio)
      444 LOAD_ATTR(TimeoutError)  464 CALL(2)  472 TO_BOOL  480 POP_JUMP_IF_FALSE(to 490)
      484 NOT_TAKEN  486 LOAD_CONST(504)  488 JUMP_FORWARD(to 512)
 55   code = 504 if isinstance(error, asyncio.TimeoutError) else state.error
      490 LOAD_FAST(state)  492 LOAD_ATTR(error)
 55   code = 504 if isinstance(error, asyncio.TimeoutError) else state.error
      512 STORE_FAST(code)
 56   reply.write(head(f"HTTP/1.1 {code} Error".encode(), []))
      514 LOAD_FAST(reply)  516 LOAD_ATTR(write + NULL|self)  536 LOAD_GLOBAL(head + NULL)
      546 LOAD_CONST('HTTP/1.1 ')  548 LOAD_FAST(code)  550 FORMAT_SIMPLE  552 LOAD_CONST(' Error')
      554 BUILD_STRING(3)  556 LOAD_ATTR(encode + NULL|self)  576 CALL(0)  584 BUILD_LIST(0)
      586 CALL(2)  594 CALL(1)  602 POP_TOP
  -   (compiler-generated)
      604 POP_EXCEPT  606 LOAD_CONST(None)  608 STORE_FAST(error)  610 DELETE_FAST(error)
      612 JUMP_BACKWARD_NO_INTERRUPT(to 116)  614 LOAD_CONST(None)  616 STORE_FAST(error)
      618 DELETE_FAST(error)  620 RERAISE(1)
 53   except (OSError, EOFError, ValueError, asyncio.LimitOverrunError, asyncio.TimeoutError) as error:
      622 RERAISE(0)
  -   (compiler-generated)
      624 COPY(3)  626 POP_EXCEPT  628 RERAISE(1)  630 PUSH_EXC_INFO
 58   if state.port is not None:
      632 LOAD_FAST(state)  634 LOAD_ATTR(port)  654 POP_JUMP_IF_NONE(to 714)  658 NOT_TAKEN
 59   routes.finish(state.port)
      660 LOAD_FAST(routes)  662 LOAD_ATTR(finish + NULL|self)  682 LOAD_FAST(state)
      684 LOAD_ATTR(port)  704 CALL(1)  712 POP_TOP
 60   reply.close()
      714 LOAD_FAST(reply)  716 LOAD_ATTR(close + NULL|self)  736 CALL(0)  744 POP_TOP
      746 RERAISE(0)
  -   (compiler-generated)
      748 COPY(3)  750 POP_EXCEPT  752 RERAISE(1)  754 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      756 RERAISE(1)
```

#### `listen`

```text
 63   async def listen(routes, port=0, timeout=5):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 64   handler = partial(handle, routes=routes, timeout=timeout)
      6 LOAD_GLOBAL(partial + NULL)  16 LOAD_GLOBAL(handle)  26 LOAD_FAST_BORROW_LOAD_FAST_BORROW(routes, timeout)
      28 LOAD_CONST(('routes', 'timeout'))  30 CALL_KW(3)  38 STORE_FAST(handler)
 65   return await asyncio.start_server(handler, HOST, port, limit=16384)
      40 LOAD_GLOBAL(asyncio)  50 LOAD_ATTR(start_server)  70 PUSH_NULL  72 LOAD_FAST_BORROW(handler)
      74 LOAD_GLOBAL(HOST)  84 LOAD_FAST_BORROW(port)  86 LOAD_CONST(16384)  88 LOAD_CONST(('limit',))
      90 CALL_KW(4)  98 GET_AWAITABLE(0)  100 LOAD_CONST(None)
 65   return await asyncio.start_server(handler, HOST, port, limit=16384)
      102 SEND(to 112)  106 YIELD_VALUE(1)  108 RESUME(3)  110 JUMP_BACKWARD_NO_INTERRUPT(to 102)
 65   return await asyncio.start_server(handler, HOST, port, limit=16384)
      112 END_SEND  114 RETURN_VALUE  116 CLEANUP_THROW  118 JUMP_BACKWARD_NO_INTERRUPT(to 112)
  -   (compiler-generated)
      120 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  122 RERAISE(1)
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
 23   async def serve(args):
      84 LOAD_CONST(serve)  86 MAKE_FUNCTION  88 STORE_NAME(serve)
 32   if __name__ == "__main__":
      90 LOAD_NAME(__name__)  92 LOAD_CONST('__main__')  94 COMPARE_OP(bool(==))  98 POP_JUMP_IF_FALSE(to 376)
      102 NOT_TAKEN
 33   parser = argparse.ArgumentParser()
      104 LOAD_NAME(argparse)  106 LOAD_ATTR(ArgumentParser)  126 PUSH_NULL  128 CALL(0)
      136 STORE_NAME(parser)
 34   parser.add_argument("service")
      138 LOAD_NAME(parser)  140 LOAD_ATTR(add_argument + NULL|self)  160 LOAD_CONST('service')
      162 CALL(1)  170 POP_TOP
 35   parser.add_argument("--db", default="cluster.db")
      172 LOAD_NAME(parser)  174 LOAD_ATTR(add_argument + NULL|self)  194 LOAD_CONST('--db')
      196 LOAD_CONST('cluster.db')  198 LOAD_CONST(('default',))  200 CALL_KW(2)  208 POP_TOP
 36   parser.add_argument("--policy", choices=["round", "sticky", "least"], default="round")
      210 LOAD_NAME(parser)  212 LOAD_ATTR(add_argument + NULL|self)  232 LOAD_CONST('--policy')
      234 BUILD_LIST(0)  236 LOAD_CONST(('round', 'sticky', 'least'))  238 LIST_EXTEND(1)
      240 LOAD_CONST('round')  242 LOAD_CONST(('choices', 'default'))  244 CALL_KW(3)
      252 POP_TOP
 37   parser.add_argument("--port", type=int, default=8080)
      254 LOAD_NAME(parser)  256 LOAD_ATTR(add_argument + NULL|self)  276 LOAD_CONST('--port')
      278 LOAD_NAME(int)  280 LOAD_CONST(8080)  282 LOAD_CONST(('type', 'default'))
      284 CALL_KW(3)  292 POP_TOP
 38   try:
      294 NOP
 39   asyncio.run(serve(parser.parse_args()))
      296 LOAD_NAME(asyncio)  298 LOAD_ATTR(run)  318 PUSH_NULL  320 LOAD_NAME(serve)
      322 PUSH_NULL  324 LOAD_NAME(parser)  326 LOAD_ATTR(parse_args + NULL|self)
      346 CALL(0)  354 CALL(1)  362 CALL(1)  370 POP_TOP  372 LOAD_CONST(None)  374 RETURN_VALUE
 32   if __name__ == "__main__":
      376 LOAD_CONST(None)  378 RETURN_VALUE
  -   (compiler-generated)
      380 PUSH_EXC_INFO
 40   except KeyboardInterrupt:
      382 LOAD_NAME(KeyboardInterrupt)  384 CHECK_EXC_MATCH  386 POP_JUMP_IF_FALSE(to 400)
      390 NOT_TAKEN  392 POP_TOP
 41   pass
      394 POP_EXCEPT  396 LOAD_CONST(None)  398 RETURN_VALUE
 40   except KeyboardInterrupt:
      400 RERAISE(0)
  -   (compiler-generated)
      402 COPY(3)  404 POP_EXCEPT  406 RERAISE(1)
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
 23   async def serve(args):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 24   routes = Routes(args.policy)
      6 LOAD_GLOBAL(Routes + NULL)  16 LOAD_FAST_BORROW(args)  18 LOAD_ATTR(policy)
      38 CALL(1)  46 STORE_FAST(routes)
 25   async with await listen(routes, args.port) as server:
      48 LOAD_GLOBAL(listen + NULL)  58 LOAD_FAST_BORROW_LOAD_FAST_BORROW(routes, args)
      60 LOAD_ATTR(port)  80 CALL(2)  88 GET_AWAITABLE(0)  90 LOAD_CONST(None)
 25   async with await listen(routes, args.port) as server:
      92 SEND(to 102)  96 YIELD_VALUE(1)  98 RESUME(3)  100 JUMP_BACKWARD_NO_INTERRUPT(to 92)
 25   async with await listen(routes, args.port) as server:
      102 END_SEND  104 COPY(1)  106 LOAD_SPECIAL(__aexit__)  108 SWAP(2)  110 SWAP(3)
      112 LOAD_SPECIAL(__aenter__)  114 CALL(0)  122 GET_AWAITABLE(1)  124 LOAD_CONST(None)
 25   async with await listen(routes, args.port) as server:
      126 SEND(to 136)  130 YIELD_VALUE(1)  132 RESUME(3)  134 JUMP_BACKWARD_NO_INTERRUPT(to 126)
 25   async with await listen(routes, args.port) as server:
      136 END_SEND  138 STORE_FAST(server)
 26   print(server.sockets[0].getsockname()[1], flush=True)
      140 LOAD_GLOBAL(print + NULL)  150 LOAD_FAST_BORROW(server)  152 LOAD_ATTR(sockets)
      172 LOAD_SMALL_INT(0)  174 BINARY_OP([])  186 LOAD_ATTR(getsockname + NULL|self)
      206 CALL(0)  214 LOAD_SMALL_INT(1)  216 BINARY_OP([])  228 LOAD_CONST(True)  230 LOAD_CONST(('flush',))
      232 CALL_KW(2)  240 POP_TOP
 27   while True:
      242 NOP
 28   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      244 LOAD_FAST(routes)  246 LOAD_ATTR(update + NULL|self)  266 LOAD_GLOBAL(asyncio)
      276 LOAD_ATTR(to_thread)  296 PUSH_NULL  298 LOAD_GLOBAL(ready)  308 LOAD_FAST_BORROW(args)
      310 LOAD_ATTR(db)  330 LOAD_FAST_BORROW(args)  332 LOAD_ATTR(service)  352 CALL(3)
      360 GET_AWAITABLE(0)  362 LOAD_CONST(None)
 28   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      364 SEND(to 374)  368 YIELD_VALUE(1)  370 RESUME(3)  372 JUMP_BACKWARD_NO_INTERRUPT(to 364)
 28   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      374 END_SEND  376 CALL(1)  384 POP_TOP
 29   await asyncio.sleep(0.1)
      386 LOAD_GLOBAL(asyncio)  396 LOAD_ATTR(sleep)  416 PUSH_NULL  418 LOAD_CONST(0.1)
      420 CALL(1)  428 GET_AWAITABLE(0)  430 LOAD_CONST(None)
 29   await asyncio.sleep(0.1)
      432 SEND(to 442)  436 YIELD_VALUE(1)  438 RESUME(3)  440 JUMP_BACKWARD_NO_INTERRUPT(to 432)
 29   await asyncio.sleep(0.1)
      442 END_SEND  444 POP_TOP  446 JUMP_BACKWARD(to 242)
 25   async with await listen(routes, args.port) as server:
      450 CLEANUP_THROW  452 JUMP_BACKWARD_NO_INTERRUPT(to 102)  454 CLEANUP_THROW
      456 JUMP_BACKWARD_NO_INTERRUPT(to 136)
 28   routes.update(await asyncio.to_thread(ready, args.db, args.service))
      458 CLEANUP_THROW  460 JUMP_BACKWARD_NO_INTERRUPT(to 374)
 29   await asyncio.sleep(0.1)
      462 CLEANUP_THROW  464 JUMP_BACKWARD_NO_INTERRUPT(to 442)
 25   async with await listen(routes, args.port) as server:
      466 PUSH_EXC_INFO  468 WITH_EXCEPT_START  470 GET_AWAITABLE(2)  472 LOAD_CONST(None)
 25   async with await listen(routes, args.port) as server:
      474 SEND(to 486)  478 YIELD_VALUE(1)  480 RESUME(3)  482 JUMP_BACKWARD_NO_INTERRUPT(to 474)
      484 CLEANUP_THROW
 25   async with await listen(routes, args.port) as server:
      486 END_SEND  488 TO_BOOL  496 POP_JUMP_IF_TRUE(to 504)  500 NOT_TAKEN  502 RERAISE(2)
 25   async with await listen(routes, args.port) as server:
      504 POP_TOP  506 POP_EXCEPT  508 POP_TOP  510 POP_TOP  512 POP_TOP  514 LOAD_CONST(None)
      516 RETURN_VALUE
  -   (compiler-generated)
      518 COPY(3)  520 POP_EXCEPT  522 RERAISE(1)  524 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      526 RERAISE(1)
```

### `minikube_py/bench.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import asyncio
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(asyncio)  8 STORE_NAME(asyncio)
  2   import select
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(select)  16 STORE_NAME(select)
  3   import selectors
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(selectors)  24 STORE_NAME(selectors)
  4   import sys
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(sys)  32 STORE_NAME(sys)
  5   import time
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(time)  40 STORE_NAME(time)
  6   from contextlib import ExitStack
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(('ExitStack',))  46 IMPORT_NAME(contextlib)
      48 IMPORT_FROM(ExitStack)  50 STORE_NAME(ExitStack)  52 POP_TOP
  7   from minikube_py.proxy.routing import Routes
      54 LOAD_SMALL_INT(0)  56 LOAD_CONST(('Routes',))  58 IMPORT_NAME(minikube_py.proxy.routing)
      60 IMPORT_FROM(Routes)  62 STORE_NAME(Routes)  64 POP_TOP
  9   from minikube_py.agent.process import spawn, stop
      66 LOAD_SMALL_INT(0)  68 LOAD_CONST(('spawn', 'stop'))  70 IMPORT_NAME(minikube_py.agent.process)
      72 IMPORT_FROM(spawn)  74 STORE_NAME(spawn)  76 IMPORT_FROM(stop)  78 STORE_NAME(stop)
      80 POP_TOP
 10   from minikube_py.proxy.server import listen
      82 LOAD_SMALL_INT(0)  84 LOAD_CONST(('listen',))  86 IMPORT_NAME(minikube_py.proxy.server)
      88 IMPORT_FROM(listen)  90 STORE_NAME(listen)  92 POP_TOP
 13   async def exercise(workers):
      94 LOAD_CONST(exercise)  96 MAKE_FUNCTION  98 STORE_NAME(exercise)
 36   def main():
      100 LOAD_CONST(main)  102 MAKE_FUNCTION  104 STORE_NAME(main)
 50   if __name__ == "__main__":
      106 LOAD_NAME(__name__)  108 LOAD_CONST('__main__')  110 COMPARE_OP(bool(==))
      114 POP_JUMP_IF_FALSE(to 138)  118 NOT_TAKEN
 51   main()
      120 LOAD_NAME(main)  122 PUSH_NULL  124 CALL(0)  132 POP_TOP  134 LOAD_CONST(None)
      136 RETURN_VALUE
 50   if __name__ == "__main__":
      138 LOAD_CONST(None)  140 RETURN_VALUE
```

#### `exercise`

```text
 13   async def exercise(workers):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 14   routes = Routes()
      6 LOAD_GLOBAL(Routes + NULL)  16 CALL(0)  24 STORE_FAST(routes)
 15   routes.update(list(workers.values()))
      26 LOAD_FAST_BORROW(routes)  28 LOAD_ATTR(update + NULL|self)  48 LOAD_GLOBAL(list + NULL)
      58 LOAD_FAST_BORROW(workers)  60 LOAD_ATTR(values + NULL|self)  80 CALL(0)  88 CALL(1)
      96 CALL(1)  104 POP_TOP
 16   async with await listen(routes, timeout=10) as server:
      106 LOAD_GLOBAL(listen + NULL)  116 LOAD_FAST_BORROW(routes)  118 LOAD_SMALL_INT(10)
      120 LOAD_CONST(('timeout',))  122 CALL_KW(2)  130 GET_AWAITABLE(0)  132 LOAD_CONST(None)
 16   async with await listen(routes, timeout=10) as server:
      134 SEND(to 144)  138 YIELD_VALUE(1)  140 RESUME(3)  142 JUMP_BACKWARD_NO_INTERRUPT(to 134)
 16   async with await listen(routes, timeout=10) as server:
      144 END_SEND  146 COPY(1)  148 LOAD_SPECIAL(__aexit__)  150 SWAP(2)  152 SWAP(3)
      154 LOAD_SPECIAL(__aenter__)  156 CALL(0)  164 GET_AWAITABLE(1)  166 LOAD_CONST(None)
 16   async with await listen(routes, timeout=10) as server:
      168 SEND(to 178)  172 YIELD_VALUE(1)  174 RESUME(3)  176 JUMP_BACKWARD_NO_INTERRUPT(to 168)
 16   async with await listen(routes, timeout=10) as server:
      178 END_SEND  180 STORE_FAST(server)
 17   address = server.sockets[0].getsockname()
      182 LOAD_FAST_BORROW(server)  184 LOAD_ATTR(sockets)  204 LOAD_SMALL_INT(0)
      206 BINARY_OP([])  218 LOAD_ATTR(getsockname + NULL|self)  238 CALL(0)  246 STORE_FAST(address)
 18   _, slow = await asyncio.open_connection(*address)
      248 LOAD_GLOBAL(asyncio)  258 LOAD_ATTR(open_connection)  278 PUSH_NULL  280 LOAD_FAST_BORROW(address)
      282 PUSH_NULL  284 CALL_FUNCTION_EX  286 GET_AWAITABLE(0)  288 LOAD_CONST(None)
 18   _, slow = await asyncio.open_connection(*address)
      290 SEND(to 300)  294 YIELD_VALUE(1)  296 RESUME(3)  298 JUMP_BACKWARD_NO_INTERRUPT(to 290)
 18   _, slow = await asyncio.open_connection(*address)
      300 END_SEND  302 UNPACK_SEQUENCE(2)  306 STORE_FAST_STORE_FAST(_, slow)
 19   try:
      308 NOP
 20   slow.write(b"GET / HTTP/1.1\r\n")
      310 LOAD_FAST_BORROW(slow)  312 LOAD_ATTR(write + NULL|self)  332 LOAD_CONST(b'GET / HTTP/1.1\r\n')
      334 CALL(1)  342 POP_TOP
 21   for count in [20] + [100] * 9:
      344 LOAD_SMALL_INT(20)  346 BUILD_LIST(1)  348 LOAD_SMALL_INT(100)  350 BUILD_LIST(1)
      352 LOAD_SMALL_INT(9)  354 BINARY_OP(*)  366 BINARY_OP(+)  378 GET_ITER
 21   for count in [20] + [100] * 9:
      380 EXTENDED_ARG(1)  382 FOR_ITER(to 932)  386 STORE_FAST(count)
 22   start = time.perf_counter_ns()
      388 LOAD_GLOBAL(time)  398 LOAD_ATTR(perf_counter_ns)  418 PUSH_NULL  420 CALL(0)
      428 STORE_FAST(start)
 23   for expected in list(workers) * (count // 2):
      430 LOAD_GLOBAL(list + NULL)  440 LOAD_FAST_BORROW(workers)  442 CALL(1)  450 LOAD_FAST_BORROW(count)
      452 LOAD_SMALL_INT(2)  454 BINARY_OP(//)  466 BINARY_OP(*)  478 GET_ITER
 23   for expected in list(workers) * (count // 2):
      480 FOR_ITER(to 846)  484 STORE_FAST(expected)
 24   reader, writer = await asyncio.open_connection(*address)
      486 LOAD_GLOBAL(asyncio)  496 LOAD_ATTR(open_connection)  516 PUSH_NULL  518 LOAD_FAST_BORROW(address)
      520 PUSH_NULL  522 CALL_FUNCTION_EX  524 GET_AWAITABLE(0)  526 LOAD_CONST(None)
 24   reader, writer = await asyncio.open_connection(*address)
      528 SEND(to 538)  532 YIELD_VALUE(1)  534 RESUME(3)  536 JUMP_BACKWARD_NO_INTERRUPT(to 528)
 24   reader, writer = await asyncio.open_connection(*address)
      538 END_SEND  540 UNPACK_SEQUENCE(2)  544 STORE_FAST_STORE_FAST(reader, writer)
 25   writer.write(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
      546 LOAD_FAST_BORROW(writer)  548 LOAD_ATTR(write + NULL|self)  568 LOAD_CONST(b'GET / HTTP/1.1\r\nHost: localhost\r\n\r\n')
      570 CALL(1)  578 POP_TOP
 26   reply = await asyncio.wait_for(reader.read(), 2)
      580 LOAD_GLOBAL(asyncio)  590 LOAD_ATTR(wait_for)  610 PUSH_NULL  612 LOAD_FAST_BORROW(reader)
      614 LOAD_ATTR(read + NULL|self)  634 CALL(0)  642 LOAD_SMALL_INT(2)  644 CALL(2)
      652 GET_AWAITABLE(0)  654 LOAD_CONST(None)
 26   reply = await asyncio.wait_for(reader.read(), 2)
      656 SEND(to 666)  660 YIELD_VALUE(1)  662 RESUME(3)  664 JUMP_BACKWARD_NO_INTERRUPT(to 656)
 26   reply = await asyncio.wait_for(reader.read(), 2)
      666 END_SEND  668 STORE_FAST(reply)
 27   writer.close()
      670 LOAD_FAST_BORROW(writer)  672 LOAD_ATTR(close + NULL|self)  692 CALL(0)
      700 POP_TOP
 28   status, _, body = reply.partition(b"\r\n\r\n")
      702 LOAD_FAST_BORROW(reply)  704 LOAD_ATTR(partition + NULL|self)  724 LOAD_CONST(b'\r\n\r\n')
      726 CALL(1)  734 UNPACK_SEQUENCE(3)  738 STORE_FAST_STORE_FAST(status, _)  740 STORE_FAST(body)
 29   if not status.startswith(b"HTTP/1.0 200 ") or int(body) != expected:
      742 LOAD_FAST_BORROW(status)  744 LOAD_ATTR(startswith + NULL|self)  764 LOAD_CONST(b'HTTP/1.0 200 ')
      766 CALL(1)  774 TO_BOOL  782 POP_JUMP_IF_FALSE(to 824)  786 NOT_TAKEN  788 LOAD_GLOBAL(int + NULL)
      798 LOAD_FAST_BORROW(body)  800 CALL(1)  808 LOAD_FAST_BORROW(expected)  810 COMPARE_OP(bool(!=))
      814 POP_JUMP_IF_TRUE(to 824)  818 NOT_TAKEN  820 JUMP_BACKWARD(to 480)
 30   raise RuntimeError(reply)
      824 LOAD_GLOBAL(RuntimeError + NULL)  834 LOAD_FAST_BORROW(reply)  836 CALL(1)
      844 RAISE_VARARGS(1)
 23   for expected in list(workers) * (count // 2):
      846 END_FOR  848 POP_ITER
 31   print(count, time.perf_counter_ns() - start)
      850 LOAD_GLOBAL(print + NULL)  860 LOAD_FAST_BORROW(count)  862 LOAD_GLOBAL(time)
      872 LOAD_ATTR(perf_counter_ns)  892 PUSH_NULL  894 CALL(0)  902 LOAD_FAST_BORROW(start)
      904 BINARY_OP(-)  916 CALL(2)  924 POP_TOP  926 EXTENDED_ARG(1)  928 JUMP_BACKWARD(to 380)
 21   for count in [20] + [100] * 9:
      932 END_FOR  934 POP_ITER
 33   slow.close()
      936 LOAD_FAST_BORROW(slow)  938 LOAD_ATTR(close + NULL|self)  958 CALL(0)  966 POP_TOP
 16   async with await listen(routes, timeout=10) as server:
      968 LOAD_CONST(None)  970 LOAD_CONST(None)  972 LOAD_CONST(None)  974 CALL(3)
      982 GET_AWAITABLE(2)  984 LOAD_CONST(None)
 16   async with await listen(routes, timeout=10) as server:
      986 SEND(to 996)  990 YIELD_VALUE(1)  992 RESUME(3)  994 JUMP_BACKWARD_NO_INTERRUPT(to 986)
 16   async with await listen(routes, timeout=10) as server:
      996 END_SEND  998 POP_TOP  1000 LOAD_CONST(None)  1002 RETURN_VALUE  1004 CLEANUP_THROW
      1006 EXTENDED_ARG(1)  1008 JUMP_BACKWARD_NO_INTERRUPT(to 144)  1010 CLEANUP_THROW
      1012 EXTENDED_ARG(1)  1014 JUMP_BACKWARD_NO_INTERRUPT(to 178)
 18   _, slow = await asyncio.open_connection(*address)
      1016 CLEANUP_THROW  1018 EXTENDED_ARG(1)  1020 JUMP_BACKWARD_NO_INTERRUPT(to 300)
 24   reader, writer = await asyncio.open_connection(*address)
      1022 CLEANUP_THROW  1024 JUMP_BACKWARD_NO_INTERRUPT(to 538)
 26   reply = await asyncio.wait_for(reader.read(), 2)
      1026 CLEANUP_THROW  1028 JUMP_BACKWARD_NO_INTERRUPT(to 666)
  -   (compiler-generated)
      1030 PUSH_EXC_INFO
 33   slow.close()
      1032 LOAD_FAST(slow)  1034 LOAD_ATTR(close + NULL|self)  1054 CALL(0)  1062 POP_TOP
      1064 RERAISE(0)
  -   (compiler-generated)
      1066 COPY(3)  1068 POP_EXCEPT  1070 RERAISE(1)
 16   async with await listen(routes, timeout=10) as server:
      1072 CLEANUP_THROW  1074 JUMP_BACKWARD_NO_INTERRUPT(to 996)  1076 PUSH_EXC_INFO
      1078 WITH_EXCEPT_START  1080 GET_AWAITABLE(2)  1082 LOAD_CONST(None)
 16   async with await listen(routes, timeout=10) as server:
      1084 SEND(to 1096)  1088 YIELD_VALUE(1)  1090 RESUME(3)  1092 JUMP_BACKWARD_NO_INTERRUPT(to 1084)
      1094 CLEANUP_THROW
 16   async with await listen(routes, timeout=10) as server:
      1096 END_SEND  1098 TO_BOOL  1106 POP_JUMP_IF_TRUE(to 1114)  1110 NOT_TAKEN  1112 RERAISE(2)
 16   async with await listen(routes, timeout=10) as server:
      1114 POP_TOP  1116 POP_EXCEPT  1118 POP_TOP  1120 POP_TOP  1122 POP_TOP  1124 LOAD_CONST(None)
      1126 RETURN_VALUE
  -   (compiler-generated)
      1128 COPY(3)  1130 POP_EXCEPT  1132 RERAISE(1)  1134 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      1136 RERAISE(1)
```

#### `main`

```text
 36   def main():
      0 RESUME(0)
 37   workers = {}
      2 BUILD_MAP(0)  4 STORE_FAST(workers)
 38   with ExitStack() as stack:
      6 LOAD_GLOBAL(ExitStack + NULL)  16 CALL(0)  24 COPY(1)  26 LOAD_SPECIAL(__exit__)
      28 SWAP(2)  30 SWAP(3)  32 LOAD_SPECIAL(__enter__)  34 CALL(0)  42 STORE_FAST(stack)
 39   for _ in range(2):
      44 LOAD_GLOBAL(range + NULL)  54 LOAD_SMALL_INT(2)  56 CALL(1)  64 GET_ITER
 39   for _ in range(2):
      66 FOR_ITER(to 372)  70 STORE_FAST(_)
 40   pid, output = spawn([sys.executable, "-m", "minikube_py.demo_svc.worker"])
      72 LOAD_GLOBAL(spawn + NULL)  82 LOAD_GLOBAL(sys)  92 LOAD_ATTR(executable)
      112 LOAD_CONST('-m')  114 LOAD_CONST('minikube_py.demo_svc.worker')  116 BUILD_LIST(3)
      118 CALL(1)  126 UNPACK_SEQUENCE(2)  130 STORE_FAST_STORE_FAST(pid, output)
 41   stack.callback(stop, pid)
      132 LOAD_FAST_BORROW(stack)  134 LOAD_ATTR(callback + NULL|self)  154 LOAD_GLOBAL(stop)
      164 LOAD_FAST_BORROW(pid)  166 CALL(2)  174 POP_TOP
 42   with output:
      176 LOAD_FAST(output)  178 COPY(1)  180 LOAD_SPECIAL(__exit__)  182 SWAP(2)  184 SWAP(3)
      186 LOAD_SPECIAL(__enter__)  188 CALL(0)  196 POP_TOP
 43   if not select.select([output], [], [], 5)[0]:
      198 LOAD_GLOBAL(select)  208 LOAD_ATTR(select)  228 PUSH_NULL  230 LOAD_FAST_BORROW(output)
      232 BUILD_LIST(1)  234 BUILD_LIST(0)  236 BUILD_LIST(0)  238 LOAD_SMALL_INT(5)
      240 CALL(4)  248 LOAD_SMALL_INT(0)  250 BINARY_OP([])  262 TO_BOOL  270 POP_JUMP_IF_TRUE(to 298)
      274 NOT_TAKEN
 44   raise TimeoutError(pid)
      276 LOAD_GLOBAL(TimeoutError + NULL)  286 LOAD_FAST_BORROW(pid)  288 CALL(1)
      296 RAISE_VARARGS(1)
 45   workers[pid] = int(output.readline())
      298 LOAD_GLOBAL(int + NULL)  308 LOAD_FAST_BORROW(output)  310 LOAD_ATTR(readline + NULL|self)
      330 CALL(0)  338 CALL(1)  346 LOAD_FAST_BORROW_LOAD_FAST_BORROW(workers, pid)
      348 STORE_SUBSCR
 42   with output:
      352 LOAD_CONST(None)  354 LOAD_CONST(None)  356 LOAD_CONST(None)  358 CALL(3)
      366 POP_TOP  368 JUMP_BACKWARD(to 66)
 39   for _ in range(2):
      372 END_FOR  374 POP_ITER
 46   print(selectors.DefaultSelector.__name__, workers)
      376 LOAD_GLOBAL(print + NULL)  386 LOAD_GLOBAL(selectors)  396 LOAD_ATTR(DefaultSelector)
      416 LOAD_ATTR(__name__)  436 LOAD_FAST_BORROW(workers)  438 CALL(2)  446 POP_TOP
 47   asyncio.run(exercise(workers))
      448 LOAD_GLOBAL(asyncio)  458 LOAD_ATTR(run)  478 PUSH_NULL  480 LOAD_GLOBAL(exercise + NULL)
      490 LOAD_FAST_BORROW(workers)  492 CALL(1)  500 CALL(1)  508 POP_TOP
 38   with ExitStack() as stack:
      510 LOAD_CONST(None)  512 LOAD_CONST(None)  514 LOAD_CONST(None)  516 CALL(3)
      524 POP_TOP  526 LOAD_CONST(None)  528 RETURN_VALUE
 42   with output:
      530 PUSH_EXC_INFO  532 WITH_EXCEPT_START  534 TO_BOOL  542 POP_JUMP_IF_TRUE(to 550)
      546 NOT_TAKEN  548 RERAISE(2)
 42   with output:
      550 POP_TOP  552 POP_EXCEPT  554 POP_TOP  556 POP_TOP  558 POP_TOP  560 JUMP_BACKWARD(to 66)
  -   (compiler-generated)
      564 COPY(3)  566 POP_EXCEPT  568 RERAISE(1)
 38   with ExitStack() as stack:
      570 PUSH_EXC_INFO  572 WITH_EXCEPT_START  574 TO_BOOL  582 POP_JUMP_IF_TRUE(to 590)
      586 NOT_TAKEN  588 RERAISE(2)
 38   with ExitStack() as stack:
      590 POP_TOP  592 POP_EXCEPT  594 POP_TOP  596 POP_TOP  598 POP_TOP  600 LOAD_CONST(None)
      602 RETURN_VALUE
  -   (compiler-generated)
      604 COPY(3)  606 POP_EXCEPT  608 RERAISE(1)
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
  4   from minikube_py.proxy.routing import Routes
      30 LOAD_SMALL_INT(0)  32 LOAD_CONST(('Routes',))  34 IMPORT_NAME(minikube_py.proxy.routing)
      36 IMPORT_FROM(Routes)  38 STORE_NAME(Routes)  40 POP_TOP
  6   class ProxyTest(unittest.IsolatedAsyncioTestCase):
      42 LOAD_BUILD_CLASS  44 PUSH_NULL  46 LOAD_CONST(ProxyTest)  48 MAKE_FUNCTION
      50 LOAD_CONST('ProxyTest')  52 LOAD_NAME(unittest)  54 LOAD_ATTR(IsolatedAsyncioTestCase)
      74 CALL(3)  82 STORE_NAME(ProxyTest)  84 LOAD_CONST(None)  86 RETURN_VALUE
```

#### `ProxyTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  6   class ProxyTest(unittest.IsolatedAsyncioTestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('ProxyTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(6)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  7   async def test_unavailable(self):
      20 LOAD_CONST(test_unavailable)  22 MAKE_FUNCTION  24 STORE_NAME(test_unavailable)
 14   async def test_post(self):
      26 LOAD_CONST(test_post)  28 MAKE_FUNCTION  30 STORE_NAME(test_post)
 30   def test_sticky_removal(self):
      32 LOAD_CONST(test_sticky_removal)  34 MAKE_FUNCTION  36 STORE_NAME(test_sticky_removal)
      38 LOAD_CONST(())  40 STORE_NAME(__static_attributes__)  42 LOAD_FAST_BORROW(__classdict__)
      44 STORE_NAME(__classdictcell__)  46 LOAD_CONST(None)  48 RETURN_VALUE
```

#### `ProxyTest.test_unavailable`

```text
  7   async def test_unavailable(self):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
  8   async with await listen(Routes()) as server:
      6 LOAD_GLOBAL(listen + NULL)  16 LOAD_GLOBAL(Routes + NULL)  26 CALL(0)  34 CALL(1)
      42 GET_AWAITABLE(0)  44 LOAD_CONST(None)
  8   async with await listen(Routes()) as server:
      46 SEND(to 56)  50 YIELD_VALUE(1)  52 RESUME(3)  54 JUMP_BACKWARD_NO_INTERRUPT(to 46)
  8   async with await listen(Routes()) as server:
      56 END_SEND  58 COPY(1)  60 LOAD_SPECIAL(__aexit__)  62 SWAP(2)  64 SWAP(3)  66 LOAD_SPECIAL(__aenter__)
      68 CALL(0)  76 GET_AWAITABLE(1)  78 LOAD_CONST(None)
  8   async with await listen(Routes()) as server:
      80 SEND(to 90)  84 YIELD_VALUE(1)  86 RESUME(3)  88 JUMP_BACKWARD_NO_INTERRUPT(to 80)
  8   async with await listen(Routes()) as server:
      90 END_SEND  92 STORE_FAST(server)
  9   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      94 LOAD_GLOBAL(asyncio)  104 LOAD_ATTR(open_connection)  124 PUSH_NULL  126 LOAD_FAST_BORROW(server)
      128 LOAD_ATTR(sockets)  148 LOAD_SMALL_INT(0)  150 BINARY_OP([])  162 LOAD_ATTR(getsockname + NULL|self)
      182 CALL(0)  190 PUSH_NULL  192 CALL_FUNCTION_EX  194 GET_AWAITABLE(0)  196 LOAD_CONST(None)
  9   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      198 SEND(to 208)  202 YIELD_VALUE(1)  204 RESUME(3)  206 JUMP_BACKWARD_NO_INTERRUPT(to 198)
  9   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      208 END_SEND  210 UNPACK_SEQUENCE(2)  214 STORE_FAST_STORE_FAST(reader, writer)
 10   writer.write(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
      216 LOAD_FAST_BORROW(writer)  218 LOAD_ATTR(write + NULL|self)  238 LOAD_CONST(b'GET / HTTP/1.1\r\nHost: localhost\r\n\r\n')
      240 CALL(1)  248 POP_TOP
 11   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      250 LOAD_FAST(self)  252 LOAD_ATTR(assertTrue + NULL|self)  272 LOAD_GLOBAL(asyncio)
      282 LOAD_ATTR(wait_for)  302 PUSH_NULL  304 LOAD_FAST_BORROW(reader)  306 LOAD_ATTR(read + NULL|self)
      326 CALL(0)  334 LOAD_SMALL_INT(1)  336 CALL(2)  344 GET_AWAITABLE(0)  346 LOAD_CONST(None)
 11   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      348 SEND(to 358)  352 YIELD_VALUE(1)  354 RESUME(3)  356 JUMP_BACKWARD_NO_INTERRUPT(to 348)
 11   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      358 END_SEND  360 LOAD_ATTR(startswith + NULL|self)  380 LOAD_CONST(b'HTTP/1.1 503')
      382 CALL(1)  390 CALL(1)  398 POP_TOP
 12   writer.close()
      400 LOAD_FAST_BORROW(writer)  402 LOAD_ATTR(close + NULL|self)  422 CALL(0)
      430 POP_TOP
  8   async with await listen(Routes()) as server:
      432 LOAD_CONST(None)  434 LOAD_CONST(None)  436 LOAD_CONST(None)  438 CALL(3)
      446 GET_AWAITABLE(2)  448 LOAD_CONST(None)
  8   async with await listen(Routes()) as server:
      450 SEND(to 460)  454 YIELD_VALUE(1)  456 RESUME(3)  458 JUMP_BACKWARD_NO_INTERRUPT(to 450)
  8   async with await listen(Routes()) as server:
      460 END_SEND  462 POP_TOP  464 LOAD_CONST(None)  466 RETURN_VALUE  468 CLEANUP_THROW
      470 JUMP_BACKWARD_NO_INTERRUPT(to 56)  472 CLEANUP_THROW  474 JUMP_BACKWARD_NO_INTERRUPT(to 90)
  9   reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
      476 CLEANUP_THROW  478 JUMP_BACKWARD_NO_INTERRUPT(to 208)
 11   self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
      480 CLEANUP_THROW  482 JUMP_BACKWARD_NO_INTERRUPT(to 358)
  8   async with await listen(Routes()) as server:
      484 CLEANUP_THROW  486 JUMP_BACKWARD_NO_INTERRUPT(to 460)  488 PUSH_EXC_INFO
      490 WITH_EXCEPT_START  492 GET_AWAITABLE(2)  494 LOAD_CONST(None)
  8   async with await listen(Routes()) as server:
      496 SEND(to 508)  500 YIELD_VALUE(1)  502 RESUME(3)  504 JUMP_BACKWARD_NO_INTERRUPT(to 496)
      506 CLEANUP_THROW
  8   async with await listen(Routes()) as server:
      508 END_SEND  510 TO_BOOL  518 POP_JUMP_IF_TRUE(to 526)  522 NOT_TAKEN  524 RERAISE(2)
  8   async with await listen(Routes()) as server:
      526 POP_TOP  528 POP_EXCEPT  530 POP_TOP  532 POP_TOP  534 POP_TOP  536 LOAD_CONST(None)
      538 RETURN_VALUE
  -   (compiler-generated)
      540 COPY(3)  542 POP_EXCEPT  544 RERAISE(1)  546 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      548 RERAISE(1)
```

#### `ProxyTest.test_post`

```text
 14   async def test_post(self):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 15   async def echo(reader, writer):
      6 LOAD_CONST(echo)  8 MAKE_FUNCTION  10 STORE_FAST(echo)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      12 LOAD_GLOBAL(asyncio)  22 LOAD_ATTR(start_server)  42 PUSH_NULL  44 LOAD_FAST_BORROW(echo)
      46 LOAD_CONST('127.0.0.1')  48 LOAD_SMALL_INT(0)  50 CALL(3)  58 GET_AWAITABLE(0)
      60 LOAD_CONST(None)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      62 SEND(to 72)  66 YIELD_VALUE(1)  68 RESUME(3)  70 JUMP_BACKWARD_NO_INTERRUPT(to 62)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      72 END_SEND  74 COPY(1)  76 LOAD_SPECIAL(__aexit__)  78 SWAP(2)  80 SWAP(3)  82 LOAD_SPECIAL(__aenter__)
      84 CALL(0)  92 GET_AWAITABLE(1)  94 LOAD_CONST(None)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      96 SEND(to 106)  100 YIELD_VALUE(1)  102 RESUME(3)  104 JUMP_BACKWARD_NO_INTERRUPT(to 96)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      106 END_SEND  108 STORE_FAST(backend)
 21   routes = Routes("least")
      110 LOAD_GLOBAL(Routes + NULL)  120 LOAD_CONST('least')  122 CALL(1)  130 STORE_FAST(routes)
 22   routes.update([backend.sockets[0].getsockname()[1]])
      132 LOAD_FAST_BORROW(routes)  134 LOAD_ATTR(update + NULL|self)  154 LOAD_FAST_BORROW(backend)
      156 LOAD_ATTR(sockets)  176 LOAD_SMALL_INT(0)  178 BINARY_OP([])  190 LOAD_ATTR(getsockname + NULL|self)
      210 CALL(0)  218 LOAD_SMALL_INT(1)  220 BINARY_OP([])  232 BUILD_LIST(1)  234 CALL(1)
      242 POP_TOP
 23   async with await listen(routes) as proxy:
      244 LOAD_GLOBAL(listen + NULL)  254 LOAD_FAST_BORROW(routes)  256 CALL(1)  264 GET_AWAITABLE(0)
      266 LOAD_CONST(None)
 23   async with await listen(routes) as proxy:
      268 SEND(to 278)  272 YIELD_VALUE(1)  274 RESUME(3)  276 JUMP_BACKWARD_NO_INTERRUPT(to 268)
 23   async with await listen(routes) as proxy:
      278 END_SEND  280 COPY(1)  282 LOAD_SPECIAL(__aexit__)  284 SWAP(2)  286 SWAP(3)
      288 LOAD_SPECIAL(__aenter__)  290 CALL(0)  298 GET_AWAITABLE(1)  300 LOAD_CONST(None)
 23   async with await listen(routes) as proxy:
      302 SEND(to 312)  306 YIELD_VALUE(1)  308 RESUME(3)  310 JUMP_BACKWARD_NO_INTERRUPT(to 302)
 23   async with await listen(routes) as proxy:
      312 END_SEND  314 STORE_FAST(proxy)
 24   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      316 LOAD_GLOBAL(asyncio)  326 LOAD_ATTR(open_connection)  346 PUSH_NULL  348 LOAD_FAST_BORROW(proxy)
      350 LOAD_ATTR(sockets)  370 LOAD_SMALL_INT(0)  372 BINARY_OP([])  384 LOAD_ATTR(getsockname + NULL|self)
      404 CALL(0)  412 PUSH_NULL  414 CALL_FUNCTION_EX  416 GET_AWAITABLE(0)  418 LOAD_CONST(None)
 24   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      420 SEND(to 430)  424 YIELD_VALUE(1)  426 RESUME(3)  428 JUMP_BACKWARD_NO_INTERRUPT(to 420)
 24   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      430 END_SEND  432 UNPACK_SEQUENCE(2)  436 STORE_FAST_STORE_FAST(reader, writer)
 25   writer.write(b"POST / HTTP/1.1\r\nHost: local\r\nContent-Length: 3\r\n\r\nabc")
      438 LOAD_FAST_BORROW(writer)  440 LOAD_ATTR(write + NULL|self)  460 LOAD_CONST(b'POST / HTTP/1.1\r\nHost: local\r\nContent-Length: 3\r\n\r\nabc')
      462 CALL(1)  470 POP_TOP
 26   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      472 LOAD_FAST(self)  474 LOAD_ATTR(assertTrue + NULL|self)  494 LOAD_GLOBAL(asyncio)
      504 LOAD_ATTR(wait_for)  524 PUSH_NULL  526 LOAD_FAST_BORROW(reader)  528 LOAD_ATTR(read + NULL|self)
      548 CALL(0)  556 LOAD_SMALL_INT(2)  558 CALL(2)  566 GET_AWAITABLE(0)  568 LOAD_CONST(None)
 26   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      570 SEND(to 580)  574 YIELD_VALUE(1)  576 RESUME(3)  578 JUMP_BACKWARD_NO_INTERRUPT(to 570)
 26   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      580 END_SEND  582 LOAD_ATTR(endswith + NULL|self)  602 LOAD_CONST(b'3\r\nabc\r\n0\r\n\r\n')
      604 CALL(1)  612 CALL(1)  620 POP_TOP
 27   writer.close()
      622 LOAD_FAST_BORROW(writer)  624 LOAD_ATTR(close + NULL|self)  644 CALL(0)
      652 POP_TOP
 28   self.assertFalse(routes.active)
      654 LOAD_FAST_BORROW(self)  656 LOAD_ATTR(assertFalse + NULL|self)  676 LOAD_FAST_BORROW(routes)
      678 LOAD_ATTR(active)  698 CALL(1)  706 POP_TOP
 23   async with await listen(routes) as proxy:
      708 LOAD_CONST(None)  710 LOAD_CONST(None)  712 LOAD_CONST(None)  714 CALL(3)
      722 GET_AWAITABLE(2)  724 LOAD_CONST(None)
 23   async with await listen(routes) as proxy:
      726 SEND(to 736)  730 YIELD_VALUE(1)  732 RESUME(3)  734 JUMP_BACKWARD_NO_INTERRUPT(to 726)
 23   async with await listen(routes) as proxy:
      736 END_SEND  738 POP_TOP
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      740 LOAD_CONST(None)  742 LOAD_CONST(None)  744 LOAD_CONST(None)  746 CALL(3)
      754 GET_AWAITABLE(2)  756 LOAD_CONST(None)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      758 SEND(to 768)  762 YIELD_VALUE(1)  764 RESUME(3)  766 JUMP_BACKWARD_NO_INTERRUPT(to 758)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      768 END_SEND  770 POP_TOP  772 LOAD_CONST(None)  774 RETURN_VALUE  776 CLEANUP_THROW
      778 EXTENDED_ARG(1)  780 JUMP_BACKWARD_NO_INTERRUPT(to 72)  782 CLEANUP_THROW
      784 EXTENDED_ARG(1)  786 JUMP_BACKWARD_NO_INTERRUPT(to 106)
 23   async with await listen(routes) as proxy:
      788 CLEANUP_THROW  790 EXTENDED_ARG(1)  792 JUMP_BACKWARD_NO_INTERRUPT(to 278)
      794 CLEANUP_THROW  796 JUMP_BACKWARD_NO_INTERRUPT(to 312)
 24   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      798 CLEANUP_THROW  800 JUMP_BACKWARD_NO_INTERRUPT(to 430)
 26   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      802 CLEANUP_THROW  804 JUMP_BACKWARD_NO_INTERRUPT(to 580)
 23   async with await listen(routes) as proxy:
      806 CLEANUP_THROW  808 JUMP_BACKWARD_NO_INTERRUPT(to 736)  810 PUSH_EXC_INFO
      812 WITH_EXCEPT_START  814 GET_AWAITABLE(2)  816 LOAD_CONST(None)
 23   async with await listen(routes) as proxy:
      818 SEND(to 830)  822 YIELD_VALUE(1)  824 RESUME(3)  826 JUMP_BACKWARD_NO_INTERRUPT(to 818)
      828 CLEANUP_THROW
 23   async with await listen(routes) as proxy:
      830 END_SEND  832 TO_BOOL  840 POP_JUMP_IF_TRUE(to 848)  844 NOT_TAKEN  846 RERAISE(2)
 23   async with await listen(routes) as proxy:
      848 POP_TOP  850 POP_EXCEPT  852 POP_TOP  854 POP_TOP  856 POP_TOP  858 JUMP_BACKWARD_NO_INTERRUPT(to 740)
  -   (compiler-generated)
      860 COPY(3)  862 POP_EXCEPT  864 RERAISE(1)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      866 CLEANUP_THROW  868 JUMP_BACKWARD_NO_INTERRUPT(to 768)  870 PUSH_EXC_INFO
      872 WITH_EXCEPT_START  874 GET_AWAITABLE(2)  876 LOAD_CONST(None)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      878 SEND(to 890)  882 YIELD_VALUE(1)  884 RESUME(3)  886 JUMP_BACKWARD_NO_INTERRUPT(to 878)
      888 CLEANUP_THROW
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      890 END_SEND  892 TO_BOOL  900 POP_JUMP_IF_TRUE(to 908)  904 NOT_TAKEN  906 RERAISE(2)
 20   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      908 POP_TOP  910 POP_EXCEPT  912 POP_TOP  914 POP_TOP  916 POP_TOP  918 LOAD_CONST(None)
      920 RETURN_VALUE
  -   (compiler-generated)
      922 COPY(3)  924 POP_EXCEPT  926 RERAISE(1)  928 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      930 RERAISE(1)
```

#### `ProxyTest.test_post.<locals>.echo`

```text
 15   async def echo(reader, writer):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 16   await reader.readuntil(b"\r\n\r\n")
      6 LOAD_FAST_BORROW(reader)  8 LOAD_ATTR(readuntil + NULL|self)  28 LOAD_CONST(b'\r\n\r\n')
      30 CALL(1)  38 GET_AWAITABLE(0)  40 LOAD_CONST(None)
 16   await reader.readuntil(b"\r\n\r\n")
      42 SEND(to 52)  46 YIELD_VALUE(1)  48 RESUME(3)  50 JUMP_BACKWARD_NO_INTERRUPT(to 42)
 16   await reader.readuntil(b"\r\n\r\n")
      52 END_SEND  54 POP_TOP
 17   body = await reader.readexactly(3)
      56 LOAD_FAST_BORROW(reader)  58 LOAD_ATTR(readexactly + NULL|self)  78 LOAD_SMALL_INT(3)
      80 CALL(1)  88 GET_AWAITABLE(0)  90 LOAD_CONST(None)
 17   body = await reader.readexactly(3)
      92 SEND(to 102)  96 YIELD_VALUE(1)  98 RESUME(3)  100 JUMP_BACKWARD_NO_INTERRUPT(to 92)
 17   body = await reader.readexactly(3)
      102 END_SEND  104 STORE_FAST(body)
 18   writer.write(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n3\r\n" + body + b"\r\n0\r\n\r\n")
      106 LOAD_FAST_BORROW(writer)  108 LOAD_ATTR(write + NULL|self)  128 LOAD_CONST(b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n3\r\n')
      130 LOAD_FAST_BORROW(body)  132 BINARY_OP(+)  144 LOAD_CONST(b'\r\n0\r\n\r\n')
      146 BINARY_OP(+)  158 CALL(1)  166 POP_TOP
 19   writer.close()
      168 LOAD_FAST_BORROW(writer)  170 LOAD_ATTR(close + NULL|self)  190 CALL(0)
      198 POP_TOP  200 LOAD_CONST(None)  202 RETURN_VALUE
 16   await reader.readuntil(b"\r\n\r\n")
      204 CLEANUP_THROW  206 JUMP_BACKWARD_NO_INTERRUPT(to 52)
 17   body = await reader.readexactly(3)
      208 CLEANUP_THROW  210 JUMP_BACKWARD_NO_INTERRUPT(to 102)
  -   (compiler-generated)
      212 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  214 RERAISE(1)
```

#### `ProxyTest.test_sticky_removal`

```text
  -   (compiler-generated)
      0 MAKE_CELL(routes)
 30   def test_sticky_removal(self):
      2 RESUME(0)
 31   routes = Routes("sticky")
      4 LOAD_GLOBAL(Routes + NULL)  14 LOAD_CONST('sticky')  16 CALL(1)  24 STORE_DEREF(routes)
 32   def assignments(ports):
      26 LOAD_FAST_BORROW(routes)  28 BUILD_TUPLE(1)  30 LOAD_CONST(assignments)  32 MAKE_FUNCTION
      34 SET_FUNCTION_ATTRIBUTE(closure)  36 STORE_FAST(assignments)
 40   before = assignments([8001, 8002, 8003])
      38 LOAD_FAST_BORROW(assignments)  40 PUSH_NULL  42 BUILD_LIST(0)  44 LOAD_CONST((8001, 8002, 8003))
      46 LIST_EXTEND(1)  48 CALL(1)  56 STORE_FAST(before)
 41   after = assignments([8001, 8003])
      58 LOAD_FAST_BORROW(assignments)  60 PUSH_NULL  62 LOAD_CONST(8001)  64 LOAD_CONST(8003)
      66 BUILD_LIST(2)  68 CALL(1)  76 STORE_FAST(after)
 42   self.assertEqual(set(before), {8001, 8002, 8003})
      78 LOAD_FAST_BORROW(self)  80 LOAD_ATTR(assertEqual + NULL|self)  100 LOAD_GLOBAL(set + NULL)
      110 LOAD_FAST_BORROW(before)  112 CALL(1)  120 BUILD_SET(0)  122 LOAD_CONST(frozenset({8001, 8002, 8003}))
      124 SET_UPDATE(1)  126 CALL(2)  134 POP_TOP
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      136 LOAD_FAST(self)  138 LOAD_ATTR(assertTrue + NULL|self)  158 LOAD_GLOBAL(all)
      168 COPY(1)  170 LOAD_COMMON_CONSTANT(<built-in function all>)  172 IS_OP(is)
      174 POP_JUMP_IF_FALSE(to 276)  178 NOT_TAKEN  180 POP_TOP  182 LOAD_CONST(<genexpr>)
      184 MAKE_FUNCTION  186 LOAD_GLOBAL(zip + NULL)  196 LOAD_FAST_BORROW_LOAD_FAST_BORROW(before, after)
      198 CALL(2)  206 GET_ITER  208 CALL(0)
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      216 FOR_ITER(to 256)  220 TO_BOOL  228 POP_JUMP_IF_FALSE(to 238)  232 NOT_TAKEN
      234 JUMP_BACKWARD(to 216)
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      238 POP_ITER  240 LOAD_CONST(False)  242 CALL(1)  250 POP_TOP  252 LOAD_CONST(None)
      254 RETURN_VALUE
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      256 END_FOR  258 POP_ITER  260 LOAD_CONST(True)  262 CALL(1)  270 POP_TOP  272 LOAD_CONST(None)
      274 RETURN_VALUE
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      276 PUSH_NULL  278 LOAD_CONST(<genexpr>)  280 MAKE_FUNCTION  282 LOAD_GLOBAL(zip + NULL)
      292 LOAD_FAST_BORROW_LOAD_FAST_BORROW(before, after)  294 CALL(2)  302 GET_ITER
      304 CALL(0)  312 CALL(1)  320 CALL(1)  328 POP_TOP  330 LOAD_CONST(None)  332 RETURN_VALUE
```

#### `ProxyTest.test_sticky_removal.<locals>.assignments`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 32   def assignments(ports):
      2 RESUME(0)
 33   routes.update(ports)
      4 LOAD_DEREF(routes)  6 LOAD_ATTR(update + NULL|self)  26 LOAD_FAST_BORROW(ports)
      28 CALL(1)  36 POP_TOP
 34   chosen = []
      38 BUILD_LIST(0)  40 STORE_FAST(chosen)
 35   for i in range(1000):
      42 LOAD_GLOBAL(range + NULL)  52 LOAD_CONST(1000)  54 CALL(1)  62 GET_ITER
 35   for i in range(1000):
      64 FOR_ITER(to 226)  68 STORE_FAST(i)
 36   port = routes.choose({b"x-session": str(i).encode()})
      70 LOAD_DEREF(routes)  72 LOAD_ATTR(choose + NULL|self)  92 LOAD_CONST(b'x-session')
      94 LOAD_GLOBAL(str + NULL)  104 LOAD_FAST_BORROW(i)  106 CALL(1)  114 LOAD_ATTR(encode + NULL|self)
      134 CALL(0)  142 BUILD_MAP(1)  144 CALL(1)  152 STORE_FAST(port)
 37   chosen.append(port)
      154 LOAD_FAST_BORROW(chosen)  156 LOAD_ATTR(append + NULL|self)  176 LOAD_FAST_BORROW(port)
      178 CALL(1)  186 POP_TOP
 38   routes.finish(port)
      188 LOAD_DEREF(routes)  190 LOAD_ATTR(finish + NULL|self)  210 LOAD_FAST_BORROW(port)
      212 CALL(1)  220 POP_TOP  222 JUMP_BACKWARD(to 64)
 35   for i in range(1000):
      226 END_FOR  228 POP_ITER
 39   return chosen
      230 LOAD_FAST_BORROW(chosen)  232 RETURN_VALUE
```

#### `ProxyTest.test_sticky_removal.<locals>.<genexpr>`

```text
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      8 FOR_ITER(to 60)  12 UNPACK_SEQUENCE(2)  16 STORE_FAST_STORE_FAST(a, b)  18 LOAD_FAST_BORROW(a)
      20 LOAD_CONST(8002)  22 COMPARE_OP(==)  26 COPY(1)  28 TO_BOOL  36 POP_JUMP_IF_TRUE(to 50)
      40 NOT_TAKEN  42 POP_TOP  44 LOAD_FAST_BORROW_LOAD_FAST_BORROW(a, b)  46 COMPARE_OP(==)
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      50 YIELD_VALUE(0)  52 RESUME(5)  54 POP_TOP  56 JUMP_BACKWARD(to 8)
 43   self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))
      60 END_FOR  62 POP_ITER  64 LOAD_CONST(None)  66 RETURN_VALUE
  -   (compiler-generated)
      68 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  70 RERAISE(1)
```
