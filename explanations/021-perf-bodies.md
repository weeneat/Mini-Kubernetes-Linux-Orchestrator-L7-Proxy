# 021 — Stream fixed and chunked HTTP bodies in bounded pieces

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `7cd7222`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/021-perf-bodies.md`.

- `minikube_py/proxy/framing.py` at blob `dce8e1d7c52e303d193a835c543ce43d3598ddb8`
- `test_framing.py` at blob `4bf6c7238306ab9782900b7975104a704542aba6`

`python3 -m unittest -v test_framing` passed two tests including preservation of trailing bytes and rejection of a short body. A three-byte chunk with simulated drains averaged 36.81 µs.

Work scales with bytes and chunk count. Reader buffers, one bounded
piece and transport write buffers are live during streaming. The benchmark
uses an in-memory sink that yields on each drain and includes event loop
scheduling. Real TCP waits depend on peer speed.

[Step-by-step explanation](021-explain-bodies.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 5,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 5000 -s 'from minikube_py.proxy.framing import copy_body; import asyncio; loop=asyncio.new_event_loop(); r=asyncio.StreamReader(loop=loop); w=type("Sink",(),dict(write=lambda *args:None,drain=lambda self:asyncio.sleep(0)))(); data=b"3\r\nabc\r\n0\r\n\r\n"' 'r.feed_data(data); loop.run_until_complete(copy_body(r,w,"chunked"))'
```

Batch times in ns were 196685218, 181587640, 176699446, 205523454, 180961309, 181478419, 174593040, 179322011, 179762677.

- Mean = 1,656,613,214 / 45,000 = **36,813.63 ns/op**.
- Idealized local target = fastest batch / 5,000 = **34,918.61 ns/op**.
  Gap = 1,895.02 ns/op or 5.43%.
