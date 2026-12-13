# 022 — Forward framed requests and responses through the proxy

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `62adf40`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/022-perf-framed-relay.md`.

- `minikube_py/proxy/server.py` at blob `4a6b39385b468fe3d77b4af9c8cb7d1e65165d3b`
- `test_proxy.py` at blob `7e0308a4d832922acfcb02f9e70b9b8aa75bfd30`

`python3 -m unittest -v test_cluster test_proxy test_framing` passed five cases, including a POST with a chunked reply. The GET benchmark reached 992.58 requests/s with zero errors.

This integration adds header parsing and serialization on each leg. The
[007 workload](007-perf-two-workers.md) exercises GET only. The POST test is
a correctness check. CPU grows with bytes and fields. Bounded chunks and
drain calls limit per-stream buffering. Elapsed time includes client work,
connection establishment and backend waits. The run is too short to
attribute a change from the earlier measurement to the parser alone.

[Step-by-step explanation](022-explain-framed-relay.md)

### Measured loopback traffic

Run `python3 -m minikube_py.bench` on the host. The first row identifies the selector and PID to port mapping. Following rows give request count and elapsed ns. Exclude the 20 warm-up GETs. Each timed batch checked 100 status codes and PIDs with one fresh connection per request.

```text
EpollSelector {3293636: 35869, 3293637: 44315}
20 22984567
100 96297313
100 96148704
100 96743679
100 112401181
100 105139706
100 88856990
100 88501892
100 95732303
100 126904162
```

Observed 900 × 10⁹ / 906725930 = **992.58 requests/s** with no failures. Mean elapsed time was 1007.47 µs/request.

- Idealized best batch gives 100 × 10⁹ / 88501892 = 1129.92 requests/s. Gap = 137.34 requests/s (12.15%).
- Practical third-fastest batch gives 100 × 10⁹ / 95732303 = 1044.58 requests/s. Gap = 52.00 requests/s (4.98%).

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
  4   from minikube_py.proxy.framing import copy_body, parse
      22 LOAD_SMALL_INT(0)  24 LOAD_CONST(('copy_body', 'parse'))  26 IMPORT_NAME(minikube_py.proxy.framing)
      28 IMPORT_FROM(copy_body)  30 STORE_NAME(copy_body)  32 IMPORT_FROM(parse)  34 STORE_NAME(parse)
      36 POP_TOP
  6   HOST = "127.0.0.1"
      38 LOAD_CONST('127.0.0.1')  40 STORE_NAME(HOST)
  9   def head(line, headers):
      42 LOAD_CONST(head)  44 MAKE_FUNCTION  46 STORE_NAME(head)
 14   async def exchange(client, reply, choose, state):
      48 LOAD_CONST(exchange)  50 MAKE_FUNCTION  52 STORE_NAME(exchange)
 47   async def handle(client, reply, choose, timeout):
      54 LOAD_CONST(handle)  56 MAKE_FUNCTION  58 STORE_NAME(handle)
 59   async def listen(choose, port=0, timeout=5):
      60 LOAD_CONST((0, 5))  62 LOAD_CONST(listen)  64 MAKE_FUNCTION  66 SET_FUNCTION_ATTRIBUTE(defaults)
      68 STORE_NAME(listen)  70 LOAD_CONST(None)  72 RETURN_VALUE
```

#### `head`

```text
  9   def head(line, headers):
      0 RESUME(0)
 10   fields = [k + b": " + v for k, v in headers]
      2 LOAD_FAST_BORROW(headers)  4 GET_ITER  6 LOAD_FAST_AND_CLEAR(k)  8 LOAD_FAST_AND_CLEAR(v)
      10 SWAP(3)  12 BUILD_LIST(0)  14 SWAP(2)
 10   fields = [k + b": " + v for k, v in headers]
      16 FOR_ITER(to 62)  20 UNPACK_SEQUENCE(2)  24 STORE_FAST_STORE_FAST(k, v)  26 LOAD_FAST_BORROW(k)
      28 LOAD_CONST(b': ')  30 BINARY_OP(+)  42 LOAD_FAST_BORROW(v)  44 BINARY_OP(+)
      56 LIST_APPEND(2)  58 JUMP_BACKWARD(to 16)
 10   fields = [k + b": " + v for k, v in headers]
      62 END_FOR  64 POP_ITER  66 STORE_FAST(fields)  68 STORE_FAST(k)  70 STORE_FAST(v)
 11   return b"\r\n".join([line, *fields, b"Connection: close", b"", b""])
      72 LOAD_CONST(b'\r\n')  74 LOAD_ATTR(join + NULL|self)  94 LOAD_FAST_BORROW(line)
      96 BUILD_LIST(1)  98 LOAD_FAST_BORROW(fields)  100 LIST_EXTEND(1)  102 LOAD_CONST(b'Connection: close')
      104 LIST_APPEND(1)  106 LOAD_CONST(b'')  108 LIST_APPEND(1)  110 LOAD_CONST(b'')
      112 LIST_APPEND(1)  114 CALL(1)  122 RETURN_VALUE
  -   (compiler-generated)
      124 SWAP(2)  126 POP_TOP
 10   fields = [k + b": " + v for k, v in headers]
      128 SWAP(3)  130 STORE_FAST(v)  132 STORE_FAST(k)  134 RERAISE(0)
```

