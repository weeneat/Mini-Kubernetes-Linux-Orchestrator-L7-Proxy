# 020 — Validate HTTP framing and remove connection-specific fields

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `098fce5`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/020-perf-headers.md`.

- `minikube_py/proxy/framing.py` at blob `3c6973dd18e4b2190781fdd14bd23b0a84848532`
- `test_framing.py` at blob `081290bb8360f9554c5584d491bd7e6cf0fe72ae`

`python3 -m unittest test_framing` rejected ambiguous framing. Additional checks preserved a seven-byte length and recognized chunked encoding. Parsing a four-field header averaged 9.95 µs.

The timed GET has Host, Connection, x and Content-Length fields.
Connection names x, so both are removed. Parsing allocates split fields
and an omission set proportional to header bytes and scans the input in
linear expected time. No sockets or body bytes enter this measurement.

[Step-by-step explanation](020-explain-headers.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 10,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 10000 -s 'from minikube_py.proxy.framing import parse; head=b"GET / HTTP/1.1\r\nHost: demo\r\nConnection: close, x\r\nx: abc\r\nContent-Length: 7\r\n\r\n"' 'parse(head)'
```

Batch times in ns were 95137001, 93605792, 125891481, 94615315, 104764583, 94882280, 94064630, 95837956, 96293887.

- Mean = 895,092,925 / 90,000 = **9,945.48 ns/op**.
- Idealized local target = fastest batch / 10,000 = **9,360.58 ns/op**.
  Gap = 584.90 ns/op or 6.25%.
- Practical target = third fastest batch / 10,000 = **9,461.53 ns/op**.
  Gap = 483.95 ns/op or 5.11%.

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
      46 BUILD_SET(0)  48 LOAD_CONST(frozenset({b'connection', b'proxy-authenticate', b'te', b'trailer', b'proxy-connection', b'keep-alive', b'proxy-authorization'}))
      50 SET_UPDATE(1)  52 STORE_NAME(HOP)
  8   def parse(raw):
      54 LOAD_CONST(parse)  56 MAKE_FUNCTION  58 STORE_NAME(parse)  60 LOAD_CONST(None)
      62 RETURN_VALUE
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
      962 LOAD_FAST_BORROW(tokens)  964 BUILD_SET(0)  966 LOAD_CONST(frozenset({b'content-length', b'host', b'transfer-encoding'}))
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
      54 CALL(3)  62 STORE_NAME(FramingTest)  64 LOAD_CONST(None)  66 RETURN_VALUE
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