- Practical target = third fastest batch / 5,000 = **35,864.40 ns/op**.
  Gap = 949.22 ns/op or 2.65%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/proxy/framing.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import re
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(re)  8 STORE_NAME(re)
  3   TOKEN = re.compile(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+")
      10 LOAD_NAME(re)  12 LOAD_ATTR(compile)  32 PUSH_NULL  34 LOAD_CONST(b"[!#$%&'*+.^_`|~0-9A-Za-z-]+")
      36 CALL(1)  44 STORE_NAME(TOKEN)
  4   HOP = {b"connection", b"keep-alive", b"te", b"trailer", b"proxy-connection",
      46 BUILD_SET(0)  48 LOAD_CONST(frozenset({b'te', b'proxy-authenticate', b'trailer', b'proxy-connection', b'connection', b'keep-alive', b'proxy-authorization'}))
      50 SET_UPDATE(1)  52 STORE_NAME(HOP)
  8   def parse(raw):
      54 LOAD_CONST(parse)  56 MAKE_FUNCTION  58 STORE_NAME(parse)
 44   async def copy_body(reader, writer, length):
      60 LOAD_CONST(copy_body)  62 MAKE_FUNCTION  64 STORE_NAME(copy_body)  66 LOAD_CONST(None)
      68 RETURN_VALUE
```

#### `parse`

```text
  8   def parse(raw):
      0 RESUME(0)
 10   if len(raw) > 16384 or not raw.endswith(b"\r\n\r\n"):
      2 LOAD_GLOBAL(len + NULL)  12 LOAD_FAST_BORROW(raw)  14 CALL(1)  22 LOAD_CONST(16384)
      24 COMPARE_OP(bool(>))  28 POP_JUMP_IF_TRUE(to 80)  32 NOT_TAKEN  34 LOAD_FAST_BORROW(raw)
      36 LOAD_ATTR(endswith + NULL|self)  56 LOAD_CONST(b'\r\n\r\n')  58 CALL(1)  66 TO_BOOL
      74 POP_JUMP_IF_TRUE(to 102)  78 NOT_TAKEN
 11   raise ValueError("invalid header block")
      80 LOAD_GLOBAL(ValueError + NULL)  90 LOAD_CONST('invalid header block')  92 CALL(1)
      100 RAISE_VARARGS(1)
 12   line, *fields = raw[:-4].split(b"\r\n")
      102 LOAD_FAST_BORROW(raw)  104 LOAD_CONST(None)  106 LOAD_CONST(-4)  108 BINARY_SLICE
      110 LOAD_ATTR(split + NULL|self)  130 LOAD_CONST(b'\r\n')  132 CALL(1)  140 UNPACK_EX(1)
      142 STORE_FAST_STORE_FAST(line, fields)
 13   if not re.fullmatch(rb"[ -~]+", line):
      144 LOAD_GLOBAL(re)  154 LOAD_ATTR(fullmatch)  174 PUSH_NULL  176 LOAD_CONST(b'[ -~]+')
      178 LOAD_FAST_BORROW(line)  180 CALL(2)  188 TO_BOOL  196 POP_JUMP_IF_TRUE(to 224)
      200 NOT_TAKEN
 14   raise ValueError("invalid request or status line")
      202 LOAD_GLOBAL(ValueError + NULL)  212 LOAD_CONST('invalid request or status line')
      214 CALL(1)  222 RAISE_VARARGS(1)
 15   headers = []
      224 BUILD_LIST(0)  226 STORE_FAST(headers)
 16   tokens = set()
      228 LOAD_GLOBAL(set + NULL)  238 CALL(0)  246 STORE_FAST(tokens)
 17   length = None
      248 LOAD_CONST(None)  250 STORE_FAST(length)
 18   for field in fields:
      252 LOAD_FAST_BORROW(fields)  254 GET_ITER
 18   for field in fields:
      256 EXTENDED_ARG(1)  258 FOR_ITER(to 958)  262 STORE_FAST(field)
 19   key, colon, value = field.partition(b":")
      264 LOAD_FAST_BORROW(field)  266 LOAD_ATTR(partition + NULL|self)  286 LOAD_CONST(b':')
      288 CALL(1)  296 UNPACK_SEQUENCE(3)  300 STORE_FAST_STORE_FAST(key, colon)  302 STORE_FAST(value)
 20   if not colon or not TOKEN.fullmatch(key) or not re.fullmatch(rb"[\t -~\x80-\xff]*", value):
      304 LOAD_FAST_BORROW(colon)  306 TO_BOOL  314 POP_JUMP_IF_FALSE(to 432)  318 NOT_TAKEN
      320 LOAD_GLOBAL(TOKEN)  330 LOAD_ATTR(fullmatch + NULL|self)  350 LOAD_FAST_BORROW(key)
      352 CALL(1)  360 TO_BOOL  368 POP_JUMP_IF_FALSE(to 432)  372 NOT_TAKEN  374 LOAD_GLOBAL(re)
      384 LOAD_ATTR(fullmatch)  404 PUSH_NULL  406 LOAD_CONST(b'[\\t -~\\x80-\\xff]*')
      408 LOAD_FAST_BORROW(value)  410 CALL(2)  418 TO_BOOL  426 POP_JUMP_IF_TRUE(to 454)
      430 NOT_TAKEN
 21   raise ValueError("malformed field")
      432 LOAD_GLOBAL(ValueError + NULL)  442 LOAD_CONST('malformed field')  444 CALL(1)
      452 RAISE_VARARGS(1)
 22   key, value = key.lower(), value.strip(b" \t")
      454 LOAD_FAST_BORROW(key)  456 LOAD_ATTR(lower + NULL|self)  476 CALL(0)  484 LOAD_FAST_BORROW(value)
      486 LOAD_ATTR(strip + NULL|self)  506 LOAD_CONST(b' \t')  508 CALL(1)  516 STORE_FAST_STORE_FAST(value, key)
 23   if key == b"connection":
      518 LOAD_FAST_BORROW(key)  520 LOAD_CONST(b'connection')  522 COMPARE_OP(bool(==))
      526 POP_JUMP_IF_FALSE(to 638)  530 NOT_TAKEN
 24   tokens.update(part.strip() for part in value.lower().split(b","))
      532 LOAD_FAST_BORROW(tokens)  534 LOAD_ATTR(update + NULL|self)  554 LOAD_CONST(<genexpr>)
      556 MAKE_FUNCTION  558 LOAD_FAST_BORROW(value)  560 LOAD_ATTR(lower + NULL|self)
      580 CALL(0)  588 LOAD_ATTR(split + NULL|self)  608 LOAD_CONST(b',')  610 CALL(1)
      618 GET_ITER  620 CALL(0)  628 CALL(1)  636 POP_TOP
 25   if key in (b"upgrade", b"expect"):
      638 LOAD_FAST_BORROW(key)  640 LOAD_CONST((b'upgrade', b'expect'))  642 CONTAINS_OP(in)
      646 POP_JUMP_IF_FALSE(to 674)  650 NOT_TAKEN
 26   raise ValueError("unsupported HTTP negotiation")
      652 LOAD_GLOBAL(ValueError + NULL)  662 LOAD_CONST('unsupported HTTP negotiation')
      664 CALL(1)  672 RAISE_VARARGS(1)
 27   if key in (b"content-length", b"transfer-encoding"):
      674 LOAD_FAST_BORROW(key)  676 LOAD_CONST((b'content-length', b'transfer-encoding'))
      678 CONTAINS_OP(in)  682 POP_JUMP_IF_FALSE(to 916)  686 NOT_TAKEN
 28   if length is not None:
      688 LOAD_FAST_BORROW(length)  690 POP_JUMP_IF_NONE(to 718)  694 NOT_TAKEN
 29   raise ValueError("ambiguous body framing")
      696 LOAD_GLOBAL(ValueError + NULL)  706 LOAD_CONST('ambiguous body framing')
      708 CALL(1)  716 RAISE_VARARGS(1)
 30   if key == b"content-length" and value.isdigit() and len(value) <= 18:
      718 LOAD_FAST_BORROW(key)  720 LOAD_CONST(b'content-length')  722 COMPARE_OP(bool(==))
      726 POP_JUMP_IF_FALSE(to 832)  730 NOT_TAKEN  732 LOAD_FAST_BORROW(value)  734 LOAD_ATTR(isdigit + NULL|self)
      754 CALL(0)  762 TO_BOOL  770 POP_JUMP_IF_FALSE(to 832)  774 NOT_TAKEN  776 LOAD_GLOBAL(len + NULL)
      786 LOAD_FAST_BORROW(value)  788 CALL(1)  796 LOAD_SMALL_INT(18)  798 COMPARE_OP(bool(<=))
      802 POP_JUMP_IF_FALSE(to 832)  806 NOT_TAKEN
 31   length = int(value)
      808 LOAD_GLOBAL(int + NULL)  818 LOAD_FAST_BORROW(value)  820 CALL(1)  828 STORE_FAST(length)
      830 JUMP_FORWARD(to 916)
 32   elif key == b"transfer-encoding" and value.lower() == b"chunked":
      832 LOAD_FAST_BORROW(key)  834 LOAD_CONST(b'transfer-encoding')  836 COMPARE_OP(bool(==))
      840 POP_JUMP_IF_FALSE(to 894)  844 NOT_TAKEN  846 LOAD_FAST_BORROW(value)  848 LOAD_ATTR(lower + NULL|self)
      868 CALL(0)  876 LOAD_CONST(b'chunked')  878 COMPARE_OP(bool(==))  882 POP_JUMP_IF_FALSE(to 894)
      886 NOT_TAKEN
 33   length = "chunked"
      888 LOAD_CONST('chunked')  890 STORE_FAST(length)  892 JUMP_FORWARD(to 916)
 35   raise ValueError("unsupported body framing")
      894 LOAD_GLOBAL(ValueError + NULL)  904 LOAD_CONST('unsupported body framing')
      906 CALL(1)  914 RAISE_VARARGS(1)
 36   headers.append((key, value))
      916 LOAD_FAST_BORROW(headers)  918 LOAD_ATTR(append + NULL|self)  938 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, value)
      940 BUILD_TUPLE(2)  942 CALL(1)  950 POP_TOP  952 EXTENDED_ARG(1)  954 JUMP_BACKWARD(to 256)
 18   for field in fields:
      958 END_FOR  960 POP_ITER
 37   if tokens & {b"host", b"content-length", b"transfer-encoding"}:
      962 LOAD_FAST_BORROW(tokens)  964 BUILD_SET(0)  966 LOAD_CONST(frozenset({b'transfer-encoding', b'content-length', b'host'}))
      968 SET_UPDATE(1)  970 BINARY_OP(&)  982 TO_BOOL  990 POP_JUMP_IF_FALSE(to 1018)
      994 NOT_TAKEN
 38   raise ValueError("invalid connection token")
      996 LOAD_GLOBAL(ValueError + NULL)  1006 LOAD_CONST('invalid connection token')
      1008 CALL(1)  1016 RAISE_VARARGS(1)
 39   omit = HOP | tokens
      1018 LOAD_GLOBAL(HOP)  1028 LOAD_FAST_BORROW(tokens)  1030 BINARY_OP(|)  1042 STORE_FAST(omit)
 40   keep = [(k, v) for k, v in headers if k not in omit]
      1044 LOAD_FAST_BORROW(headers)  1046 GET_ITER  1048 LOAD_FAST_AND_CLEAR(k)  1050 LOAD_FAST_AND_CLEAR(v)
      1052 SWAP(3)  1054 BUILD_LIST(0)  1056 SWAP(2)
 40   keep = [(k, v) for k, v in headers if k not in omit]
      1058 FOR_ITER(to 1094)  1062 UNPACK_SEQUENCE(2)  1066 STORE_FAST_STORE_FAST(k, v)
      1068 LOAD_FAST_BORROW_LOAD_FAST_BORROW(k, omit)  1070 CONTAINS_OP(not in)
      1074 POP_JUMP_IF_TRUE(to 1084)  1078 NOT_TAKEN  1080 JUMP_BACKWARD(to 1058)
 40   keep = [(k, v) for k, v in headers if k not in omit]
      1084 LOAD_FAST_BORROW_LOAD_FAST_BORROW(k, v)  1086 BUILD_TUPLE(2)  1088 LIST_APPEND(2)
      1090 JUMP_BACKWARD(to 1058)
 40   keep = [(k, v) for k, v in headers if k not in omit]
      1094 END_FOR  1096 POP_ITER  1098 STORE_FAST(keep)  1100 STORE_FAST(k)  1102 STORE_FAST(v)
 41   return line, keep, length, b"close" in tokens
      1104 LOAD_FAST_BORROW_LOAD_FAST_BORROW(line, keep)  1106 LOAD_FAST_BORROW(length)
      1108 LOAD_CONST(b'close')  1110 LOAD_FAST_BORROW(tokens)  1112 CONTAINS_OP(in)
      1116 BUILD_TUPLE(4)  1118 RETURN_VALUE
  -   (compiler-generated)
      1120 SWAP(2)  1122 POP_TOP
 40   keep = [(k, v) for k, v in headers if k not in omit]
      1124 SWAP(3)  1126 STORE_FAST(v)  1128 STORE_FAST(k)  1130 RERAISE(0)
```

#### `parse.<locals>.<genexpr>`

```text
 24   tokens.update(part.strip() for part in value.lower().split(b","))
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 24   tokens.update(part.strip() for part in value.lower().split(b","))
      8 FOR_ITER(to 52)  12 STORE_FAST_LOAD_FAST(part, part)  14 LOAD_ATTR(strip + NULL|self)
      34 CALL(0)  42 YIELD_VALUE(0)  44 RESUME(5)  46 POP_TOP  48 JUMP_BACKWARD(to 8)
 24   tokens.update(part.strip() for part in value.lower().split(b","))
      52 END_FOR  54 POP_ITER  56 LOAD_CONST(None)  58 RETURN_VALUE
  -   (compiler-generated)
      60 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  62 RERAISE(1)
```

#### `copy_body`

```text
 44   async def copy_body(reader, writer, length):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 45   if length == "chunked":
      6 LOAD_FAST_BORROW(length)  8 LOAD_CONST('chunked')  10 COMPARE_OP(bool(==))
      14 POP_JUMP_IF_FALSE(to 474)  18 NOT_TAKEN
 46   while True:
      20 NOP
 47   line = await reader.readuntil(b"\r\n")
      22 LOAD_FAST_BORROW(reader)  24 LOAD_ATTR(readuntil + NULL|self)  44 LOAD_CONST(b'\r\n')
      46 CALL(1)  54 GET_AWAITABLE(0)  56 LOAD_CONST(None)
 47   line = await reader.readuntil(b"\r\n")
      58 SEND(to 68)  62 YIELD_VALUE(1)  64 RESUME(3)  66 JUMP_BACKWARD_NO_INTERRUPT(to 58)
 47   line = await reader.readuntil(b"\r\n")
      68 END_SEND  70 STORE_FAST(line)
 48   if not re.fullmatch(rb"[0-9a-fA-F]{1,16}\r\n", line):
      72 LOAD_GLOBAL(re)  82 LOAD_ATTR(fullmatch)  102 PUSH_NULL  104 LOAD_CONST(b'[0-9a-fA-F]{1,16}\\r\\n')
      106 LOAD_FAST_BORROW(line)  108 CALL(2)  116 TO_BOOL  124 POP_JUMP_IF_TRUE(to 152)
      128 NOT_TAKEN
 49   raise ValueError("invalid chunk size or unsupported extension")
      130 LOAD_GLOBAL(ValueError + NULL)  140 LOAD_CONST('invalid chunk size or unsupported extension')
      142 CALL(1)  150 RAISE_VARARGS(1)
 50   size = int(line, 16)
      152 LOAD_GLOBAL(int + NULL)  162 LOAD_FAST_BORROW(line)  164 LOAD_SMALL_INT(16)
      166 CALL(2)  174 STORE_FAST(size)
 51   if size:
      176 LOAD_FAST_BORROW(size)  178 TO_BOOL  186 POP_JUMP_IF_FALSE(to 266)  190 NOT_TAKEN
 52   writer.write(line)
      192 LOAD_FAST_BORROW(writer)  194 LOAD_ATTR(write + NULL|self)  214 LOAD_FAST_BORROW(line)
      216 CALL(1)  224 POP_TOP
 53   await copy_body(reader, writer, size)
      226 LOAD_GLOBAL(copy_body + NULL)  236 LOAD_FAST_BORROW_LOAD_FAST_BORROW(reader, writer)
      238 LOAD_FAST_BORROW(size)  240 CALL(3)  248 GET_AWAITABLE(0)  250 LOAD_CONST(None)
 53   await copy_body(reader, writer, size)
      252 SEND(to 262)  256 YIELD_VALUE(1)  258 RESUME(3)  260 JUMP_BACKWARD_NO_INTERRUPT(to 252)
 53   await copy_body(reader, writer, size)
      262 END_SEND  264 POP_TOP
 54   if await reader.readexactly(2) != b"\r\n":
      266 LOAD_FAST_BORROW(reader)  268 LOAD_ATTR(readexactly + NULL|self)  288 LOAD_SMALL_INT(2)
      290 CALL(1)  298 GET_AWAITABLE(0)  300 LOAD_CONST(None)
 54   if await reader.readexactly(2) != b"\r\n":
      302 SEND(to 312)  306 YIELD_VALUE(1)  308 RESUME(3)  310 JUMP_BACKWARD_NO_INTERRUPT(to 302)
 54   if await reader.readexactly(2) != b"\r\n":
      312 END_SEND  314 LOAD_CONST(b'\r\n')  316 COMPARE_OP(bool(!=))  320 POP_JUMP_IF_FALSE(to 348)
      324 NOT_TAKEN
 55   raise ValueError("invalid delimiter or unsupported trailers")
      326 LOAD_GLOBAL(ValueError + NULL)  336 LOAD_CONST('invalid delimiter or unsupported trailers')
      338 CALL(1)  346 RAISE_VARARGS(1)
 56   writer.write(b"\r\n" if size else b"0\r\n\r\n")
      348 LOAD_FAST(writer)  350 LOAD_ATTR(write + NULL|self)  370 LOAD_FAST_BORROW(size)
      372 TO_BOOL  380 POP_JUMP_IF_FALSE(to 390)  384 NOT_TAKEN  386 LOAD_CONST(b'\r\n')
      388 JUMP_FORWARD(to 392)
 56   writer.write(b"\r\n" if size else b"0\r\n\r\n")
      390 LOAD_CONST(b'0\r\n\r\n')
 56   writer.write(b"\r\n" if size else b"0\r\n\r\n")
      392 CALL(1)  400 POP_TOP
 57   await writer.drain()
      402 LOAD_FAST_BORROW(writer)  404 LOAD_ATTR(drain + NULL|self)  424 CALL(0)
      432 GET_AWAITABLE(0)  434 LOAD_CONST(None)
 57   await writer.drain()
      436 SEND(to 446)  440 YIELD_VALUE(1)  442 RESUME(3)  444 JUMP_BACKWARD_NO_INTERRUPT(to 436)
 57   await writer.drain()
      446 END_SEND  448 POP_TOP
 58   if not size:
      450 LOAD_FAST_BORROW(size)  452 TO_BOOL  460 POP_JUMP_IF_FALSE(to 470)  464 NOT_TAKEN
      466 JUMP_BACKWARD(to 20)
 59   return
      470 LOAD_CONST(None)  472 RETURN_VALUE
 60   while length is None or length > 0:
      474 LOAD_FAST_BORROW(length)  476 POP_JUMP_IF_NONE(to 496)  480 NOT_TAKEN  482 LOAD_FAST_BORROW(length)
      484 LOAD_SMALL_INT(0)  486 COMPARE_OP(bool(>))  490 POP_JUMP_IF_FALSE(to 768)
      494 NOT_TAKEN
 61   if length is None:
      496 LOAD_FAST_BORROW(length)  498 POP_JUMP_IF_NOT_NONE(to 576)  502 NOT_TAKEN
 62   chunk = await reader.read(16384)
      504 LOAD_FAST_BORROW(reader)  506 LOAD_ATTR(read + NULL|self)  526 LOAD_CONST(16384)
      528 CALL(1)  536 GET_AWAITABLE(0)  538 LOAD_CONST(None)
 62   chunk = await reader.read(16384)
      540 SEND(to 550)  544 YIELD_VALUE(1)  546 RESUME(3)  548 JUMP_BACKWARD_NO_INTERRUPT(to 540)
 62   chunk = await reader.read(16384)
      550 END_SEND  552 STORE_FAST(chunk)
 63   if not chunk:
      554 LOAD_FAST_BORROW(chunk)  556 TO_BOOL  564 POP_JUMP_IF_TRUE(to 574)  568 NOT_TAKEN
 64   return
      570 LOAD_CONST(None)  572 RETURN_VALUE
 63   if not chunk:
      574 JUMP_FORWARD(to 682)
 66   chunk = await reader.readexactly(min(16384, length))
      576 LOAD_FAST_BORROW(reader)  578 LOAD_ATTR(readexactly + NULL|self)  598 LOAD_GLOBAL(min + NULL)
      608 LOAD_CONST(16384)  610 LOAD_FAST_BORROW(length)  612 CALL(2)  620 CALL(1)
      628 GET_AWAITABLE(0)  630 LOAD_CONST(None)
 66   chunk = await reader.readexactly(min(16384, length))
      632 SEND(to 642)  636 YIELD_VALUE(1)  638 RESUME(3)  640 JUMP_BACKWARD_NO_INTERRUPT(to 632)
 66   chunk = await reader.readexactly(min(16384, length))
      642 END_SEND  644 STORE_FAST(chunk)
 67   length -= len(chunk)
      646 LOAD_FAST_BORROW(length)  648 LOAD_GLOBAL(len + NULL)  658 LOAD_FAST_BORROW(chunk)
      660 CALL(1)  668 BINARY_OP(-=)  680 STORE_FAST(length)
 68   writer.write(chunk)
      682 LOAD_FAST_BORROW(writer)  684 LOAD_ATTR(write + NULL|self)  704 LOAD_FAST_BORROW(chunk)
      706 CALL(1)  714 POP_TOP
 69   await writer.drain()
      716 LOAD_FAST_BORROW(writer)  718 LOAD_ATTR(drain + NULL|self)  738 CALL(0)
      746 GET_AWAITABLE(0)  748 LOAD_CONST(None)
 69   await writer.drain()
      750 SEND(to 760)  754 YIELD_VALUE(1)  756 RESUME(3)  758 JUMP_BACKWARD_NO_INTERRUPT(to 750)
 69   await writer.drain()
      760 END_SEND  762 POP_TOP  764 JUMP_BACKWARD(to 474)
 60   while length is None or length > 0:
      768 LOAD_CONST(None)  770 RETURN_VALUE
 47   line = await reader.readuntil(b"\r\n")
      772 CLEANUP_THROW  774 EXTENDED_ARG(1)  776 JUMP_BACKWARD_NO_INTERRUPT(to 68)
 53   await copy_body(reader, writer, size)
      778 CLEANUP_THROW  780 EXTENDED_ARG(1)  782 JUMP_BACKWARD_NO_INTERRUPT(to 262)
 54   if await reader.readexactly(2) != b"\r\n":
      784 CLEANUP_THROW  786 JUMP_BACKWARD_NO_INTERRUPT(to 312)
 57   await writer.drain()
      788 CLEANUP_THROW  790 JUMP_BACKWARD_NO_INTERRUPT(to 446)
 62   chunk = await reader.read(16384)
      792 CLEANUP_THROW  794 JUMP_BACKWARD_NO_INTERRUPT(to 550)
 66   chunk = await reader.readexactly(min(16384, length))
      796 CLEANUP_THROW  798 JUMP_BACKWARD_NO_INTERRUPT(to 642)
 69   await writer.drain()
      800 CLEANUP_THROW  802 JUMP_BACKWARD_NO_INTERRUPT(to 760)
  -   (compiler-generated)
      804 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  806 RERAISE(1)
```

### `test_framing.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import unittest
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(unittest)  8 STORE_NAME(unittest)
  2   from minikube_py.proxy.framing import parse
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(('parse',))  14 IMPORT_NAME(minikube_py.proxy.framing)
      16 IMPORT_FROM(parse)  18 STORE_NAME(parse)  20 POP_TOP
  4   class FramingTest(unittest.TestCase):
      22 LOAD_BUILD_CLASS  24 PUSH_NULL  26 LOAD_CONST(FramingTest)  28 MAKE_FUNCTION
      30 LOAD_CONST('FramingTest')  32 LOAD_NAME(unittest)  34 LOAD_ATTR(TestCase)
      54 CALL(3)  62 STORE_NAME(FramingTest)
 10   class BodyTest(unittest.IsolatedAsyncioTestCase):
      64 LOAD_BUILD_CLASS  66 PUSH_NULL  68 LOAD_CONST(BodyTest)  70 MAKE_FUNCTION  72 LOAD_CONST('BodyTest')
      74 LOAD_NAME(unittest)  76 LOAD_ATTR(IsolatedAsyncioTestCase)  96 CALL(3)  104 STORE_NAME(BodyTest)
      106 LOAD_CONST(None)  108 RETURN_VALUE
```

#### `FramingTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  4   class FramingTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('FramingTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(4)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  5   def test_conflict(self):
      20 LOAD_CONST(test_conflict)  22 MAKE_FUNCTION  24 STORE_NAME(test_conflict)
      26 LOAD_CONST(())  28 STORE_NAME(__static_attributes__)  30 LOAD_FAST_BORROW(__classdict__)
      32 STORE_NAME(__classdictcell__)  34 LOAD_CONST(None)  36 RETURN_VALUE
```

#### `FramingTest.test_conflict`

```text
  5   def test_conflict(self):
      0 RESUME(0)
  6   with self.assertRaises(ValueError):
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(assertRaises + NULL|self)  24 LOAD_GLOBAL(ValueError)
      34 CALL(1)  42 COPY(1)  44 LOAD_SPECIAL(__exit__)  46 SWAP(2)  48 SWAP(3)  50 LOAD_SPECIAL(__enter__)
      52 CALL(0)  60 POP_TOP
  7   parse(b"POST / HTTP/1.1\r\nContent-Length: 0\r\nTransfer-Encoding: chunked\r\n\r\n")
      62 LOAD_GLOBAL(parse + NULL)  72 LOAD_CONST(b'POST / HTTP/1.1\r\nContent-Length: 0\r\nTransfer-Encoding: chunked\r\n\r\n')
      74 CALL(1)  82 POP_TOP
  6   with self.assertRaises(ValueError):
      84 LOAD_CONST(None)  86 LOAD_CONST(None)  88 LOAD_CONST(None)  90 CALL(3)  98 POP_TOP
      100 LOAD_CONST(None)  102 RETURN_VALUE  104 PUSH_EXC_INFO  106 WITH_EXCEPT_START
      108 TO_BOOL  116 POP_JUMP_IF_TRUE(to 124)  120 NOT_TAKEN  122 RERAISE(2)
  6   with self.assertRaises(ValueError):
      124 POP_TOP  126 POP_EXCEPT  128 POP_TOP  130 POP_TOP  132 POP_TOP  134 LOAD_CONST(None)
      136 RETURN_VALUE
  -   (compiler-generated)
      138 COPY(3)  140 POP_EXCEPT  142 RERAISE(1)
```

#### `BodyTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 10   class BodyTest(unittest.IsolatedAsyncioTestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('BodyTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(10)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 11   async def test_chunk_boundary(self):
      20 LOAD_CONST(test_chunk_boundary)  22 MAKE_FUNCTION  24 STORE_NAME(test_chunk_boundary)
      26 LOAD_CONST(())  28 STORE_NAME(__static_attributes__)  30 LOAD_FAST_BORROW(__classdict__)
      32 STORE_NAME(__classdictcell__)  34 LOAD_CONST(None)  36 RETURN_VALUE
```

#### `BodyTest.test_chunk_boundary`

```text
 11   async def test_chunk_boundary(self):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 12   import asyncio
      6 LOAD_SMALL_INT(0)  8 LOAD_CONST(None)  10 IMPORT_NAME(asyncio)  12 STORE_FAST(asyncio)
 13   from unittest.mock import AsyncMock, Mock, call
      14 LOAD_SMALL_INT(0)  16 LOAD_CONST(('AsyncMock', 'Mock', 'call'))  18 IMPORT_NAME(unittest.mock)
      20 IMPORT_FROM(AsyncMock)  22 STORE_FAST(AsyncMock)  24 IMPORT_FROM(Mock)  26 STORE_FAST(Mock)
      28 IMPORT_FROM(call)  30 STORE_FAST(call)  32 POP_TOP
 14   from minikube_py.proxy.framing import copy_body
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(('copy_body',))  38 IMPORT_NAME(minikube_py.proxy.framing)
      40 IMPORT_FROM(copy_body)  42 STORE_FAST(copy_body)  44 POP_TOP
 16   reader = asyncio.StreamReader()
      46 LOAD_FAST_BORROW(asyncio)  48 LOAD_ATTR(StreamReader + NULL|self)  68 CALL(0)
      76 STORE_FAST(reader)
 17   writer = Mock(drain=AsyncMock())
      78 LOAD_FAST_BORROW(Mock)  80 PUSH_NULL  82 LOAD_FAST_BORROW(AsyncMock)  84 PUSH_NULL
      86 CALL(0)  94 LOAD_CONST(('drain',))  96 CALL_KW(1)  104 STORE_FAST(writer)
 18   reader.feed_data(b"3\r\nabc\r\n0\r\n\r\nnext")
      106 LOAD_FAST_BORROW(reader)  108 LOAD_ATTR(feed_data + NULL|self)  128 LOAD_CONST(b'3\r\nabc\r\n0\r\n\r\nnext')
      130 CALL(1)  138 POP_TOP
 19   await copy_body(reader, writer, "chunked")
      140 LOAD_FAST_BORROW(copy_body)  142 PUSH_NULL  144 LOAD_FAST_BORROW_LOAD_FAST_BORROW(reader, writer)
      146 LOAD_CONST('chunked')  148 CALL(3)  156 GET_AWAITABLE(0)  158 LOAD_CONST(None)
 19   await copy_body(reader, writer, "chunked")
      160 SEND(to 170)  164 YIELD_VALUE(1)  166 RESUME(3)  168 JUMP_BACKWARD_NO_INTERRUPT(to 160)
 19   await copy_body(reader, writer, "chunked")
      170 END_SEND  172 POP_TOP
 20   self.assertEqual(writer.write.call_args_list,
      174 LOAD_FAST_BORROW(self)  176 LOAD_ATTR(assertEqual + NULL|self)  196 LOAD_FAST_BORROW(writer)
      198 LOAD_ATTR(write)  218 LOAD_ATTR(call_args_list)
 21   [call(b"3\r\n"), call(b"abc"), call(b"\r\n"), call(b"0\r\n\r\n")])
      238 LOAD_FAST_BORROW(call)  240 PUSH_NULL  242 LOAD_CONST(b'3\r\n')  244 CALL(1)
      252 LOAD_FAST_BORROW(call)  254 PUSH_NULL  256 LOAD_CONST(b'abc')  258 CALL(1)
      266 LOAD_FAST_BORROW(call)  268 PUSH_NULL  270 LOAD_CONST(b'\r\n')  272 CALL(1)
      280 LOAD_FAST_BORROW(call)  282 PUSH_NULL  284 LOAD_CONST(b'0\r\n\r\n')  286 CALL(1)
      294 BUILD_LIST(4)
 20   self.assertEqual(writer.write.call_args_list,
      296 CALL(2)  304 POP_TOP
 22   self.assertEqual(await reader.readexactly(4), b"next")
      306 LOAD_FAST(self)  308 LOAD_ATTR(assertEqual + NULL|self)  328 LOAD_FAST_BORROW(reader)
      330 LOAD_ATTR(readexactly + NULL|self)  350 LOAD_SMALL_INT(4)  352 CALL(1)  360 GET_AWAITABLE(0)
      362 LOAD_CONST(None)
 22   self.assertEqual(await reader.readexactly(4), b"next")
      364 SEND(to 374)  368 YIELD_VALUE(1)  370 RESUME(3)  372 JUMP_BACKWARD_NO_INTERRUPT(to 364)
 22   self.assertEqual(await reader.readexactly(4), b"next")
      374 END_SEND  376 LOAD_CONST(b'next')  378 CALL(2)  386 POP_TOP
 23   reader.feed_eof()
      388 LOAD_FAST_BORROW(reader)  390 LOAD_ATTR(feed_eof + NULL|self)  410 CALL(0)
      418 POP_TOP
 24   with self.assertRaises(asyncio.IncompleteReadError):
      420 LOAD_FAST_BORROW(self)  422 LOAD_ATTR(assertRaises + NULL|self)  442 LOAD_FAST_BORROW(asyncio)
      444 LOAD_ATTR(IncompleteReadError)  464 CALL(1)  472 COPY(1)  474 LOAD_SPECIAL(__exit__)
      476 SWAP(2)  478 SWAP(3)  480 LOAD_SPECIAL(__enter__)  482 CALL(0)  490 POP_TOP
 25   await copy_body(reader, writer, 1)
      492 LOAD_FAST_BORROW(copy_body)  494 PUSH_NULL  496 LOAD_FAST_BORROW_LOAD_FAST_BORROW(reader, writer)
      498 LOAD_SMALL_INT(1)  500 CALL(3)  508 GET_AWAITABLE(0)  510 LOAD_CONST(None)
 25   await copy_body(reader, writer, 1)
      512 SEND(to 522)  516 YIELD_VALUE(1)  518 RESUME(3)  520 JUMP_BACKWARD_NO_INTERRUPT(to 512)
 25   await copy_body(reader, writer, 1)
      522 END_SEND  524 POP_TOP
 24   with self.assertRaises(asyncio.IncompleteReadError):
      526 LOAD_CONST(None)  528 LOAD_CONST(None)  530 LOAD_CONST(None)  532 CALL(3)
      540 POP_TOP  542 LOAD_CONST(None)  544 RETURN_VALUE
 19   await copy_body(reader, writer, "chunked")
      546 CLEANUP_THROW  548 JUMP_BACKWARD_NO_INTERRUPT(to 170)
 22   self.assertEqual(await reader.readexactly(4), b"next")
      550 CLEANUP_THROW  552 JUMP_BACKWARD_NO_INTERRUPT(to 374)
 25   await copy_body(reader, writer, 1)
      554 CLEANUP_THROW  556 JUMP_BACKWARD_NO_INTERRUPT(to 522)
 24   with self.assertRaises(asyncio.IncompleteReadError):
      558 PUSH_EXC_INFO  560 WITH_EXCEPT_START  562 TO_BOOL  570 POP_JUMP_IF_TRUE(to 578)
      574 NOT_TAKEN  576 RERAISE(2)
 24   with self.assertRaises(asyncio.IncompleteReadError):
      578 POP_TOP  580 POP_EXCEPT  582 POP_TOP  584 POP_TOP  586 POP_TOP  588 LOAD_CONST(None)
      590 RETURN_VALUE
  -   (compiler-generated)
      592 COPY(3)  594 POP_EXCEPT  596 RERAISE(1)  598 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      600 RERAISE(1)
```
