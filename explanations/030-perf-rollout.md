# 030 — Verify three-worker rolling replacement under continuous traffic

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `e6df683`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/030-perf-rollout.md`.

- `test_cluster.py` at blob `4836e9079e0c361cd3709fe7810417ae1a2aae35`

`python3 -m unittest -v test_cluster test_proxy test_drain` passed ten tests in 4.779 s. All three replacement PIDs served traffic, with zero errors in 1,288 GETs.

Timing includes socket waits and validation. The foreground checks scan
the samples accumulated so far. Memory grows with the number of requests
in this bounded experiment. The two versions use the same demo command.
Only the configured version and actual PIDs change. One serial client on
loopback cannot establish a universal zero-error guarantee.

[Step-by-step explanation](030-explain-rollout.md)

### Reproduce the measurement

```sh
python3 -m unittest -v test_cluster test_proxy test_drain
```

Batch times in nanoseconds, including one initial warm-up excluded from the calculations, were 97343826, 95689115, 100435336, 91492288, 104809219, 99471153, 118044710, 93821402, 94325791, 94263423, 105127040, 105274689. Each batch covers 100 complete sequential requests. The final incomplete batch also contributes to the full-run counts below.

- Mean = 1102754166 / 1100 = **1002503.79 ns/op**.
- Idealized target under best observed conditions = 91492288 / 100 = 914922.88 ns/op. Gap = 87580.91 ns/op (9.57%).
- Practical third-fastest batch = 94263423 / 100 = 942634.23 ns/op. Gap = 59869.56 ns/op (6.35%).

Each percentage is (mean / target − 1) × 100. Three batches reached the practical target. The idealized estimate assumes the fastest batch could be sustained. This finite run cannot establish a physical limit.
All 1288 timed GETs including warm-up and the tail took a combined 1299128857 ns inside the client measurement intervals. Observed 0 errors. Samples exclude client close and time between requests.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `test_cluster.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import json
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(json)  8 STORE_NAME(json)
  2   import threading
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(threading)  16 STORE_NAME(threading)
  3   from minikube_py.cli import connect, status, update
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(('connect', 'status', 'update'))  22 IMPORT_NAME(minikube_py.cli)
      24 IMPORT_FROM(connect)  26 STORE_NAME(connect)  28 IMPORT_FROM(status)  30 STORE_NAME(status)
      32 IMPORT_FROM(update)  34 STORE_NAME(update)  36 POP_TOP
  4   from contextlib import contextmanager, closing
      38 LOAD_SMALL_INT(0)  40 LOAD_CONST(('contextmanager', 'closing'))  42 IMPORT_NAME(contextlib)
      44 IMPORT_FROM(contextmanager)  46 STORE_NAME(contextmanager)  48 IMPORT_FROM(closing)
      50 STORE_NAME(closing)  52 POP_TOP
  5   from argparse import Namespace
      54 LOAD_SMALL_INT(0)  56 LOAD_CONST(('Namespace',))  58 IMPORT_NAME(argparse)
      60 IMPORT_FROM(Namespace)  62 STORE_NAME(Namespace)  64 POP_TOP
  6   from pathlib import Path
      66 LOAD_SMALL_INT(0)  68 LOAD_CONST(('Path',))  70 IMPORT_NAME(pathlib)  72 IMPORT_FROM(Path)
      74 STORE_NAME(Path)  76 POP_TOP
  7   import subprocess
      78 LOAD_SMALL_INT(0)  80 LOAD_CONST(None)  82 IMPORT_NAME(subprocess)  84 STORE_NAME(subprocess)
  8   import sys
      86 LOAD_SMALL_INT(0)  88 LOAD_CONST(None)  90 IMPORT_NAME(sys)  92 STORE_NAME(sys)
  9   import tempfile
      94 LOAD_SMALL_INT(0)  96 LOAD_CONST(None)  98 IMPORT_NAME(tempfile)  100 STORE_NAME(tempfile)
 10   import time
      102 LOAD_SMALL_INT(0)  104 LOAD_CONST(None)  106 IMPORT_NAME(time)  108 STORE_NAME(time)
 11   import unittest
      110 LOAD_SMALL_INT(0)  112 LOAD_CONST(None)  114 IMPORT_NAME(unittest)  116 STORE_NAME(unittest)
 12   from contextlib import ExitStack
      118 LOAD_SMALL_INT(0)  120 LOAD_CONST(('ExitStack',))  122 IMPORT_NAME(contextlib)
      124 IMPORT_FROM(ExitStack)  126 STORE_NAME(ExitStack)  128 POP_TOP
 13   from http.client import HTTPConnection
      130 LOAD_SMALL_INT(0)  132 LOAD_CONST(('HTTPConnection',))  134 IMPORT_NAME(http.client)
      136 IMPORT_FROM(HTTPConnection)  138 STORE_NAME(HTTPConnection)  140 POP_TOP
 15   class ClusterTest(unittest.TestCase):
      142 LOAD_BUILD_CLASS  144 PUSH_NULL  146 LOAD_CONST(ClusterTest)  148 MAKE_FUNCTION
      150 LOAD_CONST('ClusterTest')  152 LOAD_NAME(unittest)  154 LOAD_ATTR(TestCase)
      174 CALL(3)  182 STORE_NAME(ClusterTest)  184 LOAD_CONST(None)  186 RETURN_VALUE