#### `exchange`

```text
 14   async def exchange(client, reply, choose, state):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 15   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      6 LOAD_GLOBAL(parse + NULL)  16 LOAD_FAST_BORROW(client)  18 LOAD_ATTR(readuntil + NULL|self)
      38 LOAD_CONST(b'\r\n\r\n')  40 CALL(1)  48 GET_AWAITABLE(0)  50 LOAD_CONST(None)
 15   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      52 SEND(to 62)  56 YIELD_VALUE(1)  58 RESUME(3)  60 JUMP_BACKWARD_NO_INTERRUPT(to 52)
 15   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      62 END_SEND  64 CALL(1)  72 UNPACK_SEQUENCE(4)  76 STORE_FAST_STORE_FAST(line, headers)
      78 STORE_FAST_STORE_FAST(length, _)
 16   method, target, version = line.split(b" ")
      80 LOAD_FAST_BORROW(line)  82 LOAD_ATTR(split + NULL|self)  102 LOAD_CONST(b' ')
      104 CALL(1)  112 UNPACK_SEQUENCE(3)  116 STORE_FAST_STORE_FAST(method, target)
      118 STORE_FAST(version)
 17   if method not in (b"GET", b"POST") or not target.startswith(b"/") or version != b"HTTP/1.1":
      120 LOAD_FAST_BORROW(method)  122 LOAD_CONST((b'GET', b'POST'))  124 CONTAINS_OP(not in)
      128 POP_JUMP_IF_TRUE(to 194)  132 NOT_TAKEN  134 LOAD_FAST_BORROW(target)  136 LOAD_ATTR(startswith + NULL|self)
      156 LOAD_CONST(b'/')  158 CALL(1)  166 TO_BOOL  174 POP_JUMP_IF_FALSE(to 194)
      178 NOT_TAKEN  180 LOAD_FAST_BORROW(version)  182 LOAD_CONST(b'HTTP/1.1')  184 COMPARE_OP(bool(!=))
      188 POP_JUMP_IF_FALSE(to 216)  192 NOT_TAKEN
 18   raise ValueError("expected HTTP/1.1 GET or POST")
      194 LOAD_GLOBAL(ValueError + NULL)  204 LOAD_CONST('expected HTTP/1.1 GET or POST')
      206 CALL(1)  214 RAISE_VARARGS(1)
 19   hosts = [v for k, v in headers if k == b"host"]
      216 LOAD_FAST_BORROW(headers)  218 GET_ITER  220 LOAD_FAST_AND_CLEAR(k)  222 LOAD_FAST_AND_CLEAR(v)
      224 SWAP(3)  226 BUILD_LIST(0)  228 SWAP(2)
 19   hosts = [v for k, v in headers if k == b"host"]
      230 FOR_ITER(to 266)  234 UNPACK_SEQUENCE(2)  238 STORE_FAST_STORE_FAST(k, v)
      240 LOAD_FAST_BORROW(k)  242 LOAD_CONST(b'host')  244 COMPARE_OP(bool(==))  248 POP_JUMP_IF_TRUE(to 258)
      252 NOT_TAKEN  254 JUMP_BACKWARD(to 230)
 19   hosts = [v for k, v in headers if k == b"host"]
      258 LOAD_FAST_BORROW(v)  260 LIST_APPEND(2)  262 JUMP_BACKWARD(to 230)
 19   hosts = [v for k, v in headers if k == b"host"]
      266 END_FOR  268 POP_ITER  270 STORE_FAST(hosts)  272 STORE_FAST(k)  274 STORE_FAST(v)
 20   if len(hosts) != 1 or not hosts[0]:
      276 LOAD_GLOBAL(len + NULL)  286 LOAD_FAST_BORROW(hosts)  288 CALL(1)  296 LOAD_SMALL_INT(1)
      298 COMPARE_OP(bool(!=))  302 POP_JUMP_IF_TRUE(to 338)  306 NOT_TAKEN  308 LOAD_FAST_BORROW(hosts)
      310 LOAD_SMALL_INT(0)  312 BINARY_OP([])  324 TO_BOOL  332 POP_JUMP_IF_TRUE(to 360)
      336 NOT_TAKEN
 21   raise ValueError("expected one Host")
      338 LOAD_GLOBAL(ValueError + NULL)  348 LOAD_CONST('expected one Host')  350 CALL(1)
      358 RAISE_VARARGS(1)
 22   port = choose()
      360 LOAD_FAST_BORROW(choose)  362 PUSH_NULL  364 CALL(0)  372 STORE_FAST(port)
 23   if port is None:
      374 LOAD_FAST_BORROW(port)  376 POP_JUMP_IF_NOT_NONE(to 420)  380 NOT_TAKEN
 24   reply.write(b"HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n")
      382 LOAD_FAST_BORROW(reply)  384 LOAD_ATTR(write + NULL|self)  404 LOAD_CONST(b'HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n')
      406 CALL(1)  414 POP_TOP
 25   return
      416 LOAD_CONST(None)  418 RETURN_VALUE
 26   state[0] = 502
      420 LOAD_CONST(502)  422 LOAD_FAST_BORROW(state)  424 LOAD_SMALL_INT(0)  426 STORE_SUBSCR
 27   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      430 LOAD_GLOBAL(asyncio)  440 LOAD_ATTR(open_connection)  460 PUSH_NULL  462 LOAD_GLOBAL(HOST)
      472 LOAD_FAST_BORROW(port)  474 LOAD_CONST(16384)  476 LOAD_CONST(('limit',))
      478 CALL_KW(3)  486 GET_AWAITABLE(0)  488 LOAD_CONST(None)
 27   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      490 SEND(to 500)  494 YIELD_VALUE(1)  496 RESUME(3)  498 JUMP_BACKWARD_NO_INTERRUPT(to 490)
 27   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      500 END_SEND  502 UNPACK_SEQUENCE(2)  506 STORE_FAST(source)  508 STORE_FAST(upstream)
 28   try:
      510 NOP
 29   upstream.write(head(line, headers))
      512 LOAD_FAST_BORROW(upstream)  514 LOAD_ATTR(write + NULL|self)  534 LOAD_GLOBAL(head + NULL)
      544 LOAD_FAST_BORROW_LOAD_FAST_BORROW(line, headers)  546 CALL(2)  554 CALL(1)
      562 POP_TOP
 30   await upstream.drain()
      564 LOAD_FAST_BORROW(upstream)  566 LOAD_ATTR(drain + NULL|self)  586 CALL(0)
      594 GET_AWAITABLE(0)  596 LOAD_CONST(None)
 30   await upstream.drain()
      598 SEND(to 608)  602 YIELD_VALUE(1)  604 RESUME(3)  606 JUMP_BACKWARD_NO_INTERRUPT(to 598)
 30   await upstream.drain()
      608 END_SEND  610 POP_TOP
 31   state[0] = 400
      612 LOAD_CONST(400)  614 LOAD_FAST_BORROW(state)  616 LOAD_SMALL_INT(0)  618 STORE_SUBSCR
 32   await copy_body(client, upstream, length or 0)
      622 LOAD_GLOBAL(copy_body + NULL)  632 LOAD_FAST(client)  634 LOAD_FAST(upstream)
      636 LOAD_FAST(length)  638 COPY(1)  640 TO_BOOL  648 POP_JUMP_IF_TRUE(to 658)
      652 NOT_TAKEN  654 POP_TOP  656 LOAD_SMALL_INT(0)
 32   await copy_body(client, upstream, length or 0)
      658 CALL(3)  666 GET_AWAITABLE(0)  668 LOAD_CONST(None)
 32   await copy_body(client, upstream, length or 0)
      670 SEND(to 680)  674 YIELD_VALUE(1)  676 RESUME(3)  678 JUMP_BACKWARD_NO_INTERRUPT(to 670)
 32   await copy_body(client, upstream, length or 0)
      680 END_SEND  682 POP_TOP
 33   state[0] = 502
      684 LOAD_CONST(502)  686 LOAD_FAST_BORROW(state)  688 LOAD_SMALL_INT(0)  690 STORE_SUBSCR
 34   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      694 LOAD_GLOBAL(parse + NULL)  704 LOAD_FAST_BORROW(source)  706 LOAD_ATTR(readuntil + NULL|self)
      726 LOAD_CONST(b'\r\n\r\n')  728 CALL(1)  736 GET_AWAITABLE(0)  738 LOAD_CONST(None)
 34   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      740 SEND(to 750)  744 YIELD_VALUE(1)  746 RESUME(3)  748 JUMP_BACKWARD_NO_INTERRUPT(to 740)
 34   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      750 END_SEND  752 CALL(1)  760 UNPACK_SEQUENCE(4)  764 STORE_FAST(status)  766 STORE_FAST(fields)
      768 STORE_FAST(size)  770 STORE_FAST(close)
 35   protocol, code, *_ = status.split(b" ")
      772 LOAD_FAST_BORROW(status)  774 LOAD_ATTR(split + NULL|self)  794 LOAD_CONST(b' ')
      796 CALL(1)  804 UNPACK_EX(2)  806 STORE_FAST(protocol)  808 STORE_FAST(code)
      810 STORE_FAST(_)
 36   if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit() or len(code) != 3 or not 200 <= int(code) <= 599:
      812 LOAD_FAST_BORROW(protocol)  814 LOAD_CONST((b'HTTP/1.0', b'HTTP/1.1'))
      816 CONTAINS_OP(not in)  820 POP_JUMP_IF_TRUE(to 954)  824 NOT_TAKEN  826 LOAD_FAST_BORROW(code)
      828 LOAD_ATTR(isdigit + NULL|self)  848 CALL(0)  856 TO_BOOL  864 POP_JUMP_IF_FALSE(to 954)
      868 NOT_TAKEN  870 LOAD_GLOBAL(len + NULL)  880 LOAD_FAST_BORROW(code)  882 CALL(1)
      890 LOAD_SMALL_INT(3)  892 COMPARE_OP(bool(!=))  896 POP_JUMP_IF_TRUE(to 954)
      900 NOT_TAKEN  902 LOAD_SMALL_INT(200)  904 LOAD_GLOBAL(int + NULL)  914 LOAD_FAST_BORROW(code)
      916 CALL(1)  924 SWAP(2)  926 COPY(2)  928 COMPARE_OP(bool(<=))  932 POP_JUMP_IF_FALSE(to 952)
      936 NOT_TAKEN  938 LOAD_CONST(599)  940 COMPARE_OP(bool(<=))  944 POP_JUMP_IF_TRUE(to 976)
      948 NOT_TAKEN  950 JUMP_FORWARD(to 954)
 36   if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit() or len(code) != 3 or not 200 <= int(code) <= 599:
      952 POP_TOP
 37   raise ValueError("unsupported upstream status")
      954 LOAD_GLOBAL(ValueError + NULL)  964 LOAD_CONST('unsupported upstream status')
      966 CALL(1)  974 RAISE_VARARGS(1)
 38   state[0] = None
      976 LOAD_CONST(None)  978 LOAD_FAST_BORROW(state)  980 LOAD_SMALL_INT(0)  982 STORE_SUBSCR
 39   reply.write(head(status, fields))
      986 LOAD_FAST_BORROW(reply)  988 LOAD_ATTR(write + NULL|self)  1008 LOAD_GLOBAL(head + NULL)
      1018 LOAD_FAST_BORROW(status)  1020 LOAD_FAST_BORROW(fields)  1022 CALL(2)  1030 CALL(1)
      1038 POP_TOP
 40   await reply.drain()
      1040 LOAD_FAST_BORROW(reply)  1042 LOAD_ATTR(drain + NULL|self)  1062 CALL(0)
      1070 GET_AWAITABLE(0)  1072 LOAD_CONST(None)
 40   await reply.drain()
      1074 SEND(to 1084)  1078 YIELD_VALUE(1)  1080 RESUME(3)  1082 JUMP_BACKWARD_NO_INTERRUPT(to 1074)
 40   await reply.drain()
      1084 END_SEND  1086 POP_TOP
 41   if int(code) not in (204, 304):
      1088 LOAD_GLOBAL(int + NULL)  1098 LOAD_FAST_BORROW(code)  1100 CALL(1)  1108 LOAD_CONST((204, 304))
      1110 CONTAINS_OP(not in)  1114 POP_JUMP_IF_FALSE(to 1160)  1118 NOT_TAKEN
 42   await copy_body(source, reply, size)
      1120 LOAD_GLOBAL(copy_body + NULL)  1130 LOAD_FAST_BORROW_LOAD_FAST_BORROW(source, reply)
      1132 LOAD_FAST_BORROW(size)  1134 CALL(3)  1142 GET_AWAITABLE(0)  1144 LOAD_CONST(None)
 42   await copy_body(source, reply, size)
      1146 SEND(to 1156)  1150 YIELD_VALUE(1)  1152 RESUME(3)  1154 JUMP_BACKWARD_NO_INTERRUPT(to 1146)
 42   await copy_body(source, reply, size)
      1156 END_SEND  1158 POP_TOP
 44   upstream.close()
      1160 LOAD_FAST_BORROW(upstream)  1162 LOAD_ATTR(close + NULL|self)  1182 CALL(0)
      1190 POP_TOP  1192 LOAD_CONST(None)  1194 RETURN_VALUE
 15   line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
      1196 CLEANUP_THROW  1198 EXTENDED_ARG(2)  1200 JUMP_BACKWARD_NO_INTERRUPT(to 62)
  -   (compiler-generated)
      1202 SWAP(2)  1204 POP_TOP
 19   hosts = [v for k, v in headers if k == b"host"]
      1206 SWAP(3)  1208 STORE_FAST(v)  1210 STORE_FAST(k)  1212 RERAISE(0)
 27   source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
      1214 CLEANUP_THROW  1216 EXTENDED_ARG(1)  1218 JUMP_BACKWARD_NO_INTERRUPT(to 500)
 30   await upstream.drain()
      1220 CLEANUP_THROW  1222 EXTENDED_ARG(1)  1224 JUMP_BACKWARD_NO_INTERRUPT(to 608)
 32   await copy_body(client, upstream, length or 0)
      1226 CLEANUP_THROW  1228 EXTENDED_ARG(1)  1230 JUMP_BACKWARD_NO_INTERRUPT(to 680)
 34   status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
      1232 CLEANUP_THROW  1234 JUMP_BACKWARD_NO_INTERRUPT(to 750)
 40   await reply.drain()
      1236 CLEANUP_THROW  1238 JUMP_BACKWARD_NO_INTERRUPT(to 1084)
 42   await copy_body(source, reply, size)
      1240 CLEANUP_THROW  1242 JUMP_BACKWARD_NO_INTERRUPT(to 1156)
  -   (compiler-generated)
      1244 PUSH_EXC_INFO
 44   upstream.close()
      1246 LOAD_FAST(upstream)  1248 LOAD_ATTR(close + NULL|self)  1268 CALL(0)  1276 POP_TOP
      1278 RERAISE(0)
  -   (compiler-generated)
      1280 COPY(3)  1282 POP_EXCEPT  1284 RERAISE(1)  1286 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      1288 RERAISE(1)
```

#### `handle`

```text
 47   async def handle(client, reply, choose, timeout):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 48   state = [400]
      6 LOAD_CONST(400)  8 BUILD_LIST(1)  10 STORE_FAST(state)
 49   try:
      12 NOP
 50   await asyncio.wait_for(exchange(client, reply, choose, state), timeout)
      14 LOAD_GLOBAL(asyncio)  24 LOAD_ATTR(wait_for)  44 PUSH_NULL  46 LOAD_GLOBAL(exchange + NULL)
      56 LOAD_FAST_BORROW_LOAD_FAST_BORROW(client, reply)  58 LOAD_FAST_BORROW_LOAD_FAST_BORROW(choose, state)
      60 CALL(4)  68 LOAD_FAST_BORROW(timeout)  70 CALL(2)  78 GET_AWAITABLE(0)  80 LOAD_CONST(None)
 50   await asyncio.wait_for(exchange(client, reply, choose, state), timeout)
      82 SEND(to 92)  86 YIELD_VALUE(1)  88 RESUME(3)  90 JUMP_BACKWARD_NO_INTERRUPT(to 82)
 50   await asyncio.wait_for(exchange(client, reply, choose, state), timeout)
      92 END_SEND  94 POP_TOP
 56   reply.close()
      96 LOAD_FAST_BORROW(reply)  98 LOAD_ATTR(close + NULL|self)  118 CALL(0)  126 POP_TOP
      128 LOAD_CONST(None)  130 RETURN_VALUE
 50   await asyncio.wait_for(exchange(client, reply, choose, state), timeout)
      132 CLEANUP_THROW  134 JUMP_BACKWARD_NO_INTERRUPT(to 92)
  -   (compiler-generated)
      136 PUSH_EXC_INFO
 51   except (OSError, EOFError, ValueError, asyncio.LimitOverrunError, asyncio.TimeoutError) as error:
      138 LOAD_GLOBAL(OSError)  148 LOAD_GLOBAL(EOFError)  158 LOAD_GLOBAL(ValueError)
      168 LOAD_GLOBAL(asyncio)  178 LOAD_ATTR(LimitOverrunError)  198 LOAD_GLOBAL(asyncio)
      208 LOAD_ATTR(TimeoutError)  228 BUILD_TUPLE(5)  230 CHECK_EXC_MATCH  232 POP_JUMP_IF_FALSE(to 508)
      236 NOT_TAKEN  238 STORE_FAST(error)
 52   if state[0] and not reply.is_closing():
      240 LOAD_FAST(state)  242 LOAD_SMALL_INT(0)  244 BINARY_OP([])  256 TO_BOOL  264 POP_JUMP_IF_FALSE(to 490)
      268 NOT_TAKEN  270 LOAD_FAST(reply)  272 LOAD_ATTR(is_closing + NULL|self)  292 CALL(0)
      300 TO_BOOL  308 POP_JUMP_IF_TRUE(to 490)  312 NOT_TAKEN
 53   code = 504 if isinstance(error, asyncio.TimeoutError) else state[0]
      314 LOAD_GLOBAL(isinstance + NULL)  324 LOAD_FAST(error)  326 LOAD_GLOBAL(asyncio)
      336 LOAD_ATTR(TimeoutError)  356 CALL(2)  364 TO_BOOL  372 POP_JUMP_IF_FALSE(to 382)
      376 NOT_TAKEN  378 LOAD_CONST(504)  380 JUMP_FORWARD(to 398)
 53   code = 504 if isinstance(error, asyncio.TimeoutError) else state[0]
      382 LOAD_FAST(state)  384 LOAD_SMALL_INT(0)  386 BINARY_OP([])
 53   code = 504 if isinstance(error, asyncio.TimeoutError) else state[0]
      398 STORE_FAST(code)
 54   reply.write(head(f"HTTP/1.1 {code} Error".encode(), []))
      400 LOAD_FAST(reply)  402 LOAD_ATTR(write + NULL|self)  422 LOAD_GLOBAL(head + NULL)
      432 LOAD_CONST('HTTP/1.1 ')  434 LOAD_FAST(code)  436 FORMAT_SIMPLE  438 LOAD_CONST(' Error')
      440 BUILD_STRING(3)  442 LOAD_ATTR(encode + NULL|self)  462 CALL(0)  470 BUILD_LIST(0)
      472 CALL(2)  480 CALL(1)  488 POP_TOP
  -   (compiler-generated)
      490 POP_EXCEPT  492 LOAD_CONST(None)  494 STORE_FAST(error)  496 DELETE_FAST(error)
      498 JUMP_BACKWARD_NO_INTERRUPT(to 96)  500 LOAD_CONST(None)  502 STORE_FAST(error)
      504 DELETE_FAST(error)  506 RERAISE(1)
 51   except (OSError, EOFError, ValueError, asyncio.LimitOverrunError, asyncio.TimeoutError) as error:
      508 RERAISE(0)
  -   (compiler-generated)
      510 COPY(3)  512 POP_EXCEPT  514 RERAISE(1)  516 PUSH_EXC_INFO
 56   reply.close()
      518 LOAD_FAST(reply)  520 LOAD_ATTR(close + NULL|self)  540 CALL(0)  548 POP_TOP
      550 RERAISE(0)
  -   (compiler-generated)
      552 COPY(3)  554 POP_EXCEPT  556 RERAISE(1)  558 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      560 RERAISE(1)
```