```

#### `ClusterTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 15   class ClusterTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('ClusterTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(15)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 16   @contextmanager
      20 LOAD_NAME(contextmanager)
 17   def cluster(self):
      22 LOAD_CONST(cluster)  24 MAKE_FUNCTION
 16   @contextmanager
      26 CALL(0)
 17   def cluster(self):
      34 STORE_NAME(cluster)
 31   def test_scale(self):
      36 LOAD_CONST(test_scale)  38 MAKE_FUNCTION  40 STORE_NAME(test_scale)
 54   def test_rollout(self):
      42 LOAD_CONST(test_rollout)  44 MAKE_FUNCTION  46 STORE_NAME(test_rollout)  48 LOAD_CONST(())
      50 STORE_NAME(__static_attributes__)  52 LOAD_FAST_BORROW(__classdict__)  54 STORE_NAME(__classdictcell__)
      56 LOAD_CONST(None)  58 RETURN_VALUE
```

#### `ClusterTest.cluster`

```text
 16   @contextmanager
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 18   with ExitStack() as stack:
      6 LOAD_GLOBAL(ExitStack + NULL)  16 CALL(0)  24 COPY(1)  26 LOAD_SPECIAL(__exit__)
      28 SWAP(2)  30 SWAP(3)  32 LOAD_SPECIAL(__enter__)  34 CALL(0)  42 STORE_FAST(stack)
 19   py = [sys.executable, "-m"]
      44 LOAD_GLOBAL(sys)  54 LOAD_ATTR(executable)  74 LOAD_CONST('-m')  76 BUILD_LIST(2)
      78 STORE_FAST(py)
 20   db = ["--db", stack.enter_context(tempfile.TemporaryDirectory()) + "/state.db"]
      80 LOAD_CONST('--db')  82 LOAD_FAST_BORROW(stack)  84 LOAD_ATTR(enter_context + NULL|self)
      104 LOAD_GLOBAL(tempfile)  114 LOAD_ATTR(TemporaryDirectory)  134 PUSH_NULL
      136 CALL(0)  144 CALL(1)  152 LOAD_CONST('/state.db')  154 BINARY_OP(+)  166 BUILD_LIST(2)
      168 STORE_FAST(db)
 21   cli = py + ["minikube_py.cli"] + db
      170 LOAD_FAST_BORROW(py)  172 LOAD_CONST('minikube_py.cli')  174 BUILD_LIST(1)
      176 BINARY_OP(+)  188 LOAD_FAST_BORROW(db)  190 BINARY_OP(+)  202 STORE_FAST(cli)
 22   subprocess.check_output(cli + ["apply", "demo.json"])
      204 LOAD_GLOBAL(subprocess)  214 LOAD_ATTR(check_output)  234 PUSH_NULL  236 LOAD_FAST_BORROW(cli)
      238 LOAD_CONST('apply')  240 LOAD_CONST('demo.json')  242 BUILD_LIST(2)  244 BINARY_OP(+)
      256 CALL(1)  264 POP_TOP
 23   agent = stack.enter_context(subprocess.Popen(py + ["minikube_py.agent.run"] + db))
      266 LOAD_FAST_BORROW(stack)  268 LOAD_ATTR(enter_context + NULL|self)  288 LOAD_GLOBAL(subprocess)
      298 LOAD_ATTR(Popen)  318 PUSH_NULL  320 LOAD_FAST_BORROW(py)  322 LOAD_CONST('minikube_py.agent.run')
      324 BUILD_LIST(1)  326 BINARY_OP(+)  338 LOAD_FAST_BORROW(db)  340 BINARY_OP(+)
      352 CALL(1)  360 CALL(1)  368 STORE_FAST(agent)
 24   stack.callback(agent.terminate)
      370 LOAD_FAST_BORROW(stack)  372 LOAD_ATTR(callback + NULL|self)  392 LOAD_FAST_BORROW(agent)
      394 LOAD_ATTR(terminate)  414 CALL(1)  422 POP_TOP
 25   args = py + ["minikube_py.proxy.run", "demo", "--port", "0"] + db
      424 LOAD_FAST_BORROW(py)  426 BUILD_LIST(0)  428 LOAD_CONST(('minikube_py.proxy.run', 'demo', '--port', '0'))
      430 LIST_EXTEND(1)  432 BINARY_OP(+)  444 LOAD_FAST_BORROW(db)  446 BINARY_OP(+)
      458 STORE_FAST(args)
 26   proxy = stack.enter_context(subprocess.Popen(args, stdout=subprocess.PIPE))
      460 LOAD_FAST_BORROW(stack)  462 LOAD_ATTR(enter_context + NULL|self)  482 LOAD_GLOBAL(subprocess)
      492 LOAD_ATTR(Popen)  512 PUSH_NULL  514 LOAD_FAST_BORROW(args)  516 LOAD_GLOBAL(subprocess)
      526 LOAD_ATTR(PIPE)  546 LOAD_CONST(('stdout',))  548 CALL_KW(2)  556 CALL(1)
      564 STORE_FAST(proxy)
 27   stack.callback(proxy.terminate)
      566 LOAD_FAST_BORROW(stack)  568 LOAD_ATTR(callback + NULL|self)  588 LOAD_FAST_BORROW(proxy)
      590 LOAD_ATTR(terminate)  610 CALL(1)  618 POP_TOP
 28   port = int(proxy.stdout.readline())
      620 LOAD_GLOBAL(int + NULL)  630 LOAD_FAST_BORROW(proxy)  632 LOAD_ATTR(stdout)
      652 LOAD_ATTR(readline + NULL|self)  672 CALL(0)  680 CALL(1)  688 STORE_FAST(port)
 29   yield cli, port
      690 LOAD_FAST_BORROW_LOAD_FAST_BORROW(cli, port)  692 BUILD_TUPLE(2)  694 YIELD_VALUE(0)
      696 RESUME(1)  698 POP_TOP
 18   with ExitStack() as stack:
      700 LOAD_CONST(None)  702 LOAD_CONST(None)  704 LOAD_CONST(None)  706 CALL(3)
      714 POP_TOP  716 LOAD_CONST(None)  718 RETURN_VALUE  720 PUSH_EXC_INFO  722 WITH_EXCEPT_START
      724 TO_BOOL  732 POP_JUMP_IF_TRUE(to 740)  736 NOT_TAKEN  738 RERAISE(2)
 18   with ExitStack() as stack:
      740 POP_TOP  742 POP_EXCEPT  744 POP_TOP  746 POP_TOP  748 POP_TOP  750 LOAD_CONST(None)
      752 RETURN_VALUE
  -   (compiler-generated)
      754 COPY(3)  756 POP_EXCEPT  758 RERAISE(1)  760 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      762 RERAISE(1)
```

#### `ClusterTest.test_scale`

```text
 31   def test_scale(self):
      0 RESUME(0)
 32   with self.cluster() as (cli, port):
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(cluster + NULL|self)  24 CALL(0)  32 COPY(1)
      34 LOAD_SPECIAL(__exit__)  36 SWAP(2)  38 SWAP(3)  40 LOAD_SPECIAL(__enter__)
      42 CALL(0)  50 UNPACK_SEQUENCE(2)  54 STORE_FAST_STORE_FAST(cli, port)
 33   for count in (3, 1, 0):
      56 LOAD_CONST((3, 1, 0))  58 GET_ITER
 33   for count in (3, 1, 0):
      60 EXTENDED_ARG(1)  62 FOR_ITER(to 1066)  66 STORE_FAST(count)
 34   subprocess.check_output(cli + ["scale", "demo", str(count)])
      68 LOAD_GLOBAL(subprocess)  78 LOAD_ATTR(check_output)  98 PUSH_NULL  100 LOAD_FAST_BORROW(cli)
      102 LOAD_CONST('scale')  104 LOAD_CONST('demo')  106 LOAD_GLOBAL(str + NULL)
      116 LOAD_FAST_BORROW(count)  118 CALL(1)  126 BUILD_LIST(3)  128 BINARY_OP(+)
      140 CALL(1)  148 POP_TOP
 35   for _ in range(30):
      150 LOAD_GLOBAL(range + NULL)  160 LOAD_SMALL_INT(30)  162 CALL(1)  170 GET_ITER
 35   for _ in range(30):
      172 FOR_ITER(to 508)  176 STORE_FAST(_)
 36   time.sleep(0.1)
      178 LOAD_GLOBAL(time)  188 LOAD_ATTR(sleep)  208 PUSH_NULL  210 LOAD_CONST(0.1)
      212 CALL(1)  220 POP_TOP
 37   rows = json.loads(subprocess.check_output(cli + ["status"]))["inventory"]
      222 LOAD_GLOBAL(json)  232 LOAD_ATTR(loads)  252 PUSH_NULL  254 LOAD_GLOBAL(subprocess)
      264 LOAD_ATTR(check_output)  284 PUSH_NULL  286 LOAD_FAST_BORROW(cli)  288 LOAD_CONST('status')
      290 BUILD_LIST(1)  292 BINARY_OP(+)  304 CALL(1)  312 CALL(1)  320 LOAD_CONST('inventory')
      322 BINARY_OP([])  334 STORE_FAST(rows)
 38   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      336 LOAD_FAST_BORROW(rows)  338 POP_JUMP_IF_NOT_NONE(to 348)  342 NOT_TAKEN
      344 JUMP_BACKWARD(to 172)
 38   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      348 LOAD_GLOBAL(len + NULL)  358 LOAD_FAST_BORROW(rows)  360 CALL(1)  368 LOAD_FAST_BORROW(count)
      370 COMPARE_OP(bool(==))  374 POP_JUMP_IF_TRUE(to 384)  378 NOT_TAKEN  380 JUMP_BACKWARD(to 172)
 38   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      384 LOAD_GLOBAL(all)  394 COPY(1)  396 LOAD_COMMON_CONSTANT(<built-in function all>)
      398 IS_OP(is)  400 POP_JUMP_IF_FALSE(to 460)  404 NOT_TAKEN  406 POP_TOP  408 LOAD_CONST(<genexpr>)
      410 MAKE_FUNCTION  412 LOAD_FAST_BORROW(rows)  414 GET_ITER  416 CALL(0)
 38   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      424 FOR_ITER(to 452)  428 TO_BOOL  436 POP_JUMP_IF_FALSE(to 446)  440 NOT_TAKEN
      442 JUMP_BACKWARD(to 424)
 38   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      446 POP_ITER  448 LOAD_CONST(False)  450 JUMP_FORWARD(to 486)
 38   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      452 END_FOR  454 POP_ITER  456 LOAD_CONST(True)  458 JUMP_FORWARD(to 486)
 38   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      460 PUSH_NULL  462 LOAD_CONST(<genexpr>)  464 MAKE_FUNCTION  466 LOAD_FAST_BORROW(rows)
      468 GET_ITER  470 CALL(0)  478 CALL(1)
 38   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      486 TO_BOOL  494 POP_JUMP_IF_TRUE(to 504)  498 NOT_TAKEN  500 JUMP_BACKWARD(to 172)
 39   break
      504 POP_TOP  506 JUMP_FORWARD(to 546)
 35   for _ in range(30):
      508 END_FOR  510 POP_ITER
 41   self.fail("inventory failed to converge")
      512 LOAD_FAST_BORROW(self)  514 LOAD_ATTR(fail + NULL|self)  534 LOAD_CONST('inventory failed to converge')
      536 CALL(1)  544 POP_TOP
 42   time.sleep(0.25)
      546 LOAD_GLOBAL(time)  556 LOAD_ATTR(sleep)  576 PUSH_NULL  578 LOAD_CONST(0.25)
      580 CALL(1)  588 POP_TOP
 43   seen = set()
      590 LOAD_GLOBAL(set + NULL)  600 CALL(0)  608 STORE_FAST(seen)
 44   for _ in range(6):
      610 LOAD_GLOBAL(range + NULL)  620 LOAD_SMALL_INT(6)  622 CALL(1)  630 GET_ITER
 44   for _ in range(6):
      632 FOR_ITER(to 976)  636 STORE_FAST(_)
 45   client = HTTPConnection("127.0.0.1", port, timeout=2)
      638 LOAD_GLOBAL(HTTPConnection + NULL)  648 LOAD_CONST('127.0.0.1')  650 LOAD_FAST_BORROW(port)
      652 LOAD_SMALL_INT(2)  654 LOAD_CONST(('timeout',))  656 CALL_KW(3)  664 STORE_FAST(client)
 46   client.request("GET", "/")
      666 LOAD_FAST_BORROW(client)  668 LOAD_ATTR(request + NULL|self)  688 LOAD_CONST('GET')
      690 LOAD_CONST('/')  692 CALL(2)  700 POP_TOP
 47   with client.getresponse() as reply:
      702 LOAD_FAST_BORROW(client)  704 LOAD_ATTR(getresponse + NULL|self)  724 CALL(0)
      732 COPY(1)  734 LOAD_SPECIAL(__exit__)  736 SWAP(2)  738 SWAP(3)  740 LOAD_SPECIAL(__enter__)
      742 CALL(0)  750 STORE_FAST(reply)
 48   self.assertEqual(reply.status, 200 if count else 503)
      752 LOAD_FAST(self)  754 LOAD_ATTR(assertEqual + NULL|self)  774 LOAD_FAST_BORROW(reply)
      776 LOAD_ATTR(status)  796 LOAD_FAST_BORROW(count)  798 TO_BOOL  806 POP_JUMP_IF_FALSE(to 816)
      810 NOT_TAKEN  812 LOAD_SMALL_INT(200)  814 JUMP_FORWARD(to 818)
 48   self.assertEqual(reply.status, 200 if count else 503)
      816 LOAD_CONST(503)
 48   self.assertEqual(reply.status, 200 if count else 503)
      818 CALL(2)  826 POP_TOP
 49   if count:
      828 LOAD_FAST_BORROW(count)  830 TO_BOOL  838 POP_JUMP_IF_FALSE(to 924)  842 NOT_TAKEN
 50   seen.add(int(reply.read()))
      844 LOAD_FAST_BORROW(seen)  846 LOAD_ATTR(add + NULL|self)  866 LOAD_GLOBAL(int + NULL)
      876 LOAD_FAST_BORROW(reply)  878 LOAD_ATTR(read + NULL|self)  898 CALL(0)  906 CALL(1)
      914 CALL(1)  922 POP_TOP
 47   with client.getresponse() as reply:
      924 LOAD_CONST(None)  926 LOAD_CONST(None)  928 LOAD_CONST(None)  930 CALL(3)
      938 POP_TOP
 51   client.close()
      940 LOAD_FAST_BORROW(client)  942 LOAD_ATTR(close + NULL|self)  962 CALL(0)
      970 POP_TOP  972 JUMP_BACKWARD(to 632)
 44   for _ in range(6):
      976 END_FOR  978 POP_ITER
 52   self.assertEqual(seen, {row["pid"] for row in rows})
      980 LOAD_FAST(self)  982 LOAD_ATTR(assertEqual + NULL|self)  1002 LOAD_FAST(seen)
      1004 LOAD_FAST_CHECK(rows)  1006 GET_ITER  1008 LOAD_FAST_AND_CLEAR(row)  1010 SWAP(2)
      1012 BUILD_SET(0)  1014 SWAP(2)
 52   self.assertEqual(seen, {row["pid"] for row in rows})
      1016 FOR_ITER(to 1042)  1020 STORE_FAST_LOAD_FAST(row, row)  1022 LOAD_CONST('pid')
      1024 BINARY_OP([])  1036 SET_ADD(2)  1038 JUMP_BACKWARD(to 1016)
 52   self.assertEqual(seen, {row["pid"] for row in rows})
      1042 END_FOR  1044 POP_ITER  1046 SWAP(2)  1048 STORE_FAST(row)  1050 CALL(2)  1058 POP_TOP
      1060 EXTENDED_ARG(1)  1062 JUMP_BACKWARD(to 60)
 33   for count in (3, 1, 0):
      1066 END_FOR  1068 POP_ITER
 32   with self.cluster() as (cli, port):
      1070 LOAD_CONST(None)  1072 LOAD_CONST(None)  1074 LOAD_CONST(None)  1076 CALL(3)
      1084 POP_TOP  1086 LOAD_CONST(None)  1088 RETURN_VALUE
 47   with client.getresponse() as reply:
      1090 PUSH_EXC_INFO  1092 WITH_EXCEPT_START  1094 TO_BOOL  1102 POP_JUMP_IF_TRUE(to 1110)
      1106 NOT_TAKEN  1108 RERAISE(2)
 47   with client.getresponse() as reply:
      1110 POP_TOP  1112 POP_EXCEPT  1114 POP_TOP  1116 POP_TOP  1118 POP_TOP  1120 JUMP_BACKWARD_NO_INTERRUPT(to 940)
  -   (compiler-generated)
      1122 COPY(3)  1124 POP_EXCEPT  1126 RERAISE(1)  1128 SWAP(2)  1130 POP_TOP
 52   self.assertEqual(seen, {row["pid"] for row in rows})
      1132 SWAP(2)  1134 STORE_FAST(row)  1136 RERAISE(0)
 32   with self.cluster() as (cli, port):
      1138 PUSH_EXC_INFO  1140 WITH_EXCEPT_START  1142 TO_BOOL  1150 POP_JUMP_IF_TRUE(to 1158)
      1154 NOT_TAKEN  1156 RERAISE(2)
 32   with self.cluster() as (cli, port):
      1158 POP_TOP  1160 POP_EXCEPT  1162 POP_TOP  1164 POP_TOP  1166 POP_TOP  1168 LOAD_CONST(None)
      1170 RETURN_VALUE
  -   (compiler-generated)
      1172 COPY(3)  1174 POP_EXCEPT  1176 RERAISE(1)
```

#### `ClusterTest.test_scale.<locals>.<genexpr>`

```text
 38   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 38   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      8 FOR_ITER(to 38)  12 STORE_FAST_LOAD_FAST(r, r)  14 LOAD_CONST('ready')  16 BINARY_OP([])
      28 YIELD_VALUE(0)  30 RESUME(5)  32 POP_TOP  34 JUMP_BACKWARD(to 8)
 38   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      38 END_FOR  40 POP_ITER  42 LOAD_CONST(None)  44 RETURN_VALUE
  -   (compiler-generated)
      46 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  48 RERAISE(1)
```

#### `ClusterTest.test_rollout`

```text
  -   (compiler-generated)
      0 MAKE_CELL(self)  2 MAKE_CELL(done)  4 MAKE_CELL(errors)  6 MAKE_CELL(port)  8 MAKE_CELL(samples)
 54   def test_rollout(self):
      10 RESUME(0)
 55   done = threading.Event()
      12 LOAD_GLOBAL(threading)  22 LOAD_ATTR(Event)  42 PUSH_NULL  44 CALL(0)  52 STORE_DEREF(done)
 56   samples, errors = [], []
      54 BUILD_LIST(0)  56 BUILD_LIST(0)  58 SWAP(2)  60 STORE_DEREF(samples)  62 STORE_DEREF(errors)
 57   def load():
      64 LOAD_FAST_BORROW(done)  66 LOAD_FAST_BORROW(errors)  68 LOAD_FAST_BORROW(port)
      70 LOAD_FAST_BORROW(samples)  72 LOAD_FAST_BORROW(self)  74 BUILD_TUPLE(5)  76 LOAD_CONST(load)
      78 MAKE_FUNCTION  80 SET_FUNCTION_ATTRIBUTE(closure)  82 STORE_FAST(load)
 68   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      84 LOAD_DEREF(self)  86 LOAD_ATTR(cluster + NULL|self)  106 CALL(0)  114 COPY(1)
      116 LOAD_SPECIAL(__exit__)  118 SWAP(2)  120 SWAP(3)  122 LOAD_SPECIAL(__enter__)
      124 CALL(0)  132 UNPACK_SEQUENCE(2)  136 STORE_FAST(cli)  138 STORE_DEREF(port)
      140 LOAD_GLOBAL(closing + NULL)  150 LOAD_GLOBAL(connect + NULL)  160 LOAD_FAST_BORROW(cli)
      162 LOAD_CONST(-1)  164 BINARY_OP([])  176 CALL(1)  184 CALL(1)  192 COPY(1)  194 LOAD_SPECIAL(__exit__)
      196 SWAP(2)  198 SWAP(3)  200 LOAD_SPECIAL(__enter__)  202 CALL(0)  210 STORE_FAST(db)
 69   time.sleep(1)
      212 LOAD_GLOBAL(time)  222 LOAD_ATTR(sleep)  242 PUSH_NULL  244 LOAD_SMALL_INT(1)
      246 CALL(1)  254 POP_TOP
 70   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      256 LOAD_GLOBAL(status + NULL)  266 LOAD_FAST_BORROW(db)  268 CALL(1)  276 LOAD_CONST('inventory')
      278 BINARY_OP([])  290 GET_ITER  292 LOAD_FAST_AND_CLEAR(r)  294 SWAP(2)  296 BUILD_SET(0)
      298 SWAP(2)
 70   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      300 FOR_ITER(to 360)  304 STORE_FAST_LOAD_FAST(r, r)  306 LOAD_CONST('ready')
      308 BINARY_OP([])  320 TO_BOOL  328 POP_JUMP_IF_TRUE(to 338)  332 NOT_TAKEN  334 JUMP_BACKWARD(to 300)
 70   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      338 LOAD_FAST_BORROW(r)  340 LOAD_CONST('pid')  342 BINARY_OP([])  354 SET_ADD(2)
      356 JUMP_BACKWARD(to 300)
 70   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      360 END_FOR  362 POP_ITER  364 STORE_FAST(old)  366 STORE_FAST(r)
 71   self.assertEqual(len(old), 3)
      368 LOAD_DEREF(self)  370 LOAD_ATTR(assertEqual + NULL|self)  390 LOAD_GLOBAL(len + NULL)
      400 LOAD_FAST_BORROW(old)  402 CALL(1)  410 LOAD_SMALL_INT(3)  412 CALL(2)  420 POP_TOP
 72   thread = threading.Thread(target=load)
      422 LOAD_GLOBAL(threading)  432 LOAD_ATTR(Thread)  452 PUSH_NULL  454 LOAD_FAST_BORROW(load)
      456 LOAD_CONST(('target',))  458 CALL_KW(1)  466 STORE_FAST(thread)
 73   thread.start()
      468 LOAD_FAST_BORROW(thread)  470 LOAD_ATTR(start + NULL|self)  490 CALL(0)
      498 POP_TOP
 74   try:
      500 NOP
 75   path = Path(cli[-1]).with_suffix(".json")
      502 LOAD_GLOBAL(Path + NULL)  512 LOAD_FAST_BORROW(cli)  514 LOAD_CONST(-1)
      516 BINARY_OP([])  528 CALL(1)  536 LOAD_ATTR(with_suffix + NULL|self)  556 LOAD_CONST('.json')
      558 CALL(1)  566 STORE_FAST(path)
 76   path.write_text(json.dumps(dict(status(db)["desired"]["demo"], version="v2")))
      568 LOAD_FAST_BORROW(path)  570 LOAD_ATTR(write_text + NULL|self)  590 LOAD_GLOBAL(json)
      600 LOAD_ATTR(dumps)  620 PUSH_NULL  622 LOAD_GLOBAL(dict + NULL)  632 LOAD_GLOBAL(status + NULL)
      642 LOAD_FAST_BORROW(db)  644 CALL(1)  652 LOAD_CONST('desired')  654 BINARY_OP([])
      666 LOAD_CONST('demo')  668 BINARY_OP([])  680 LOAD_CONST('v2')  682 LOAD_CONST(('version',))
      684 CALL_KW(2)  692 CALL(1)  700 CALL(1)  708 POP_TOP
 77   update(db, Namespace(action="apply", file=path))
      710 LOAD_GLOBAL(update + NULL)  720 LOAD_FAST_BORROW(db)  722 LOAD_GLOBAL(Namespace + NULL)
      732 LOAD_CONST('apply')  734 LOAD_FAST_BORROW(path)  736 LOAD_CONST(('action', 'file'))
      738 CALL_KW(2)  746 CALL(2)  754 POP_TOP
 78   for _ in range(100):
      756 LOAD_GLOBAL(range + NULL)  766 LOAD_SMALL_INT(100)  768 CALL(1)  776 GET_ITER
 78   for _ in range(100):
      778 FOR_ITER(to 1070)  782 STORE_FAST(_)
 79   time.sleep(0.1)
      784 LOAD_GLOBAL(time)  794 LOAD_ATTR(sleep)  814 PUSH_NULL  816 LOAD_CONST(0.1)
      818 CALL(1)  826 POP_TOP
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      828 LOAD_GLOBAL(status + NULL)  838 LOAD_FAST_BORROW(db)  840 CALL(1)  848 LOAD_CONST('inventory')
      850 BINARY_OP([])  862 GET_ITER  864 LOAD_FAST_AND_CLEAR(r)  866 SWAP(2)  868 BUILD_SET(0)
      870 SWAP(2)
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      872 FOR_ITER(to 964)  876 STORE_FAST_LOAD_FAST(r, r)  878 LOAD_CONST('ready')
      880 BINARY_OP([])  892 TO_BOOL  900 POP_JUMP_IF_TRUE(to 910)  904 NOT_TAKEN  906 JUMP_BACKWARD(to 872)
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      910 LOAD_FAST_BORROW(r)  912 LOAD_CONST('version')  914 BINARY_OP([])  926 LOAD_CONST('v2')
      928 COMPARE_OP(bool(==))  932 POP_JUMP_IF_TRUE(to 942)  936 NOT_TAKEN  938 JUMP_BACKWARD(to 872)
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      942 LOAD_FAST_BORROW(r)  944 LOAD_CONST('pid')  946 BINARY_OP([])  958 SET_ADD(2)
      960 JUMP_BACKWARD(to 872)
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      964 END_FOR  966 POP_ITER  968 STORE_FAST(new)  970 STORE_FAST(r)
 81   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      972 LOAD_GLOBAL(len + NULL)  982 LOAD_FAST_BORROW(new)  984 CALL(1)  992 LOAD_SMALL_INT(3)
      994 COMPARE_OP(bool(==))  998 POP_JUMP_IF_TRUE(to 1008)  1002 NOT_TAKEN  1004 JUMP_BACKWARD(to 778)
 81   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      1008 LOAD_FAST(new)  1010 LOAD_DEREF(samples)  1012 GET_ITER  1014 LOAD_FAST_AND_CLEAR(pid)
      1016 LOAD_FAST_AND_CLEAR(_)  1018 SWAP(3)  1020 BUILD_SET(0)  1022 SWAP(2)
 81   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      1024 FOR_ITER(to 1042)  1028 UNPACK_SEQUENCE(2)  1032 STORE_FAST_STORE_FAST(pid, _)
      1034 LOAD_FAST_BORROW(pid)  1036 SET_ADD(2)  1038 JUMP_BACKWARD(to 1024)
 81   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      1042 END_FOR  1044 POP_ITER  1046 SWAP(3)  1048 STORE_FAST(_)  1050 STORE_FAST(pid)
      1052 COMPARE_OP(bool(<=))  1056 POP_JUMP_IF_TRUE(to 1066)  1060 NOT_TAKEN  1062 JUMP_BACKWARD(to 778)
 82   break
      1066 POP_TOP  1068 JUMP_FORWARD(to 1108)
 78   for _ in range(100):
      1070 END_FOR  1072 POP_ITER
 84   self.fail("replacement workers did not all receive traffic")
      1074 LOAD_DEREF(self)  1076 LOAD_ATTR(fail + NULL|self)  1096 LOAD_CONST('replacement workers did not all receive traffic')
      1098 CALL(1)  1106 POP_TOP
 86   done.set()
      1108 LOAD_DEREF(done)  1110 LOAD_ATTR(set + NULL|self)  1130 CALL(0)  1138 POP_TOP
 87   thread.join()
      1140 LOAD_FAST_BORROW(thread)  1142 LOAD_ATTR(join + NULL|self)  1162 CALL(0)
      1170 POP_TOP
 88   self.assertFalse(old & new)
      1172 LOAD_DEREF(self)  1174 LOAD_ATTR(assertFalse + NULL|self)  1194 LOAD_FAST_BORROW(old)
      1196 LOAD_FAST_CHECK(new)  1198 BINARY_OP(&)  1210 CALL(1)  1218 POP_TOP
 89   print(len(samples), len(errors), sum(t for _, t in samples))
      1220 LOAD_GLOBAL(print + NULL)  1230 LOAD_GLOBAL(len + NULL)  1240 LOAD_DEREF(samples)
      1242 CALL(1)  1250 LOAD_GLOBAL(len + NULL)  1260 LOAD_DEREF(errors)  1262 CALL(1)
      1270 LOAD_GLOBAL(sum + NULL)  1280 LOAD_CONST(<genexpr>)  1282 MAKE_FUNCTION
      1284 LOAD_DEREF(samples)  1286 GET_ITER  1288 CALL(0)  1296 CALL(1)  1304 CALL(3)
      1312 POP_TOP
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1314 LOAD_GLOBAL(print + NULL)  1324 LOAD_GLOBAL(range + NULL)  1334 LOAD_SMALL_INT(0)
      1336 LOAD_GLOBAL(len + NULL)  1346 LOAD_DEREF(samples)  1348 CALL(1)  1356 LOAD_SMALL_INT(99)
      1358 BINARY_OP(-)  1370 LOAD_SMALL_INT(100)  1372 CALL(3)  1380 GET_ITER  1382 LOAD_FAST_AND_CLEAR(i)
      1384 SWAP(2)  1386 BUILD_LIST(0)  1388 SWAP(2)
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1390 FOR_ITER(to 1454)  1394 STORE_FAST(i)  1396 LOAD_GLOBAL(sum + NULL)  1406 LOAD_CONST(<genexpr>)
      1408 MAKE_FUNCTION  1410 LOAD_DEREF(samples)  1412 LOAD_FAST_BORROW_LOAD_FAST_BORROW(i, i)
      1414 LOAD_SMALL_INT(100)  1416 BINARY_OP(+)  1428 BINARY_SLICE  1430 GET_ITER
      1432 CALL(0)  1440 CALL(1)  1448 LIST_APPEND(2)  1450 JUMP_BACKWARD(to 1390)
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1454 END_FOR  1456 POP_ITER  1458 SWAP(2)  1460 STORE_FAST(i)  1462 CALL(1)  1470 POP_TOP
 91   self.assertFalse(errors, errors[:3])
      1472 LOAD_DEREF(self)  1474 LOAD_ATTR(assertFalse + NULL|self)  1494 LOAD_DEREF(errors)
      1496 LOAD_DEREF(errors)  1498 LOAD_CONST(slice(None, 3, None))  1500 BINARY_OP([])
      1512 CALL(2)  1520 POP_TOP
 68   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1522 LOAD_CONST(None)  1524 LOAD_CONST(None)  1526 LOAD_CONST(None)  1528 CALL(3)
      1536 POP_TOP
 68   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1538 LOAD_CONST(None)  1540 LOAD_CONST(None)  1542 LOAD_CONST(None)  1544 CALL(3)
      1552 POP_TOP  1554 LOAD_CONST(None)  1556 RETURN_VALUE
  -   (compiler-generated)
      1558 SWAP(2)  1560 POP_TOP
 70   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      1562 SWAP(2)  1564 STORE_FAST(r)  1566 RERAISE(0)
  -   (compiler-generated)
      1568 SWAP(2)  1570 POP_TOP
 80   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      1572 SWAP(2)  1574 STORE_FAST(r)  1576 RERAISE(0)
  -   (compiler-generated)
      1578 SWAP(2)  1580 POP_TOP
 81   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      1582 SWAP(3)  1584 STORE_FAST(_)  1586 STORE_FAST(pid)  1588 RERAISE(0)
  -   (compiler-generated)
      1590 PUSH_EXC_INFO
 86   done.set()
      1592 LOAD_DEREF(done)  1594 LOAD_ATTR(set + NULL|self)  1614 CALL(0)  1622 POP_TOP
 87   thread.join()
      1624 LOAD_FAST(thread)  1626 LOAD_ATTR(join + NULL|self)  1646 CALL(0)  1654 POP_TOP
      1656 RERAISE(0)
  -   (compiler-generated)
      1658 COPY(3)  1660 POP_EXCEPT  1662 RERAISE(1)  1664 SWAP(2)  1666 POP_TOP
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1668 SWAP(2)  1670 STORE_FAST(i)  1672 RERAISE(0)
 68   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1674 PUSH_EXC_INFO  1676 WITH_EXCEPT_START  1678 TO_BOOL  1686 POP_JUMP_IF_TRUE(to 1694)
      1690 NOT_TAKEN  1692 RERAISE(2)
 68   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1694 POP_TOP  1696 POP_EXCEPT  1698 POP_TOP  1700 POP_TOP  1702 POP_TOP  1704 JUMP_BACKWARD_NO_INTERRUPT(to 1538)
  -   (compiler-generated)
      1706 COPY(3)  1708 POP_EXCEPT  1710 RERAISE(1)
 68   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1712 PUSH_EXC_INFO  1714 WITH_EXCEPT_START  1716 TO_BOOL  1724 POP_JUMP_IF_TRUE(to 1732)
      1728 NOT_TAKEN  1730 RERAISE(2)
 68   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1732 POP_TOP  1734 POP_EXCEPT  1736 POP_TOP  1738 POP_TOP  1740 POP_TOP  1742 LOAD_CONST(None)
      1744 RETURN_VALUE
  -   (compiler-generated)
      1746 COPY(3)  1748 POP_EXCEPT  1750 RERAISE(1)
```

#### `ClusterTest.test_rollout.<locals>.load`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(5)
 57   def load():
      2 RESUME(0)
 58   while not done.is_set():
      4 LOAD_DEREF(done)  6 LOAD_ATTR(is_set + NULL|self)  26 CALL(0)  34 TO_BOOL  42 POP_JUMP_IF_TRUE(to 470)
      46 NOT_TAKEN
 59   before = time.perf_counter_ns()
      48 LOAD_GLOBAL(time)  58 LOAD_ATTR(perf_counter_ns)  78 PUSH_NULL  80 CALL(0)
      88 STORE_FAST(before)
 60   try:
      90 NOP
 61   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      92 LOAD_GLOBAL(closing + NULL)  102 LOAD_GLOBAL(HTTPConnection + NULL)  112 LOAD_CONST('127.0.0.1')
      114 LOAD_DEREF(port)  116 LOAD_SMALL_INT(2)  118 LOAD_CONST(('timeout',))  120 CALL_KW(3)
      128 CALL(1)  136 COPY(1)  138 LOAD_SPECIAL(__exit__)  140 SWAP(2)  142 SWAP(3)  144 LOAD_SPECIAL(__enter__)
      146 CALL(0)  154 STORE_FAST(client)
 62   client.request("GET", "/")
      156 LOAD_FAST_BORROW(client)  158 LOAD_ATTR(request + NULL|self)  178 LOAD_CONST('GET')
      180 LOAD_CONST('/')  182 CALL(2)  190 POP_TOP
 63   with client.getresponse() as reply:
      192 LOAD_FAST_BORROW(client)  194 LOAD_ATTR(getresponse + NULL|self)  214 CALL(0)
      222 COPY(1)  224 LOAD_SPECIAL(__exit__)  226 SWAP(2)  228 SWAP(3)  230 LOAD_SPECIAL(__enter__)
      232 CALL(0)  240 STORE_FAST(reply)
 64   self.assertEqual(reply.status, 200)
      242 LOAD_DEREF(self)  244 LOAD_ATTR(assertEqual + NULL|self)  264 LOAD_FAST_BORROW(reply)
      266 LOAD_ATTR(status)  286 LOAD_SMALL_INT(200)  288 CALL(2)  296 POP_TOP
 65   samples.append((int(reply.read()), time.perf_counter_ns() - before))
      298 LOAD_DEREF(samples)  300 LOAD_ATTR(append + NULL|self)  320 LOAD_GLOBAL(int + NULL)
      330 LOAD_FAST_BORROW(reply)  332 LOAD_ATTR(read + NULL|self)  352 CALL(0)  360 CALL(1)
      368 LOAD_GLOBAL(time)  378 LOAD_ATTR(perf_counter_ns)  398 PUSH_NULL  400 CALL(0)
      408 LOAD_FAST_BORROW(before)  410 BINARY_OP(-)  422 BUILD_TUPLE(2)  424 CALL(1)
      432 POP_TOP
 63   with client.getresponse() as reply:
      434 LOAD_CONST(None)  436 LOAD_CONST(None)  438 LOAD_CONST(None)  440 CALL(3)
      448 POP_TOP
 61   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      450 LOAD_CONST(None)  452 LOAD_CONST(None)  454 LOAD_CONST(None)  456 CALL(3)
      464 POP_TOP  466 JUMP_BACKWARD(to 4)
 58   while not done.is_set():
      470 LOAD_CONST(None)  472 RETURN_VALUE
 63   with client.getresponse() as reply:
      474 PUSH_EXC_INFO  476 WITH_EXCEPT_START  478 TO_BOOL  486 POP_JUMP_IF_TRUE(to 494)
      490 NOT_TAKEN  492 RERAISE(2)
 63   with client.getresponse() as reply:
      494 POP_TOP  496 POP_EXCEPT  498 POP_TOP  500 POP_TOP  502 POP_TOP  504 JUMP_BACKWARD_NO_INTERRUPT(to 450)
  -   (compiler-generated)
      506 COPY(3)  508 POP_EXCEPT  510 RERAISE(1)
 61   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      512 PUSH_EXC_INFO  514 WITH_EXCEPT_START  516 TO_BOOL  524 POP_JUMP_IF_TRUE(to 532)
      528 NOT_TAKEN  530 RERAISE(2)
 61   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      532 POP_TOP  534 POP_EXCEPT  536 POP_TOP  538 POP_TOP  540 POP_TOP  542 EXTENDED_ARG(1)
      544 JUMP_BACKWARD(to 4)
  -   (compiler-generated)
      548 COPY(3)  550 POP_EXCEPT  552 RERAISE(1)  554 PUSH_EXC_INFO
 66   except Exception as error:
      556 LOAD_GLOBAL(Exception)  566 CHECK_EXC_MATCH  568 POP_JUMP_IF_FALSE(to 650)
      572 NOT_TAKEN  574 STORE_FAST(error)
 67   errors.append(str(error))
      576 LOAD_DEREF(errors)  578 LOAD_ATTR(append + NULL|self)  598 LOAD_GLOBAL(str + NULL)
      608 LOAD_FAST(error)  610 CALL(1)  618 CALL(1)  626 POP_TOP  628 POP_EXCEPT  630 LOAD_CONST(None)
      632 STORE_FAST(error)  634 DELETE_FAST(error)  636 EXTENDED_ARG(1)  638 JUMP_BACKWARD(to 4)
  -   (compiler-generated)
      642 LOAD_CONST(None)  644 STORE_FAST(error)  646 DELETE_FAST(error)  648 RERAISE(1)
 66   except Exception as error:
      650 RERAISE(0)
  -   (compiler-generated)
      652 COPY(3)  654 POP_EXCEPT  656 RERAISE(1)
```

#### `ClusterTest.test_rollout.<locals>.<genexpr>`

```text
 89   print(len(samples), len(errors), sum(t for _, t in samples))
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 89   print(len(samples), len(errors), sum(t for _, t in samples))
      8 FOR_ITER(to 30)  12 UNPACK_SEQUENCE(2)  16 STORE_FAST_STORE_FAST(_, t)  18 LOAD_FAST_BORROW(t)
      20 YIELD_VALUE(0)  22 RESUME(5)  24 POP_TOP  26 JUMP_BACKWARD(to 8)
 89   print(len(samples), len(errors), sum(t for _, t in samples))
      30 END_FOR  32 POP_ITER  34 LOAD_CONST(None)  36 RETURN_VALUE
  -   (compiler-generated)
      38 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  40 RERAISE(1)
```

#### `ClusterTest.test_rollout.<locals>.<genexpr>`

```text
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      8 FOR_ITER(to 30)  12 UNPACK_SEQUENCE(2)  16 STORE_FAST_STORE_FAST(_, t)  18 LOAD_FAST_BORROW(t)
      20 YIELD_VALUE(0)  22 RESUME(5)  24 POP_TOP  26 JUMP_BACKWARD(to 8)
 90   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      30 END_FOR  32 POP_ITER  34 LOAD_CONST(None)  36 RETURN_VALUE
  -   (compiler-generated)
      38 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  40 RERAISE(1)
```