#### `listen`

```text
 59   async def listen(choose, port=0, timeout=5):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 60   handler = partial(handle, choose=choose, timeout=timeout)
      6 LOAD_GLOBAL(partial + NULL)  16 LOAD_GLOBAL(handle)  26 LOAD_FAST_BORROW_LOAD_FAST_BORROW(choose, timeout)
      28 LOAD_CONST(('choose', 'timeout'))  30 CALL_KW(3)  38 STORE_FAST(handler)
 61   return await asyncio.start_server(handler, HOST, port, limit=16384)
      40 LOAD_GLOBAL(asyncio)  50 LOAD_ATTR(start_server)  70 PUSH_NULL  72 LOAD_FAST_BORROW(handler)
      74 LOAD_GLOBAL(HOST)  84 LOAD_FAST_BORROW(port)  86 LOAD_CONST(16384)  88 LOAD_CONST(('limit',))
      90 CALL_KW(4)  98 GET_AWAITABLE(0)  100 LOAD_CONST(None)
 61   return await asyncio.start_server(handler, HOST, port, limit=16384)
      102 SEND(to 112)  106 YIELD_VALUE(1)  108 RESUME(3)  110 JUMP_BACKWARD_NO_INTERRUPT(to 102)
 61   return await asyncio.start_server(handler, HOST, port, limit=16384)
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
 13   async def test_post(self):
      26 LOAD_CONST(test_post)  28 MAKE_FUNCTION  30 STORE_NAME(test_post)  32 LOAD_CONST(())
      34 STORE_NAME(__static_attributes__)  36 LOAD_FAST_BORROW(__classdict__)  38 STORE_NAME(__classdictcell__)
      40 LOAD_CONST(None)  42 RETURN_VALUE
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

#### `ProxyTest.test_post`

```text
  -   (compiler-generated)
      0 MAKE_CELL(backend)
 13   async def test_post(self):
      2 RETURN_GENERATOR  4 POP_TOP  6 RESUME(0)
 14   async def echo(reader, writer):
      8 LOAD_CONST(echo)  10 MAKE_FUNCTION  12 STORE_FAST(echo)
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      14 LOAD_GLOBAL(asyncio)  24 LOAD_ATTR(start_server)  44 PUSH_NULL  46 LOAD_FAST_BORROW(echo)
      48 LOAD_CONST('127.0.0.1')  50 LOAD_SMALL_INT(0)  52 CALL(3)  60 GET_AWAITABLE(0)
      62 LOAD_CONST(None)
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      64 SEND(to 74)  68 YIELD_VALUE(1)  70 RESUME(3)  72 JUMP_BACKWARD_NO_INTERRUPT(to 64)
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      74 END_SEND  76 COPY(1)  78 LOAD_SPECIAL(__aexit__)  80 SWAP(2)  82 SWAP(3)  84 LOAD_SPECIAL(__aenter__)
      86 CALL(0)  94 GET_AWAITABLE(1)  96 LOAD_CONST(None)
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      98 SEND(to 108)  102 YIELD_VALUE(1)  104 RESUME(3)  106 JUMP_BACKWARD_NO_INTERRUPT(to 98)
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      108 END_SEND  110 STORE_DEREF(backend)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      112 LOAD_GLOBAL(listen + NULL)  122 LOAD_FAST_BORROW(backend)  124 BUILD_TUPLE(1)
      126 LOAD_CONST(<lambda>)  128 MAKE_FUNCTION  130 SET_FUNCTION_ATTRIBUTE(closure)
      132 CALL(1)  140 GET_AWAITABLE(0)  142 LOAD_CONST(None)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      144 SEND(to 154)  148 YIELD_VALUE(1)  150 RESUME(3)  152 JUMP_BACKWARD_NO_INTERRUPT(to 144)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      154 END_SEND  156 COPY(1)  158 LOAD_SPECIAL(__aexit__)  160 SWAP(2)  162 SWAP(3)
      164 LOAD_SPECIAL(__aenter__)  166 CALL(0)  174 GET_AWAITABLE(1)  176 LOAD_CONST(None)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      178 SEND(to 188)  182 YIELD_VALUE(1)  184 RESUME(3)  186 JUMP_BACKWARD_NO_INTERRUPT(to 178)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      188 END_SEND  190 STORE_FAST(proxy)
 21   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      192 LOAD_GLOBAL(asyncio)  202 LOAD_ATTR(open_connection)  222 PUSH_NULL  224 LOAD_FAST_BORROW(proxy)
      226 LOAD_ATTR(sockets)  246 LOAD_SMALL_INT(0)  248 BINARY_OP([])  260 LOAD_ATTR(getsockname + NULL|self)
      280 CALL(0)  288 PUSH_NULL  290 CALL_FUNCTION_EX  292 GET_AWAITABLE(0)  294 LOAD_CONST(None)
 21   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      296 SEND(to 306)  300 YIELD_VALUE(1)  302 RESUME(3)  304 JUMP_BACKWARD_NO_INTERRUPT(to 296)
 21   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      306 END_SEND  308 UNPACK_SEQUENCE(2)  312 STORE_FAST_STORE_FAST(reader, writer)
 22   writer.write(b"POST / HTTP/1.1\r\nHost: local\r\nContent-Length: 3\r\n\r\nabc")
      314 LOAD_FAST_BORROW(writer)  316 LOAD_ATTR(write + NULL|self)  336 LOAD_CONST(b'POST / HTTP/1.1\r\nHost: local\r\nContent-Length: 3\r\n\r\nabc')
      338 CALL(1)  346 POP_TOP
 23   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      348 LOAD_FAST(self)  350 LOAD_ATTR(assertTrue + NULL|self)  370 LOAD_GLOBAL(asyncio)
      380 LOAD_ATTR(wait_for)  400 PUSH_NULL  402 LOAD_FAST_BORROW(reader)  404 LOAD_ATTR(read + NULL|self)
      424 CALL(0)  432 LOAD_SMALL_INT(2)  434 CALL(2)  442 GET_AWAITABLE(0)  444 LOAD_CONST(None)
 23   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      446 SEND(to 456)  450 YIELD_VALUE(1)  452 RESUME(3)  454 JUMP_BACKWARD_NO_INTERRUPT(to 446)
 23   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      456 END_SEND  458 LOAD_ATTR(endswith + NULL|self)  478 LOAD_CONST(b'3\r\nabc\r\n0\r\n\r\n')
      480 CALL(1)  488 CALL(1)  496 POP_TOP
 24   writer.close()
      498 LOAD_FAST_BORROW(writer)  500 LOAD_ATTR(close + NULL|self)  520 CALL(0)
      528 POP_TOP
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      530 LOAD_CONST(None)  532 LOAD_CONST(None)  534 LOAD_CONST(None)  536 CALL(3)
      544 GET_AWAITABLE(2)  546 LOAD_CONST(None)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      548 SEND(to 558)  552 YIELD_VALUE(1)  554 RESUME(3)  556 JUMP_BACKWARD_NO_INTERRUPT(to 548)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      558 END_SEND  560 POP_TOP
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      562 LOAD_CONST(None)  564 LOAD_CONST(None)  566 LOAD_CONST(None)  568 CALL(3)
      576 GET_AWAITABLE(2)  578 LOAD_CONST(None)
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      580 SEND(to 590)  584 YIELD_VALUE(1)  586 RESUME(3)  588 JUMP_BACKWARD_NO_INTERRUPT(to 580)
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      590 END_SEND  592 POP_TOP  594 LOAD_CONST(None)  596 RETURN_VALUE  598 CLEANUP_THROW
      600 EXTENDED_ARG(1)  602 JUMP_BACKWARD_NO_INTERRUPT(to 74)  604 CLEANUP_THROW
      606 JUMP_BACKWARD_NO_INTERRUPT(to 108)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      608 CLEANUP_THROW  610 JUMP_BACKWARD_NO_INTERRUPT(to 154)  612 CLEANUP_THROW
      614 JUMP_BACKWARD_NO_INTERRUPT(to 188)
 21   reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
      616 CLEANUP_THROW  618 JUMP_BACKWARD_NO_INTERRUPT(to 306)
 23   self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
      620 CLEANUP_THROW  622 JUMP_BACKWARD_NO_INTERRUPT(to 456)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      624 CLEANUP_THROW  626 JUMP_BACKWARD_NO_INTERRUPT(to 558)  628 PUSH_EXC_INFO
      630 WITH_EXCEPT_START  632 GET_AWAITABLE(2)  634 LOAD_CONST(None)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      636 SEND(to 648)  640 YIELD_VALUE(1)  642 RESUME(3)  644 JUMP_BACKWARD_NO_INTERRUPT(to 636)
      646 CLEANUP_THROW
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      648 END_SEND  650 TO_BOOL  658 POP_JUMP_IF_TRUE(to 666)  662 NOT_TAKEN  664 RERAISE(2)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      666 POP_TOP  668 POP_EXCEPT  670 POP_TOP  672 POP_TOP  674 POP_TOP  676 JUMP_BACKWARD_NO_INTERRUPT(to 562)
  -   (compiler-generated)
      678 COPY(3)  680 POP_EXCEPT  682 RERAISE(1)
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      684 CLEANUP_THROW  686 JUMP_BACKWARD_NO_INTERRUPT(to 590)  688 PUSH_EXC_INFO
      690 WITH_EXCEPT_START  692 GET_AWAITABLE(2)  694 LOAD_CONST(None)
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      696 SEND(to 708)  700 YIELD_VALUE(1)  702 RESUME(3)  704 JUMP_BACKWARD_NO_INTERRUPT(to 696)
      706 CLEANUP_THROW
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      708 END_SEND  710 TO_BOOL  718 POP_JUMP_IF_TRUE(to 726)  722 NOT_TAKEN  724 RERAISE(2)
 19   async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
      726 POP_TOP  728 POP_EXCEPT  730 POP_TOP  732 POP_TOP  734 POP_TOP  736 LOAD_CONST(None)
      738 RETURN_VALUE
  -   (compiler-generated)
      740 COPY(3)  742 POP_EXCEPT  744 RERAISE(1)  746 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      748 RERAISE(1)
```

#### `ProxyTest.test_post.<locals>.echo`

```text
 14   async def echo(reader, writer):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 15   await reader.readuntil(b"\r\n\r\n")
      6 LOAD_FAST_BORROW(reader)  8 LOAD_ATTR(readuntil + NULL|self)  28 LOAD_CONST(b'\r\n\r\n')
      30 CALL(1)  38 GET_AWAITABLE(0)  40 LOAD_CONST(None)
 15   await reader.readuntil(b"\r\n\r\n")
      42 SEND(to 52)  46 YIELD_VALUE(1)  48 RESUME(3)  50 JUMP_BACKWARD_NO_INTERRUPT(to 42)
 15   await reader.readuntil(b"\r\n\r\n")
      52 END_SEND  54 POP_TOP
 16   body = await reader.readexactly(3)
      56 LOAD_FAST_BORROW(reader)  58 LOAD_ATTR(readexactly + NULL|self)  78 LOAD_SMALL_INT(3)
      80 CALL(1)  88 GET_AWAITABLE(0)  90 LOAD_CONST(None)
 16   body = await reader.readexactly(3)
      92 SEND(to 102)  96 YIELD_VALUE(1)  98 RESUME(3)  100 JUMP_BACKWARD_NO_INTERRUPT(to 92)
 16   body = await reader.readexactly(3)
      102 END_SEND  104 STORE_FAST(body)
 17   writer.write(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n3\r\n" + body + b"\r\n0\r\n\r\n")
      106 LOAD_FAST_BORROW(writer)  108 LOAD_ATTR(write + NULL|self)  128 LOAD_CONST(b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n3\r\n')
      130 LOAD_FAST_BORROW(body)  132 BINARY_OP(+)  144 LOAD_CONST(b'\r\n0\r\n\r\n')
      146 BINARY_OP(+)  158 CALL(1)  166 POP_TOP
 18   writer.close()
      168 LOAD_FAST_BORROW(writer)  170 LOAD_ATTR(close + NULL|self)  190 CALL(0)
      198 POP_TOP  200 LOAD_CONST(None)  202 RETURN_VALUE
 15   await reader.readuntil(b"\r\n\r\n")
      204 CLEANUP_THROW  206 JUMP_BACKWARD_NO_INTERRUPT(to 52)
 16   body = await reader.readexactly(3)
      208 CLEANUP_THROW  210 JUMP_BACKWARD_NO_INTERRUPT(to 102)
  -   (compiler-generated)
      212 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  214 RERAISE(1)
```

#### `ProxyTest.test_post.<locals>.<lambda>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(1)
 20   async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
      2 RESUME(0)  4 LOAD_DEREF(backend)  6 LOAD_ATTR(sockets)  26 LOAD_SMALL_INT(0)
      28 BINARY_OP([])  40 LOAD_ATTR(getsockname + NULL|self)  60 CALL(0)  68 LOAD_SMALL_INT(1)
      70 BINARY_OP([])  82 RETURN_VALUE
```
