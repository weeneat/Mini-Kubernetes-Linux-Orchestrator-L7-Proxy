# 038 — Measure worker loss under load and verify pending capacity

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `a52e2c0`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/038-perf-crash.md`.

- `test_cluster.py` at blob `94eb53eb667d4600387af06c0ace1db63e455a30`

The repeated cluster command passed nine checks. Five abrupt crashes caused 23 failed GETs in 5,843 attempts. Four timed replacements averaged 1.291 s and preserved both healthy PIDs. Three 512 MiB requests remained pending.

Each recovery interval includes the one-second minimum retry delay,
polling, fork, exec, HTTP probes, SQLite reads and proxy discovery.
The measurement stores a small set of distinct PIDs. CPU and I/O overlap.
Detection is the first observed absence in the ready inventory.

| Attempts | Errors | Detection ns | First complete replacement set ns |
| ---: | ---: | ---: | ---: |
| 1150 | 4 | 6367710 | 1239713803 |
| 1048 | 5 | 4501705 | 1242359723 |
| 1327 | 5 | 176795519 | 1443128674 |
| 1186 | 4 | 7190373 | 1237033156 |
| 1132 | 5 | 6236733 | 1242311955 |

Across all five, 23 / 5,843 = **0.394% failures**. The first trial is
excluded only from the latency comparison. Do not combine these errors
with planned updates or leader elections.

[Step-by-step explanation](038-explain-crash.md)

### Reproduce the measurement

```sh
python3 -m unittest -v test_cluster test_cluster.ClusterTest.test_worker_loss test_cluster.ClusterTest.test_worker_loss test_cluster.ClusterTest.test_worker_loss test_cluster.ClusterTest.test_worker_loss
```

Batch times in nanoseconds, including one initial warm-up excluded from the calculations, were 1239713803, 1242359723, 1443128674, 1237033156, 1242311955. Each batch ran 1 operation(s).

- Mean = 5164833508 / 4 = **1291208377.00 ns/op**.
- Ideal floor imposed by the workload = 1000000000.00 ns/op. Gap = 291208377.00 ns/op (29.12%).
- Practical third-fastest batch = 1242359723 / 1 = 1242359723.00 ns/op. Gap = 48848654.00 ns/op (3.93%).

Each percentage is (mean / target − 1) × 100. Three batches reached the practical target. The ideal ignores all execution overhead.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `test_cluster.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import socket
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(socket)  8 STORE_NAME(socket)
  2   import json
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(json)  16 STORE_NAME(json)
  3   import threading
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(threading)  24 STORE_NAME(threading)
  4   from minikube_py.cli import connect, status, update
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(('connect', 'status', 'update'))  30 IMPORT_NAME(minikube_py.cli)
      32 IMPORT_FROM(connect)  34 STORE_NAME(connect)  36 IMPORT_FROM(status)  38 STORE_NAME(status)
      40 IMPORT_FROM(update)  42 STORE_NAME(update)  44 POP_TOP
  5   from contextlib import contextmanager, closing
      46 LOAD_SMALL_INT(0)  48 LOAD_CONST(('contextmanager', 'closing'))  50 IMPORT_NAME(contextlib)
      52 IMPORT_FROM(contextmanager)  54 STORE_NAME(contextmanager)  56 IMPORT_FROM(closing)
      58 STORE_NAME(closing)  60 POP_TOP
  6   from argparse import Namespace
      62 LOAD_SMALL_INT(0)  64 LOAD_CONST(('Namespace',))  66 IMPORT_NAME(argparse)
      68 IMPORT_FROM(Namespace)  70 STORE_NAME(Namespace)  72 POP_TOP
  7   from pathlib import Path
      74 LOAD_SMALL_INT(0)  76 LOAD_CONST(('Path',))  78 IMPORT_NAME(pathlib)  80 IMPORT_FROM(Path)
      82 STORE_NAME(Path)  84 POP_TOP
  8   import subprocess
      86 LOAD_SMALL_INT(0)  88 LOAD_CONST(None)  90 IMPORT_NAME(subprocess)  92 STORE_NAME(subprocess)
  9   import sys
      94 LOAD_SMALL_INT(0)  96 LOAD_CONST(None)  98 IMPORT_NAME(sys)  100 STORE_NAME(sys)
 10   import tempfile
      102 LOAD_SMALL_INT(0)  104 LOAD_CONST(None)  106 IMPORT_NAME(tempfile)  108 STORE_NAME(tempfile)
 11   import time
      110 LOAD_SMALL_INT(0)  112 LOAD_CONST(None)  114 IMPORT_NAME(time)  116 STORE_NAME(time)
 12   import unittest
      118 LOAD_SMALL_INT(0)  120 LOAD_CONST(None)  122 IMPORT_NAME(unittest)  124 STORE_NAME(unittest)
 13   from contextlib import ExitStack
      126 LOAD_SMALL_INT(0)  128 LOAD_CONST(('ExitStack',))  130 IMPORT_NAME(contextlib)
      132 IMPORT_FROM(ExitStack)  134 STORE_NAME(ExitStack)  136 POP_TOP
 14   from http.client import HTTPConnection
      138 LOAD_SMALL_INT(0)  140 LOAD_CONST(('HTTPConnection',))  142 IMPORT_NAME(http.client)
      144 IMPORT_FROM(HTTPConnection)  146 STORE_NAME(HTTPConnection)  148 POP_TOP
 16   class ClusterTest(unittest.TestCase):
      150 LOAD_BUILD_CLASS  152 PUSH_NULL  154 LOAD_CONST(ClusterTest)  156 MAKE_FUNCTION
      158 LOAD_CONST('ClusterTest')  160 LOAD_NAME(unittest)  162 LOAD_ATTR(TestCase)
      182 CALL(3)  190 STORE_NAME(ClusterTest)  192 LOAD_CONST(None)  194 RETURN_VALUE
```

#### `ClusterTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
 16   class ClusterTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('ClusterTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(16)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 17   @contextmanager
      20 LOAD_NAME(contextmanager)
 18   def cluster(self, controlled=False):
      22 LOAD_CONST((False,))  24 LOAD_CONST(cluster)  26 MAKE_FUNCTION  28 SET_FUNCTION_ATTRIBUTE(defaults)
 17   @contextmanager
      30 CALL(0)
 18   def cluster(self, controlled=False):
      38 STORE_NAME(cluster)
 33   def test_scale(self):
      40 LOAD_CONST(test_scale)  42 MAKE_FUNCTION  44 STORE_NAME(test_scale)
 56   def test_rollout(self):
      46 LOAD_CONST(test_rollout)  48 MAKE_FUNCTION  50 STORE_NAME(test_rollout)
 95   def test_failover(self):
      52 LOAD_CONST(test_failover)  54 MAKE_FUNCTION  56 STORE_NAME(test_failover)
139   def test_worker_loss(self):
      58 LOAD_CONST(test_worker_loss)  60 MAKE_FUNCTION  62 STORE_NAME(test_worker_loss)
176   def test_pending(self):
      64 LOAD_CONST(test_pending)  66 MAKE_FUNCTION  68 STORE_NAME(test_pending)  70 LOAD_CONST(())
      72 STORE_NAME(__static_attributes__)  74 LOAD_FAST_BORROW(__classdict__)  76 STORE_NAME(__classdictcell__)
      78 LOAD_CONST(None)  80 RETURN_VALUE
```

#### `ClusterTest.cluster`

```text
 17   @contextmanager
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)
 19   with ExitStack() as stack:
      6 LOAD_GLOBAL(ExitStack + NULL)  16 CALL(0)  24 COPY(1)  26 LOAD_SPECIAL(__exit__)
      28 SWAP(2)  30 SWAP(3)  32 LOAD_SPECIAL(__enter__)  34 CALL(0)  42 STORE_FAST(stack)
 20   py = [sys.executable, "-m"]
      44 LOAD_GLOBAL(sys)  54 LOAD_ATTR(executable)  74 LOAD_CONST('-m')  76 BUILD_LIST(2)
      78 STORE_FAST(py)
 21   db = ["--db", stack.enter_context(tempfile.TemporaryDirectory()) + "/state.db"]
      80 LOAD_CONST('--db')  82 LOAD_FAST_BORROW(stack)  84 LOAD_ATTR(enter_context + NULL|self)
      104 LOAD_GLOBAL(tempfile)  114 LOAD_ATTR(TemporaryDirectory)  134 PUSH_NULL
      136 CALL(0)  144 CALL(1)  152 LOAD_CONST('/state.db')  154 BINARY_OP(+)  166 BUILD_LIST(2)
      168 STORE_FAST(db)
 22   cli = py + ["minikube_py.cli"] + db
      170 LOAD_FAST_BORROW(py)  172 LOAD_CONST('minikube_py.cli')  174 BUILD_LIST(1)
      176 BINARY_OP(+)  188 LOAD_FAST_BORROW(db)  190 BINARY_OP(+)  202 STORE_FAST(cli)
 23   subprocess.check_output(cli + ["apply", "demo.json"])
      204 LOAD_GLOBAL(subprocess)  214 LOAD_ATTR(check_output)  234 PUSH_NULL  236 LOAD_FAST_BORROW(cli)
      238 LOAD_CONST('apply')  240 LOAD_CONST('demo.json')  242 BUILD_LIST(2)  244 BINARY_OP(+)
      256 CALL(1)  264 POP_TOP
 24   flags = ["--controlled"] if controlled else []
      266 LOAD_FAST_BORROW(controlled)  268 TO_BOOL  276 POP_JUMP_IF_FALSE(to 288)
      280 NOT_TAKEN  282 LOAD_CONST('--controlled')  284 BUILD_LIST(1)  286 JUMP_FORWARD(to 290)
 24   flags = ["--controlled"] if controlled else []
      288 BUILD_LIST(0)
 24   flags = ["--controlled"] if controlled else []
      290 STORE_FAST(flags)
 25   agent = stack.enter_context(subprocess.Popen(py + ["minikube_py.agent.run"] + db + flags))
      292 LOAD_FAST_BORROW(stack)  294 LOAD_ATTR(enter_context + NULL|self)  314 LOAD_GLOBAL(subprocess)
      324 LOAD_ATTR(Popen)  344 PUSH_NULL  346 LOAD_FAST_BORROW(py)  348 LOAD_CONST('minikube_py.agent.run')
      350 BUILD_LIST(1)  352 BINARY_OP(+)  364 LOAD_FAST_BORROW(db)  366 BINARY_OP(+)
      378 LOAD_FAST_BORROW(flags)  380 BINARY_OP(+)  392 CALL(1)  400 CALL(1)  408 STORE_FAST(agent)
 26   stack.callback(agent.terminate)
      410 LOAD_FAST_BORROW(stack)  412 LOAD_ATTR(callback + NULL|self)  432 LOAD_FAST_BORROW(agent)
      434 LOAD_ATTR(terminate)  454 CALL(1)  462 POP_TOP
 27   args = py + ["minikube_py.proxy.run", "demo", "--port", "0"] + db
      464 LOAD_FAST_BORROW(py)  466 BUILD_LIST(0)  468 LOAD_CONST(('minikube_py.proxy.run', 'demo', '--port', '0'))
      470 LIST_EXTEND(1)  472 BINARY_OP(+)  484 LOAD_FAST_BORROW(db)  486 BINARY_OP(+)
      498 STORE_FAST(args)
 28   proxy = stack.enter_context(subprocess.Popen(args, stdout=subprocess.PIPE))
      500 LOAD_FAST_BORROW(stack)  502 LOAD_ATTR(enter_context + NULL|self)  522 LOAD_GLOBAL(subprocess)
      532 LOAD_ATTR(Popen)  552 PUSH_NULL  554 LOAD_FAST_BORROW(args)  556 LOAD_GLOBAL(subprocess)
      566 LOAD_ATTR(PIPE)  586 LOAD_CONST(('stdout',))  588 CALL_KW(2)  596 CALL(1)
      604 STORE_FAST(proxy)
 29   stack.callback(proxy.terminate)
      606 LOAD_FAST_BORROW(stack)  608 LOAD_ATTR(callback + NULL|self)  628 LOAD_FAST_BORROW(proxy)
      630 LOAD_ATTR(terminate)  650 CALL(1)  658 POP_TOP
 30   port = int(proxy.stdout.readline())
      660 LOAD_GLOBAL(int + NULL)  670 LOAD_FAST_BORROW(proxy)  672 LOAD_ATTR(stdout)
      692 LOAD_ATTR(readline + NULL|self)  712 CALL(0)  720 CALL(1)  728 STORE_FAST(port)
 31   yield cli, port
      730 LOAD_FAST_BORROW_LOAD_FAST_BORROW(cli, port)  732 BUILD_TUPLE(2)  734 YIELD_VALUE(0)
      736 RESUME(1)  738 POP_TOP
 19   with ExitStack() as stack:
      740 LOAD_CONST(None)  742 LOAD_CONST(None)  744 LOAD_CONST(None)  746 CALL(3)
      754 POP_TOP  756 LOAD_CONST(None)  758 RETURN_VALUE  760 PUSH_EXC_INFO  762 WITH_EXCEPT_START
      764 TO_BOOL  772 POP_JUMP_IF_TRUE(to 780)  776 NOT_TAKEN  778 RERAISE(2)
 19   with ExitStack() as stack:
      780 POP_TOP  782 POP_EXCEPT  784 POP_TOP  786 POP_TOP  788 POP_TOP  790 LOAD_CONST(None)
      792 RETURN_VALUE
  -   (compiler-generated)
      794 COPY(3)  796 POP_EXCEPT  798 RERAISE(1)  800 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)
      802 RERAISE(1)
```

#### `ClusterTest.test_scale`

```text
 33   def test_scale(self):
      0 RESUME(0)
 34   with self.cluster() as (cli, port):
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(cluster + NULL|self)  24 CALL(0)  32 COPY(1)
      34 LOAD_SPECIAL(__exit__)  36 SWAP(2)  38 SWAP(3)  40 LOAD_SPECIAL(__enter__)
      42 CALL(0)  50 UNPACK_SEQUENCE(2)  54 STORE_FAST_STORE_FAST(cli, port)
 35   for count in (3, 1, 0):
      56 LOAD_CONST((3, 1, 0))  58 GET_ITER
 35   for count in (3, 1, 0):
      60 EXTENDED_ARG(1)  62 FOR_ITER(to 1066)  66 STORE_FAST(count)
 36   subprocess.check_output(cli + ["scale", "demo", str(count)])
      68 LOAD_GLOBAL(subprocess)  78 LOAD_ATTR(check_output)  98 PUSH_NULL  100 LOAD_FAST_BORROW(cli)
      102 LOAD_CONST('scale')  104 LOAD_CONST('demo')  106 LOAD_GLOBAL(str + NULL)
      116 LOAD_FAST_BORROW(count)  118 CALL(1)  126 BUILD_LIST(3)  128 BINARY_OP(+)
      140 CALL(1)  148 POP_TOP
 37   for _ in range(30):
      150 LOAD_GLOBAL(range + NULL)  160 LOAD_SMALL_INT(30)  162 CALL(1)  170 GET_ITER
 37   for _ in range(30):
      172 FOR_ITER(to 508)  176 STORE_FAST(_)
 38   time.sleep(0.1)
      178 LOAD_GLOBAL(time)  188 LOAD_ATTR(sleep)  208 PUSH_NULL  210 LOAD_CONST(0.1)
      212 CALL(1)  220 POP_TOP
 39   rows = json.loads(subprocess.check_output(cli + ["status"]))["inventory"]
      222 LOAD_GLOBAL(json)  232 LOAD_ATTR(loads)  252 PUSH_NULL  254 LOAD_GLOBAL(subprocess)
      264 LOAD_ATTR(check_output)  284 PUSH_NULL  286 LOAD_FAST_BORROW(cli)  288 LOAD_CONST('status')
      290 BUILD_LIST(1)  292 BINARY_OP(+)  304 CALL(1)  312 CALL(1)  320 LOAD_CONST('inventory')
      322 BINARY_OP([])  334 STORE_FAST(rows)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      336 LOAD_FAST_BORROW(rows)  338 POP_JUMP_IF_NOT_NONE(to 348)  342 NOT_TAKEN
      344 JUMP_BACKWARD(to 172)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      348 LOAD_GLOBAL(len + NULL)  358 LOAD_FAST_BORROW(rows)  360 CALL(1)  368 LOAD_FAST_BORROW(count)
      370 COMPARE_OP(bool(==))  374 POP_JUMP_IF_TRUE(to 384)  378 NOT_TAKEN  380 JUMP_BACKWARD(to 172)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      384 LOAD_GLOBAL(all)  394 COPY(1)  396 LOAD_COMMON_CONSTANT(<built-in function all>)
      398 IS_OP(is)  400 POP_JUMP_IF_FALSE(to 460)  404 NOT_TAKEN  406 POP_TOP  408 LOAD_CONST(<genexpr>)
      410 MAKE_FUNCTION  412 LOAD_FAST_BORROW(rows)  414 GET_ITER  416 CALL(0)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      424 FOR_ITER(to 452)  428 TO_BOOL  436 POP_JUMP_IF_FALSE(to 446)  440 NOT_TAKEN
      442 JUMP_BACKWARD(to 424)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      446 POP_ITER  448 LOAD_CONST(False)  450 JUMP_FORWARD(to 486)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      452 END_FOR  454 POP_ITER  456 LOAD_CONST(True)  458 JUMP_FORWARD(to 486)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      460 PUSH_NULL  462 LOAD_CONST(<genexpr>)  464 MAKE_FUNCTION  466 LOAD_FAST_BORROW(rows)
      468 GET_ITER  470 CALL(0)  478 CALL(1)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      486 TO_BOOL  494 POP_JUMP_IF_TRUE(to 504)  498 NOT_TAKEN  500 JUMP_BACKWARD(to 172)
 41   break
      504 POP_TOP  506 JUMP_FORWARD(to 546)
 37   for _ in range(30):
      508 END_FOR  510 POP_ITER
 43   self.fail("inventory failed to converge")
      512 LOAD_FAST_BORROW(self)  514 LOAD_ATTR(fail + NULL|self)  534 LOAD_CONST('inventory failed to converge')
      536 CALL(1)  544 POP_TOP
 44   time.sleep(0.25)
      546 LOAD_GLOBAL(time)  556 LOAD_ATTR(sleep)  576 PUSH_NULL  578 LOAD_CONST(0.25)
      580 CALL(1)  588 POP_TOP
 45   seen = set()
      590 LOAD_GLOBAL(set + NULL)  600 CALL(0)  608 STORE_FAST(seen)
 46   for _ in range(6):
      610 LOAD_GLOBAL(range + NULL)  620 LOAD_SMALL_INT(6)  622 CALL(1)  630 GET_ITER
 46   for _ in range(6):
      632 FOR_ITER(to 976)  636 STORE_FAST(_)
 47   client = HTTPConnection("127.0.0.1", port, timeout=2)
      638 LOAD_GLOBAL(HTTPConnection + NULL)  648 LOAD_CONST('127.0.0.1')  650 LOAD_FAST_BORROW(port)
      652 LOAD_SMALL_INT(2)  654 LOAD_CONST(('timeout',))  656 CALL_KW(3)  664 STORE_FAST(client)
 48   client.request("GET", "/")
      666 LOAD_FAST_BORROW(client)  668 LOAD_ATTR(request + NULL|self)  688 LOAD_CONST('GET')
      690 LOAD_CONST('/')  692 CALL(2)  700 POP_TOP
 49   with client.getresponse() as reply:
      702 LOAD_FAST_BORROW(client)  704 LOAD_ATTR(getresponse + NULL|self)  724 CALL(0)
      732 COPY(1)  734 LOAD_SPECIAL(__exit__)  736 SWAP(2)  738 SWAP(3)  740 LOAD_SPECIAL(__enter__)
      742 CALL(0)  750 STORE_FAST(reply)
 50   self.assertEqual(reply.status, 200 if count else 503)
      752 LOAD_FAST(self)  754 LOAD_ATTR(assertEqual + NULL|self)  774 LOAD_FAST_BORROW(reply)
      776 LOAD_ATTR(status)  796 LOAD_FAST_BORROW(count)  798 TO_BOOL  806 POP_JUMP_IF_FALSE(to 816)
      810 NOT_TAKEN  812 LOAD_SMALL_INT(200)  814 JUMP_FORWARD(to 818)
 50   self.assertEqual(reply.status, 200 if count else 503)
      816 LOAD_CONST(503)
 50   self.assertEqual(reply.status, 200 if count else 503)
      818 CALL(2)  826 POP_TOP
 51   if count:
      828 LOAD_FAST_BORROW(count)  830 TO_BOOL  838 POP_JUMP_IF_FALSE(to 924)  842 NOT_TAKEN
 52   seen.add(int(reply.read()))
      844 LOAD_FAST_BORROW(seen)  846 LOAD_ATTR(add + NULL|self)  866 LOAD_GLOBAL(int + NULL)
      876 LOAD_FAST_BORROW(reply)  878 LOAD_ATTR(read + NULL|self)  898 CALL(0)  906 CALL(1)
      914 CALL(1)  922 POP_TOP
 49   with client.getresponse() as reply:
      924 LOAD_CONST(None)  926 LOAD_CONST(None)  928 LOAD_CONST(None)  930 CALL(3)
      938 POP_TOP
 53   client.close()
      940 LOAD_FAST_BORROW(client)  942 LOAD_ATTR(close + NULL|self)  962 CALL(0)
      970 POP_TOP  972 JUMP_BACKWARD(to 632)
 46   for _ in range(6):
      976 END_FOR  978 POP_ITER
 54   self.assertEqual(seen, {row["pid"] for row in rows})
      980 LOAD_FAST(self)  982 LOAD_ATTR(assertEqual + NULL|self)  1002 LOAD_FAST(seen)
      1004 LOAD_FAST_CHECK(rows)  1006 GET_ITER  1008 LOAD_FAST_AND_CLEAR(row)  1010 SWAP(2)
      1012 BUILD_SET(0)  1014 SWAP(2)
 54   self.assertEqual(seen, {row["pid"] for row in rows})
      1016 FOR_ITER(to 1042)  1020 STORE_FAST_LOAD_FAST(row, row)  1022 LOAD_CONST('pid')
      1024 BINARY_OP([])  1036 SET_ADD(2)  1038 JUMP_BACKWARD(to 1016)
 54   self.assertEqual(seen, {row["pid"] for row in rows})
      1042 END_FOR  1044 POP_ITER  1046 SWAP(2)  1048 STORE_FAST(row)  1050 CALL(2)  1058 POP_TOP
      1060 EXTENDED_ARG(1)  1062 JUMP_BACKWARD(to 60)
 35   for count in (3, 1, 0):
      1066 END_FOR  1068 POP_ITER
 34   with self.cluster() as (cli, port):
      1070 LOAD_CONST(None)  1072 LOAD_CONST(None)  1074 LOAD_CONST(None)  1076 CALL(3)
      1084 POP_TOP  1086 LOAD_CONST(None)  1088 RETURN_VALUE
 49   with client.getresponse() as reply:
      1090 PUSH_EXC_INFO  1092 WITH_EXCEPT_START  1094 TO_BOOL  1102 POP_JUMP_IF_TRUE(to 1110)
      1106 NOT_TAKEN  1108 RERAISE(2)
 49   with client.getresponse() as reply:
      1110 POP_TOP  1112 POP_EXCEPT  1114 POP_TOP  1116 POP_TOP  1118 POP_TOP  1120 JUMP_BACKWARD_NO_INTERRUPT(to 940)
  -   (compiler-generated)
      1122 COPY(3)  1124 POP_EXCEPT  1126 RERAISE(1)  1128 SWAP(2)  1130 POP_TOP
 54   self.assertEqual(seen, {row["pid"] for row in rows})
      1132 SWAP(2)  1134 STORE_FAST(row)  1136 RERAISE(0)
 34   with self.cluster() as (cli, port):
      1138 PUSH_EXC_INFO  1140 WITH_EXCEPT_START  1142 TO_BOOL  1150 POP_JUMP_IF_TRUE(to 1158)
      1154 NOT_TAKEN  1156 RERAISE(2)
 34   with self.cluster() as (cli, port):
      1158 POP_TOP  1160 POP_EXCEPT  1162 POP_TOP  1164 POP_TOP  1166 POP_TOP  1168 LOAD_CONST(None)
      1170 RETURN_VALUE
  -   (compiler-generated)
      1172 COPY(3)  1174 POP_EXCEPT  1176 RERAISE(1)
```

#### `ClusterTest.test_scale.<locals>.<genexpr>`

```text
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      8 FOR_ITER(to 38)  12 STORE_FAST_LOAD_FAST(r, r)  14 LOAD_CONST('ready')  16 BINARY_OP([])
      28 YIELD_VALUE(0)  30 RESUME(5)  32 POP_TOP  34 JUMP_BACKWARD(to 8)
 40   if rows is not None and len(rows) == count and all(r["ready"] for r in rows):
      38 END_FOR  40 POP_ITER  42 LOAD_CONST(None)  44 RETURN_VALUE
  -   (compiler-generated)
      46 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  48 RERAISE(1)
```

#### `ClusterTest.test_rollout`

```text
  -   (compiler-generated)
      0 MAKE_CELL(self)  2 MAKE_CELL(done)  4 MAKE_CELL(errors)  6 MAKE_CELL(port)  8 MAKE_CELL(samples)
 56   def test_rollout(self):
      10 RESUME(0)
 57   done = threading.Event()
      12 LOAD_GLOBAL(threading)  22 LOAD_ATTR(Event)  42 PUSH_NULL  44 CALL(0)  52 STORE_DEREF(done)
 58   samples, errors = [], []
      54 BUILD_LIST(0)  56 BUILD_LIST(0)  58 SWAP(2)  60 STORE_DEREF(samples)  62 STORE_DEREF(errors)
 59   def load():
      64 LOAD_FAST_BORROW(done)  66 LOAD_FAST_BORROW(errors)  68 LOAD_FAST_BORROW(port)
      70 LOAD_FAST_BORROW(samples)  72 LOAD_FAST_BORROW(self)  74 BUILD_TUPLE(5)  76 LOAD_CONST(load)
      78 MAKE_FUNCTION  80 SET_FUNCTION_ATTRIBUTE(closure)  82 STORE_FAST(load)
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      84 LOAD_DEREF(self)  86 LOAD_ATTR(cluster + NULL|self)  106 CALL(0)  114 COPY(1)
      116 LOAD_SPECIAL(__exit__)  118 SWAP(2)  120 SWAP(3)  122 LOAD_SPECIAL(__enter__)
      124 CALL(0)  132 UNPACK_SEQUENCE(2)  136 STORE_FAST(cli)  138 STORE_DEREF(port)
      140 LOAD_GLOBAL(closing + NULL)  150 LOAD_GLOBAL(connect + NULL)  160 LOAD_FAST_BORROW(cli)
      162 LOAD_CONST(-1)  164 BINARY_OP([])  176 CALL(1)  184 CALL(1)  192 COPY(1)  194 LOAD_SPECIAL(__exit__)
      196 SWAP(2)  198 SWAP(3)  200 LOAD_SPECIAL(__enter__)  202 CALL(0)  210 STORE_FAST(db)
 71   time.sleep(1)
      212 LOAD_GLOBAL(time)  222 LOAD_ATTR(sleep)  242 PUSH_NULL  244 LOAD_SMALL_INT(1)
      246 CALL(1)  254 POP_TOP
 72   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      256 LOAD_GLOBAL(status + NULL)  266 LOAD_FAST_BORROW(db)  268 CALL(1)  276 LOAD_CONST('inventory')
      278 BINARY_OP([])  290 GET_ITER  292 LOAD_FAST_AND_CLEAR(r)  294 SWAP(2)  296 BUILD_SET(0)
      298 SWAP(2)
 72   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      300 FOR_ITER(to 360)  304 STORE_FAST_LOAD_FAST(r, r)  306 LOAD_CONST('ready')
      308 BINARY_OP([])  320 TO_BOOL  328 POP_JUMP_IF_TRUE(to 338)  332 NOT_TAKEN  334 JUMP_BACKWARD(to 300)
 72   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      338 LOAD_FAST_BORROW(r)  340 LOAD_CONST('pid')  342 BINARY_OP([])  354 SET_ADD(2)
      356 JUMP_BACKWARD(to 300)
 72   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      360 END_FOR  362 POP_ITER  364 STORE_FAST(old)  366 STORE_FAST(r)
 73   self.assertEqual(len(old), 3)
      368 LOAD_DEREF(self)  370 LOAD_ATTR(assertEqual + NULL|self)  390 LOAD_GLOBAL(len + NULL)
      400 LOAD_FAST_BORROW(old)  402 CALL(1)  410 LOAD_SMALL_INT(3)  412 CALL(2)  420 POP_TOP
 74   thread = threading.Thread(target=load)
      422 LOAD_GLOBAL(threading)  432 LOAD_ATTR(Thread)  452 PUSH_NULL  454 LOAD_FAST_BORROW(load)
      456 LOAD_CONST(('target',))  458 CALL_KW(1)  466 STORE_FAST(thread)
 75   thread.start()
      468 LOAD_FAST_BORROW(thread)  470 LOAD_ATTR(start + NULL|self)  490 CALL(0)
      498 POP_TOP
 76   try:
      500 NOP
 77   path = Path(cli[-1]).with_suffix(".json")
      502 LOAD_GLOBAL(Path + NULL)  512 LOAD_FAST_BORROW(cli)  514 LOAD_CONST(-1)
      516 BINARY_OP([])  528 CALL(1)  536 LOAD_ATTR(with_suffix + NULL|self)  556 LOAD_CONST('.json')
      558 CALL(1)  566 STORE_FAST(path)
 78   path.write_text(json.dumps(dict(status(db)["desired"]["demo"], version="v2")))
      568 LOAD_FAST_BORROW(path)  570 LOAD_ATTR(write_text + NULL|self)  590 LOAD_GLOBAL(json)
      600 LOAD_ATTR(dumps)  620 PUSH_NULL  622 LOAD_GLOBAL(dict + NULL)  632 LOAD_GLOBAL(status + NULL)
      642 LOAD_FAST_BORROW(db)  644 CALL(1)  652 LOAD_CONST('desired')  654 BINARY_OP([])
      666 LOAD_CONST('demo')  668 BINARY_OP([])  680 LOAD_CONST('v2')  682 LOAD_CONST(('version',))
      684 CALL_KW(2)  692 CALL(1)  700 CALL(1)  708 POP_TOP
 79   update(db, Namespace(action="apply", file=path))
      710 LOAD_GLOBAL(update + NULL)  720 LOAD_FAST_BORROW(db)  722 LOAD_GLOBAL(Namespace + NULL)
      732 LOAD_CONST('apply')  734 LOAD_FAST_BORROW(path)  736 LOAD_CONST(('action', 'file'))
      738 CALL_KW(2)  746 CALL(2)  754 POP_TOP
 80   for _ in range(100):
      756 LOAD_GLOBAL(range + NULL)  766 LOAD_SMALL_INT(100)  768 CALL(1)  776 GET_ITER
 80   for _ in range(100):
      778 FOR_ITER(to 1070)  782 STORE_FAST(_)
 81   time.sleep(0.1)
      784 LOAD_GLOBAL(time)  794 LOAD_ATTR(sleep)  814 PUSH_NULL  816 LOAD_CONST(0.1)
      818 CALL(1)  826 POP_TOP
 82   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      828 LOAD_GLOBAL(status + NULL)  838 LOAD_FAST_BORROW(db)  840 CALL(1)  848 LOAD_CONST('inventory')
      850 BINARY_OP([])  862 GET_ITER  864 LOAD_FAST_AND_CLEAR(r)  866 SWAP(2)  868 BUILD_SET(0)
      870 SWAP(2)
 82   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      872 FOR_ITER(to 964)  876 STORE_FAST_LOAD_FAST(r, r)  878 LOAD_CONST('ready')
      880 BINARY_OP([])  892 TO_BOOL  900 POP_JUMP_IF_TRUE(to 910)  904 NOT_TAKEN  906 JUMP_BACKWARD(to 872)
 82   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      910 LOAD_FAST_BORROW(r)  912 LOAD_CONST('version')  914 BINARY_OP([])  926 LOAD_CONST('v2')
      928 COMPARE_OP(bool(==))  932 POP_JUMP_IF_TRUE(to 942)  936 NOT_TAKEN  938 JUMP_BACKWARD(to 872)
 82   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      942 LOAD_FAST_BORROW(r)  944 LOAD_CONST('pid')  946 BINARY_OP([])  958 SET_ADD(2)
      960 JUMP_BACKWARD(to 872)
 82   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      964 END_FOR  966 POP_ITER  968 STORE_FAST(new)  970 STORE_FAST(r)
 83   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      972 LOAD_GLOBAL(len + NULL)  982 LOAD_FAST_BORROW(new)  984 CALL(1)  992 LOAD_SMALL_INT(3)
      994 COMPARE_OP(bool(==))  998 POP_JUMP_IF_TRUE(to 1008)  1002 NOT_TAKEN  1004 JUMP_BACKWARD(to 778)
 83   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      1008 LOAD_FAST(new)  1010 LOAD_DEREF(samples)  1012 GET_ITER  1014 LOAD_FAST_AND_CLEAR(pid)
      1016 LOAD_FAST_AND_CLEAR(_)  1018 SWAP(3)  1020 BUILD_SET(0)  1022 SWAP(2)
 83   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      1024 FOR_ITER(to 1042)  1028 UNPACK_SEQUENCE(2)  1032 STORE_FAST_STORE_FAST(pid, _)
      1034 LOAD_FAST_BORROW(pid)  1036 SET_ADD(2)  1038 JUMP_BACKWARD(to 1024)
 83   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      1042 END_FOR  1044 POP_ITER  1046 SWAP(3)  1048 STORE_FAST(_)  1050 STORE_FAST(pid)
      1052 COMPARE_OP(bool(<=))  1056 POP_JUMP_IF_TRUE(to 1066)  1060 NOT_TAKEN  1062 JUMP_BACKWARD(to 778)
 84   break
      1066 POP_TOP  1068 JUMP_FORWARD(to 1108)
 80   for _ in range(100):
      1070 END_FOR  1072 POP_ITER
 86   self.fail("replacement workers did not all receive traffic")
      1074 LOAD_DEREF(self)  1076 LOAD_ATTR(fail + NULL|self)  1096 LOAD_CONST('replacement workers did not all receive traffic')
      1098 CALL(1)  1106 POP_TOP
 88   done.set()
      1108 LOAD_DEREF(done)  1110 LOAD_ATTR(set + NULL|self)  1130 CALL(0)  1138 POP_TOP
 89   thread.join()
      1140 LOAD_FAST_BORROW(thread)  1142 LOAD_ATTR(join + NULL|self)  1162 CALL(0)
      1170 POP_TOP
 90   self.assertFalse(old & new)
      1172 LOAD_DEREF(self)  1174 LOAD_ATTR(assertFalse + NULL|self)  1194 LOAD_FAST_BORROW(old)
      1196 LOAD_FAST_CHECK(new)  1198 BINARY_OP(&)  1210 CALL(1)  1218 POP_TOP
 91   print(len(samples), len(errors), sum(t for _, t in samples))
      1220 LOAD_GLOBAL(print + NULL)  1230 LOAD_GLOBAL(len + NULL)  1240 LOAD_DEREF(samples)
      1242 CALL(1)  1250 LOAD_GLOBAL(len + NULL)  1260 LOAD_DEREF(errors)  1262 CALL(1)
      1270 LOAD_GLOBAL(sum + NULL)  1280 LOAD_CONST(<genexpr>)  1282 MAKE_FUNCTION
      1284 LOAD_DEREF(samples)  1286 GET_ITER  1288 CALL(0)  1296 CALL(1)  1304 CALL(3)
      1312 POP_TOP
 92   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1314 LOAD_GLOBAL(print + NULL)  1324 LOAD_GLOBAL(range + NULL)  1334 LOAD_SMALL_INT(0)
      1336 LOAD_GLOBAL(len + NULL)  1346 LOAD_DEREF(samples)  1348 CALL(1)  1356 LOAD_SMALL_INT(99)
      1358 BINARY_OP(-)  1370 LOAD_SMALL_INT(100)  1372 CALL(3)  1380 GET_ITER  1382 LOAD_FAST_AND_CLEAR(i)
      1384 SWAP(2)  1386 BUILD_LIST(0)  1388 SWAP(2)
 92   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1390 FOR_ITER(to 1454)  1394 STORE_FAST(i)  1396 LOAD_GLOBAL(sum + NULL)  1406 LOAD_CONST(<genexpr>)
      1408 MAKE_FUNCTION  1410 LOAD_DEREF(samples)  1412 LOAD_FAST_BORROW_LOAD_FAST_BORROW(i, i)
      1414 LOAD_SMALL_INT(100)  1416 BINARY_OP(+)  1428 BINARY_SLICE  1430 GET_ITER
      1432 CALL(0)  1440 CALL(1)  1448 LIST_APPEND(2)  1450 JUMP_BACKWARD(to 1390)
 92   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1454 END_FOR  1456 POP_ITER  1458 SWAP(2)  1460 STORE_FAST(i)  1462 CALL(1)  1470 POP_TOP
 93   self.assertFalse(errors, errors[:3])
      1472 LOAD_DEREF(self)  1474 LOAD_ATTR(assertFalse + NULL|self)  1494 LOAD_DEREF(errors)
      1496 LOAD_DEREF(errors)  1498 LOAD_CONST(slice(None, 3, None))  1500 BINARY_OP([])
      1512 CALL(2)  1520 POP_TOP
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1522 LOAD_CONST(None)  1524 LOAD_CONST(None)  1526 LOAD_CONST(None)  1528 CALL(3)
      1536 POP_TOP
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1538 LOAD_CONST(None)  1540 LOAD_CONST(None)  1542 LOAD_CONST(None)  1544 CALL(3)
      1552 POP_TOP  1554 LOAD_CONST(None)  1556 RETURN_VALUE
  -   (compiler-generated)
      1558 SWAP(2)  1560 POP_TOP
 72   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      1562 SWAP(2)  1564 STORE_FAST(r)  1566 RERAISE(0)
  -   (compiler-generated)
      1568 SWAP(2)  1570 POP_TOP
 82   new = {r["pid"] for r in status(db)["inventory"] if r["ready"] and r["version"] == "v2"}
      1572 SWAP(2)  1574 STORE_FAST(r)  1576 RERAISE(0)
  -   (compiler-generated)
      1578 SWAP(2)  1580 POP_TOP
 83   if len(new) == 3 and new <= {pid for pid, _ in samples}:
      1582 SWAP(3)  1584 STORE_FAST(_)  1586 STORE_FAST(pid)  1588 RERAISE(0)
  -   (compiler-generated)
      1590 PUSH_EXC_INFO
 88   done.set()
      1592 LOAD_DEREF(done)  1594 LOAD_ATTR(set + NULL|self)  1614 CALL(0)  1622 POP_TOP
 89   thread.join()
      1624 LOAD_FAST(thread)  1626 LOAD_ATTR(join + NULL|self)  1646 CALL(0)  1654 POP_TOP
      1656 RERAISE(0)
  -   (compiler-generated)
      1658 COPY(3)  1660 POP_EXCEPT  1662 RERAISE(1)  1664 SWAP(2)  1666 POP_TOP
 92   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      1668 SWAP(2)  1670 STORE_FAST(i)  1672 RERAISE(0)
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1674 PUSH_EXC_INFO  1676 WITH_EXCEPT_START  1678 TO_BOOL  1686 POP_JUMP_IF_TRUE(to 1694)
      1690 NOT_TAKEN  1692 RERAISE(2)
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1694 POP_TOP  1696 POP_EXCEPT  1698 POP_TOP  1700 POP_TOP  1702 POP_TOP  1704 JUMP_BACKWARD_NO_INTERRUPT(to 1538)
  -   (compiler-generated)
      1706 COPY(3)  1708 POP_EXCEPT  1710 RERAISE(1)
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1712 PUSH_EXC_INFO  1714 WITH_EXCEPT_START  1716 TO_BOOL  1724 POP_JUMP_IF_TRUE(to 1732)
      1728 NOT_TAKEN  1730 RERAISE(2)
 70   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1732 POP_TOP  1734 POP_EXCEPT  1736 POP_TOP  1738 POP_TOP  1740 POP_TOP  1742 LOAD_CONST(None)
      1744 RETURN_VALUE
  -   (compiler-generated)
      1746 COPY(3)  1748 POP_EXCEPT  1750 RERAISE(1)
```

#### `ClusterTest.test_rollout.<locals>.load`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(5)
 59   def load():
      2 RESUME(0)
 60   while not done.is_set():
      4 LOAD_DEREF(done)  6 LOAD_ATTR(is_set + NULL|self)  26 CALL(0)  34 TO_BOOL  42 POP_JUMP_IF_TRUE(to 470)
      46 NOT_TAKEN
 61   before = time.perf_counter_ns()
      48 LOAD_GLOBAL(time)  58 LOAD_ATTR(perf_counter_ns)  78 PUSH_NULL  80 CALL(0)
      88 STORE_FAST(before)
 62   try:
      90 NOP
 63   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      92 LOAD_GLOBAL(closing + NULL)  102 LOAD_GLOBAL(HTTPConnection + NULL)  112 LOAD_CONST('127.0.0.1')
      114 LOAD_DEREF(port)  116 LOAD_SMALL_INT(2)  118 LOAD_CONST(('timeout',))  120 CALL_KW(3)
      128 CALL(1)  136 COPY(1)  138 LOAD_SPECIAL(__exit__)  140 SWAP(2)  142 SWAP(3)  144 LOAD_SPECIAL(__enter__)
      146 CALL(0)  154 STORE_FAST(client)
 64   client.request("GET", "/")
      156 LOAD_FAST_BORROW(client)  158 LOAD_ATTR(request + NULL|self)  178 LOAD_CONST('GET')
      180 LOAD_CONST('/')  182 CALL(2)  190 POP_TOP
 65   with client.getresponse() as reply:
      192 LOAD_FAST_BORROW(client)  194 LOAD_ATTR(getresponse + NULL|self)  214 CALL(0)
      222 COPY(1)  224 LOAD_SPECIAL(__exit__)  226 SWAP(2)  228 SWAP(3)  230 LOAD_SPECIAL(__enter__)
      232 CALL(0)  240 STORE_FAST(reply)
 66   self.assertEqual(reply.status, 200)
      242 LOAD_DEREF(self)  244 LOAD_ATTR(assertEqual + NULL|self)  264 LOAD_FAST_BORROW(reply)
      266 LOAD_ATTR(status)  286 LOAD_SMALL_INT(200)  288 CALL(2)  296 POP_TOP
 67   samples.append((int(reply.read()), time.perf_counter_ns() - before))
      298 LOAD_DEREF(samples)  300 LOAD_ATTR(append + NULL|self)  320 LOAD_GLOBAL(int + NULL)
      330 LOAD_FAST_BORROW(reply)  332 LOAD_ATTR(read + NULL|self)  352 CALL(0)  360 CALL(1)
      368 LOAD_GLOBAL(time)  378 LOAD_ATTR(perf_counter_ns)  398 PUSH_NULL  400 CALL(0)
      408 LOAD_FAST_BORROW(before)  410 BINARY_OP(-)  422 BUILD_TUPLE(2)  424 CALL(1)
      432 POP_TOP
 65   with client.getresponse() as reply:
      434 LOAD_CONST(None)  436 LOAD_CONST(None)  438 LOAD_CONST(None)  440 CALL(3)
      448 POP_TOP
 63   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      450 LOAD_CONST(None)  452 LOAD_CONST(None)  454 LOAD_CONST(None)  456 CALL(3)
      464 POP_TOP  466 JUMP_BACKWARD(to 4)
 60   while not done.is_set():
      470 LOAD_CONST(None)  472 RETURN_VALUE
 65   with client.getresponse() as reply:
      474 PUSH_EXC_INFO  476 WITH_EXCEPT_START  478 TO_BOOL  486 POP_JUMP_IF_TRUE(to 494)
      490 NOT_TAKEN  492 RERAISE(2)
 65   with client.getresponse() as reply:
      494 POP_TOP  496 POP_EXCEPT  498 POP_TOP  500 POP_TOP  502 POP_TOP  504 JUMP_BACKWARD_NO_INTERRUPT(to 450)
  -   (compiler-generated)
      506 COPY(3)  508 POP_EXCEPT  510 RERAISE(1)
 63   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      512 PUSH_EXC_INFO  514 WITH_EXCEPT_START  516 TO_BOOL  524 POP_JUMP_IF_TRUE(to 532)
      528 NOT_TAKEN  530 RERAISE(2)
 63   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      532 POP_TOP  534 POP_EXCEPT  536 POP_TOP  538 POP_TOP  540 POP_TOP  542 EXTENDED_ARG(1)
      544 JUMP_BACKWARD(to 4)
  -   (compiler-generated)
      548 COPY(3)  550 POP_EXCEPT  552 RERAISE(1)  554 PUSH_EXC_INFO
 68   except Exception as error:
      556 LOAD_GLOBAL(Exception)  566 CHECK_EXC_MATCH  568 POP_JUMP_IF_FALSE(to 650)
      572 NOT_TAKEN  574 STORE_FAST(error)
 69   errors.append(str(error))
      576 LOAD_DEREF(errors)  578 LOAD_ATTR(append + NULL|self)  598 LOAD_GLOBAL(str + NULL)
      608 LOAD_FAST(error)  610 CALL(1)  618 CALL(1)  626 POP_TOP  628 POP_EXCEPT  630 LOAD_CONST(None)
      632 STORE_FAST(error)  634 DELETE_FAST(error)  636 EXTENDED_ARG(1)  638 JUMP_BACKWARD(to 4)
  -   (compiler-generated)
      642 LOAD_CONST(None)  644 STORE_FAST(error)  646 DELETE_FAST(error)  648 RERAISE(1)
 68   except Exception as error:
      650 RERAISE(0)
  -   (compiler-generated)
      652 COPY(3)  654 POP_EXCEPT  656 RERAISE(1)
```

#### `ClusterTest.test_rollout.<locals>.<genexpr>`

```text
 91   print(len(samples), len(errors), sum(t for _, t in samples))
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 91   print(len(samples), len(errors), sum(t for _, t in samples))
      8 FOR_ITER(to 30)  12 UNPACK_SEQUENCE(2)  16 STORE_FAST_STORE_FAST(_, t)  18 LOAD_FAST_BORROW(t)
      20 YIELD_VALUE(0)  22 RESUME(5)  24 POP_TOP  26 JUMP_BACKWARD(to 8)
 91   print(len(samples), len(errors), sum(t for _, t in samples))
      30 END_FOR  32 POP_ITER  34 LOAD_CONST(None)  36 RETURN_VALUE
  -   (compiler-generated)
      38 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  40 RERAISE(1)
```

#### `ClusterTest.test_rollout.<locals>.<genexpr>`

```text
 92   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 92   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      8 FOR_ITER(to 30)  12 UNPACK_SEQUENCE(2)  16 STORE_FAST_STORE_FAST(_, t)  18 LOAD_FAST_BORROW(t)
      20 YIELD_VALUE(0)  22 RESUME(5)  24 POP_TOP  26 JUMP_BACKWARD(to 8)
 92   print([sum(t for _, t in samples[i:i+100]) for i in range(0, len(samples)-99, 100)])
      30 END_FOR  32 POP_ITER  34 LOAD_CONST(None)  36 RETURN_VALUE
  -   (compiler-generated)
      38 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  40 RERAISE(1)
```

#### `ClusterTest.test_failover`

```text
 95   def test_failover(self):
      0 RESUME(0)
 96   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(cluster + NULL|self)  24 LOAD_CONST(True)
      26 CALL(1)  34 COPY(1)  36 LOAD_SPECIAL(__exit__)  38 SWAP(2)  40 SWAP(3)  42 LOAD_SPECIAL(__enter__)
      44 CALL(0)  52 UNPACK_SEQUENCE(2)  56 STORE_FAST_STORE_FAST(cli, port)  58 LOAD_GLOBAL(ExitStack + NULL)
      68 CALL(0)  76 COPY(1)  78 LOAD_SPECIAL(__exit__)  80 SWAP(2)  82 SWAP(3)  84 LOAD_SPECIAL(__enter__)
      86 CALL(0)  94 STORE_FAST(stack)
 97   db = stack.enter_context(closing(connect(cli[-1])))
      96 LOAD_FAST_BORROW(stack)  98 LOAD_ATTR(enter_context + NULL|self)  118 LOAD_GLOBAL(closing + NULL)
      128 LOAD_GLOBAL(connect + NULL)  138 LOAD_FAST_BORROW(cli)  140 LOAD_CONST(-1)
      142 BINARY_OP([])  154 CALL(1)  162 CALL(1)  170 CALL(1)  178 STORE_FAST(db)
 98   with ExitStack() as reserved:
      180 LOAD_GLOBAL(ExitStack + NULL)  190 CALL(0)  198 COPY(1)  200 LOAD_SPECIAL(__exit__)
      202 SWAP(2)  204 SWAP(3)  206 LOAD_SPECIAL(__enter__)  208 CALL(0)  216 STORE_FAST(reserved)
 99   ports = []
      218 BUILD_LIST(0)  220 STORE_FAST(ports)
100   for _ in range(3):
      222 LOAD_GLOBAL(range + NULL)  232 LOAD_SMALL_INT(3)  234 CALL(1)  242 GET_ITER
100   for _ in range(3):
      244 FOR_ITER(to 486)  248 STORE_FAST(_)
101   sock = reserved.enter_context(socket.socket(type=socket.SOCK_DGRAM))
      250 LOAD_FAST_BORROW(reserved)  252 LOAD_ATTR(enter_context + NULL|self)  272 LOAD_GLOBAL(socket)
      282 LOAD_ATTR(socket)  302 PUSH_NULL  304 LOAD_GLOBAL(socket)  314 LOAD_ATTR(SOCK_DGRAM)
      334 LOAD_CONST(('type',))  336 CALL_KW(1)  344 CALL(1)  352 STORE_FAST(sock)
102   sock.bind(("127.0.0.1", 0))
      354 LOAD_FAST_BORROW(sock)  356 LOAD_ATTR(bind + NULL|self)  376 LOAD_CONST(('127.0.0.1', 0))
      378 CALL(1)  386 POP_TOP
103   ports.append(str(sock.getsockname()[1]))
      388 LOAD_FAST_BORROW(ports)  390 LOAD_ATTR(append + NULL|self)  410 LOAD_GLOBAL(str + NULL)
      420 LOAD_FAST_BORROW(sock)  422 LOAD_ATTR(getsockname + NULL|self)  442 CALL(0)
      450 LOAD_SMALL_INT(1)  452 BINARY_OP([])  464 CALL(1)  472 CALL(1)  480 POP_TOP
      482 JUMP_BACKWARD(to 244)
100   for _ in range(3):
      486 END_FOR  488 POP_ITER
 98   with ExitStack() as reserved:
      490 LOAD_CONST(None)  492 LOAD_CONST(None)  494 LOAD_CONST(None)  496 CALL(3)
      504 POP_TOP
104   peers = {}
      506 BUILD_MAP(0)  508 STORE_FAST(peers)
105   for i in range(3):
      510 LOAD_GLOBAL(range + NULL)  520 LOAD_SMALL_INT(3)  522 CALL(1)  530 GET_ITER
105   for i in range(3):
      532 FOR_ITER(to 788)  536 STORE_FAST(i)
106   command = [sys.executable, "-m", "minikube_py.controlplane.controller"]
      538 LOAD_GLOBAL(sys)  548 LOAD_ATTR(executable)  568 LOAD_CONST('-m')  570 LOAD_CONST('minikube_py.controlplane.controller')
      572 BUILD_LIST(3)  574 STORE_FAST(command)
107   child = stack.enter_context(subprocess.Popen(command + [cli[-1], str(i), *ports]))
      576 LOAD_FAST_BORROW(stack)  578 LOAD_ATTR(enter_context + NULL|self)  598 LOAD_GLOBAL(subprocess)
      608 LOAD_ATTR(Popen)  628 PUSH_NULL  630 LOAD_FAST_BORROW_LOAD_FAST_BORROW(command, cli)
      632 LOAD_CONST(-1)  634 BINARY_OP([])  646 LOAD_GLOBAL(str + NULL)  656 LOAD_FAST_BORROW(i)
      658 CALL(1)  666 BUILD_LIST(2)  668 LOAD_FAST_CHECK(ports)  670 LIST_EXTEND(1)
      672 BINARY_OP(+)  684 CALL(1)  692 CALL(1)  700 STORE_FAST(child)
108   stack.callback(child.terminate)
      702 LOAD_FAST_BORROW(stack)  704 LOAD_ATTR(callback + NULL|self)  724 LOAD_FAST_BORROW(child)
      726 LOAD_ATTR(terminate)  746 CALL(1)  754 POP_TOP
109   peers[child.pid] = child
      756 LOAD_FAST_BORROW_LOAD_FAST_BORROW(child, peers)  758 LOAD_FAST_BORROW(child)
      760 LOAD_ATTR(pid)  780 STORE_SUBSCR  784 JUMP_BACKWARD(to 532)
105   for i in range(3):
      788 END_FOR  790 POP_ITER
110   time.sleep(2)
      792 LOAD_GLOBAL(time)  802 LOAD_ATTR(sleep)  822 PUSH_NULL  824 LOAD_SMALL_INT(2)
      826 CALL(1)  834 POP_TOP
111   state = status(db)
      836 LOAD_GLOBAL(status + NULL)  846 LOAD_FAST_BORROW(db)  848 CALL(1)  856 STORE_FAST(state)
112   leader = state["last_decision"]
      858 LOAD_FAST_BORROW(state)  860 LOAD_CONST('last_decision')  862 BINARY_OP([])
      874 STORE_FAST(leader)
113   original = {r["pid"] for r in state["inventory"] if r["ready"]}
      876 LOAD_FAST_BORROW(state)  878 LOAD_CONST('inventory')  880 BINARY_OP([])
      892 GET_ITER  894 LOAD_FAST_AND_CLEAR(r)  896 SWAP(2)  898 BUILD_SET(0)  900 SWAP(2)
113   original = {r["pid"] for r in state["inventory"] if r["ready"]}
      902 FOR_ITER(to 962)  906 STORE_FAST_LOAD_FAST(r, r)  908 LOAD_CONST('ready')
      910 BINARY_OP([])  922 TO_BOOL  930 POP_JUMP_IF_TRUE(to 940)  934 NOT_TAKEN  936 JUMP_BACKWARD(to 902)
113   original = {r["pid"] for r in state["inventory"] if r["ready"]}
      940 LOAD_FAST_BORROW(r)  942 LOAD_CONST('pid')  944 BINARY_OP([])  956 SET_ADD(2)
      958 JUMP_BACKWARD(to 902)
113   original = {r["pid"] for r in state["inventory"] if r["ready"]}
      962 END_FOR  964 POP_ITER  966 STORE_FAST(original)  968 STORE_FAST(r)
114   self.assertEqual(len(original), 3)
      970 LOAD_FAST_BORROW(self)  972 LOAD_ATTR(assertEqual + NULL|self)  992 LOAD_GLOBAL(len + NULL)
      1002 LOAD_FAST_BORROW(original)  1004 CALL(1)  1012 LOAD_SMALL_INT(3)  1014 CALL(2)
      1022 POP_TOP
115   seen = set()
      1024 LOAD_GLOBAL(set + NULL)  1034 CALL(0)  1042 STORE_FAST(seen)
116   switched = None
      1044 LOAD_CONST(None)  1046 STORE_FAST(switched)
117   for i in range(5000):
      1048 LOAD_GLOBAL(range + NULL)  1058 LOAD_CONST(5000)  1060 CALL(1)  1068 GET_ITER
117   for i in range(5000):
      1070 EXTENDED_ARG(1)  1072 FOR_ITER(to 1904)  1076 STORE_FAST(i)
118   if i == 10:
      1078 LOAD_FAST_BORROW(i)  1080 LOAD_SMALL_INT(10)  1082 COMPARE_OP(bool(==))
      1086 POP_JUMP_IF_FALSE(to 1192)  1090 NOT_TAKEN
119   start = time.monotonic_ns()
      1092 LOAD_GLOBAL(time)  1102 LOAD_ATTR(monotonic_ns)  1122 PUSH_NULL  1124 CALL(0)
      1132 STORE_FAST(start)
120   peers[leader["pid"]].kill()
      1134 LOAD_FAST_BORROW_LOAD_FAST_BORROW(peers, leader)  1136 LOAD_CONST('pid')
      1138 BINARY_OP([])  1150 BINARY_OP([])  1162 LOAD_ATTR(kill + NULL|self)  1182 CALL(0)
      1190 POP_TOP
121   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      1192 LOAD_GLOBAL(closing + NULL)  1202 LOAD_GLOBAL(HTTPConnection + NULL)
      1212 LOAD_CONST('127.0.0.1')  1214 LOAD_FAST_BORROW(port)  1216 LOAD_SMALL_INT(2)
      1218 LOAD_CONST(('timeout',))  1220 CALL_KW(3)  1228 CALL(1)  1236 COPY(1)  1238 LOAD_SPECIAL(__exit__)
      1240 SWAP(2)  1242 SWAP(3)  1244 LOAD_SPECIAL(__enter__)  1246 CALL(0)  1254 STORE_FAST(client)
122   client.request("GET", "/")
      1256 LOAD_FAST_BORROW(client)  1258 LOAD_ATTR(request + NULL|self)  1278 LOAD_CONST('GET')
      1280 LOAD_CONST('/')  1282 CALL(2)  1290 POP_TOP
123   with client.getresponse() as reply:
      1292 LOAD_FAST_BORROW(client)  1294 LOAD_ATTR(getresponse + NULL|self)  1314 CALL(0)
      1322 COPY(1)  1324 LOAD_SPECIAL(__exit__)  1326 SWAP(2)  1328 SWAP(3)  1330 LOAD_SPECIAL(__enter__)
      1332 CALL(0)  1340 STORE_FAST(reply)
124   self.assertEqual(reply.status, 200)
      1342 LOAD_FAST_BORROW(self)  1344 LOAD_ATTR(assertEqual + NULL|self)  1364 LOAD_FAST_BORROW(reply)
      1366 LOAD_ATTR(status)  1386 LOAD_SMALL_INT(200)  1388 CALL(2)  1396 POP_TOP
125   seen.add(int(reply.read()))
      1398 LOAD_FAST_BORROW(seen)  1400 LOAD_ATTR(add + NULL|self)  1420 LOAD_GLOBAL(int + NULL)
      1430 LOAD_FAST_BORROW(reply)  1432 LOAD_ATTR(read + NULL|self)  1452 CALL(0)
      1460 CALL(1)  1468 CALL(1)  1476 POP_TOP
123   with client.getresponse() as reply:
      1478 LOAD_CONST(None)  1480 LOAD_CONST(None)  1482 LOAD_CONST(None)  1484 CALL(3)
      1492 POP_TOP
121   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      1494 LOAD_CONST(None)  1496 LOAD_CONST(None)  1498 LOAD_CONST(None)  1500 CALL(3)
      1508 POP_TOP
126   current = status(db)["last_decision"]
      1510 LOAD_GLOBAL(status + NULL)  1520 LOAD_FAST_BORROW(db)  1522 CALL(1)  1530 LOAD_CONST('last_decision')
      1532 BINARY_OP([])  1544 STORE_FAST(current)
127   if i >= 10 and not switched and current["term"] > leader["term"]:
      1546 LOAD_FAST_BORROW(i)  1548 LOAD_SMALL_INT(10)  1550 COMPARE_OP(bool(>=))
      1554 POP_JUMP_IF_FALSE(to 1822)  1558 NOT_TAKEN  1560 LOAD_FAST_BORROW(switched)
      1562 TO_BOOL  1570 POP_JUMP_IF_TRUE(to 1822)  1574 NOT_TAKEN  1576 LOAD_FAST_BORROW(current)
      1578 LOAD_CONST('term')  1580 BINARY_OP([])  1592 LOAD_FAST_BORROW(leader)  1594 LOAD_CONST('term')
      1596 BINARY_OP([])  1608 COMPARE_OP(bool(>))  1612 POP_JUMP_IF_FALSE(to 1822)
      1616 NOT_TAKEN
128   self.assertNotEqual(current["pid"], leader["pid"])
      1618 LOAD_FAST_BORROW(self)  1620 LOAD_ATTR(assertNotEqual + NULL|self)  1640 LOAD_FAST_BORROW(current)
      1642 LOAD_CONST('pid')  1644 BINARY_OP([])  1656 LOAD_FAST_BORROW(leader)  1658 LOAD_CONST('pid')
      1660 BINARY_OP([])  1672 CALL(2)  1680 POP_TOP
129   switched = time.monotonic_ns() - start
      1682 LOAD_GLOBAL(time)  1692 LOAD_ATTR(monotonic_ns)  1712 PUSH_NULL  1714 CALL(0)
      1722 LOAD_FAST_CHECK(start)  1724 BINARY_OP(-)  1736 STORE_FAST(switched)
130   self.assertEqual(seen, original)
      1738 LOAD_FAST_BORROW(self)  1740 LOAD_ATTR(assertEqual + NULL|self)  1760 LOAD_FAST_BORROW(seen)
      1762 LOAD_FAST_BORROW(original)  1764 CALL(2)  1772 POP_TOP
131   update(db, Namespace(action="scale", name="demo", count=4))
      1774 LOAD_GLOBAL(update + NULL)  1784 LOAD_FAST_BORROW(db)  1786 LOAD_GLOBAL(Namespace + NULL)
      1796 LOAD_CONST('scale')  1798 LOAD_CONST('demo')  1800 LOAD_SMALL_INT(4)  1802 LOAD_CONST(('action', 'name', 'count'))
      1804 CALL_KW(3)  1812 CALL(2)  1820 POP_TOP
132   if len(seen) == 4:
      1822 LOAD_GLOBAL(len + NULL)  1832 LOAD_FAST_BORROW(seen)  1834 CALL(1)  1842 LOAD_SMALL_INT(4)
      1844 COMPARE_OP(bool(==))  1848 POP_JUMP_IF_TRUE(to 1860)  1852 NOT_TAKEN  1854 EXTENDED_ARG(1)
      1856 JUMP_BACKWARD(to 1070)
133   print("failover", switched, i + 1)
      1860 LOAD_GLOBAL(print + NULL)  1870 LOAD_CONST('failover')  1872 LOAD_FAST_BORROW(switched)
      1874 LOAD_FAST_BORROW(i)  1876 LOAD_SMALL_INT(1)  1878 BINARY_OP(+)  1890 CALL(3)
      1898 POP_TOP
134   break
      1900 POP_TOP  1902 JUMP_FORWARD(to 1908)
117   for i in range(5000):
      1904 END_FOR  1906 POP_ITER
135   self.assertTrue(switched)
      1908 LOAD_FAST_BORROW(self)  1910 LOAD_ATTR(assertTrue + NULL|self)  1930 LOAD_FAST_BORROW(switched)
      1932 CALL(1)  1940 POP_TOP
136   self.assertEqual(len(seen), 4)
      1942 LOAD_FAST_BORROW(self)  1944 LOAD_ATTR(assertEqual + NULL|self)  1964 LOAD_GLOBAL(len + NULL)
      1974 LOAD_FAST_BORROW(seen)  1976 CALL(1)  1984 LOAD_SMALL_INT(4)  1986 CALL(2)
      1994 POP_TOP
137   self.assertTrue(original <= {r["pid"] for r in status(db)["inventory"]})
      1996 LOAD_FAST(self)  1998 LOAD_ATTR(assertTrue + NULL|self)  2018 LOAD_FAST(original)
      2020 LOAD_GLOBAL(status + NULL)  2030 LOAD_FAST_BORROW(db)  2032 CALL(1)  2040 LOAD_CONST('inventory')
      2042 BINARY_OP([])  2054 GET_ITER  2056 LOAD_FAST_AND_CLEAR(r)  2058 SWAP(2)  2060 BUILD_SET(0)
      2062 SWAP(2)
137   self.assertTrue(original <= {r["pid"] for r in status(db)["inventory"]})
      2064 FOR_ITER(to 2090)  2068 STORE_FAST_LOAD_FAST(r, r)  2070 LOAD_CONST('pid')
      2072 BINARY_OP([])  2084 SET_ADD(2)  2086 JUMP_BACKWARD(to 2064)
137   self.assertTrue(original <= {r["pid"] for r in status(db)["inventory"]})
      2090 END_FOR  2092 POP_ITER  2094 SWAP(2)  2096 STORE_FAST(r)  2098 COMPARE_OP(<=)
      2102 CALL(1)  2110 POP_TOP
 96   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2112 LOAD_CONST(None)  2114 LOAD_CONST(None)  2116 LOAD_CONST(None)  2118 CALL(3)
      2126 POP_TOP
 96   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2128 LOAD_CONST(None)  2130 LOAD_CONST(None)  2132 LOAD_CONST(None)  2134 CALL(3)
      2142 POP_TOP  2144 LOAD_CONST(None)  2146 RETURN_VALUE
 98   with ExitStack() as reserved:
      2148 PUSH_EXC_INFO  2150 WITH_EXCEPT_START  2152 TO_BOOL  2160 POP_JUMP_IF_TRUE(to 2168)
      2164 NOT_TAKEN  2166 RERAISE(2)
 98   with ExitStack() as reserved:
      2168 POP_TOP  2170 POP_EXCEPT  2172 POP_TOP  2174 POP_TOP  2176 POP_TOP  2178 EXTENDED_ARG(3)
      2180 JUMP_BACKWARD_NO_INTERRUPT(to 506)
  -   (compiler-generated)
      2182 COPY(3)  2184 POP_EXCEPT  2186 RERAISE(1)  2188 SWAP(2)  2190 POP_TOP
113   original = {r["pid"] for r in state["inventory"] if r["ready"]}
      2192 SWAP(2)  2194 STORE_FAST(r)  2196 RERAISE(0)
123   with client.getresponse() as reply:
      2198 PUSH_EXC_INFO  2200 WITH_EXCEPT_START  2202 TO_BOOL  2210 POP_JUMP_IF_TRUE(to 2218)
      2214 NOT_TAKEN  2216 RERAISE(2)
123   with client.getresponse() as reply:
      2218 POP_TOP  2220 POP_EXCEPT  2222 POP_TOP  2224 POP_TOP  2226 POP_TOP  2228 EXTENDED_ARG(1)
      2230 JUMP_BACKWARD_NO_INTERRUPT(to 1494)
  -   (compiler-generated)
      2232 COPY(3)  2234 POP_EXCEPT  2236 RERAISE(1)
121   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      2238 PUSH_EXC_INFO  2240 WITH_EXCEPT_START  2242 TO_BOOL  2250 POP_JUMP_IF_TRUE(to 2258)
      2254 NOT_TAKEN  2256 RERAISE(2)
121   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      2258 POP_TOP  2260 POP_EXCEPT  2262 POP_TOP  2264 POP_TOP  2266 POP_TOP  2268 EXTENDED_ARG(1)
      2270 JUMP_BACKWARD_NO_INTERRUPT(to 1510)
  -   (compiler-generated)
      2272 COPY(3)  2274 POP_EXCEPT  2276 RERAISE(1)  2278 SWAP(2)  2280 POP_TOP
137   self.assertTrue(original <= {r["pid"] for r in status(db)["inventory"]})
      2282 SWAP(2)  2284 STORE_FAST(r)  2286 RERAISE(0)
 96   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2288 PUSH_EXC_INFO  2290 WITH_EXCEPT_START  2292 TO_BOOL  2300 POP_JUMP_IF_TRUE(to 2308)
      2304 NOT_TAKEN  2306 RERAISE(2)
 96   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2308 POP_TOP  2310 POP_EXCEPT  2312 POP_TOP  2314 POP_TOP  2316 POP_TOP  2318 JUMP_BACKWARD_NO_INTERRUPT(to 2128)
  -   (compiler-generated)
      2320 COPY(3)  2322 POP_EXCEPT  2324 RERAISE(1)
 96   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2326 PUSH_EXC_INFO  2328 WITH_EXCEPT_START  2330 TO_BOOL  2338 POP_JUMP_IF_TRUE(to 2346)
      2342 NOT_TAKEN  2344 RERAISE(2)
 96   with self.cluster(True) as (cli, port), ExitStack() as stack:
      2346 POP_TOP  2348 POP_EXCEPT  2350 POP_TOP  2352 POP_TOP  2354 POP_TOP  2356 LOAD_CONST(None)
      2358 RETURN_VALUE
  -   (compiler-generated)
      2360 COPY(3)  2362 POP_EXCEPT  2364 RERAISE(1)
```

#### `ClusterTest.test_worker_loss`

```text
139   def test_worker_loss(self):
      0 RESUME(0)
140   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_FAST(os)
141   import signal
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(signal)  16 STORE_FAST(signal)
142   from http.client import HTTPException
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(('HTTPException',))  22 IMPORT_NAME(http.client)
      24 IMPORT_FROM(HTTPException)  26 STORE_FAST(HTTPException)  28 POP_TOP
144   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      30 LOAD_FAST_BORROW(self)  32 LOAD_ATTR(cluster + NULL|self)  52 CALL(0)  60 COPY(1)
      62 LOAD_SPECIAL(__exit__)  64 SWAP(2)  66 SWAP(3)  68 LOAD_SPECIAL(__enter__)
      70 CALL(0)  78 UNPACK_SEQUENCE(2)  82 STORE_FAST_STORE_FAST(cli, port)  84 LOAD_GLOBAL(closing + NULL)
      94 LOAD_GLOBAL(connect + NULL)  104 LOAD_FAST_BORROW(cli)  106 LOAD_CONST(-1)
      108 BINARY_OP([])  120 CALL(1)  128 CALL(1)  136 COPY(1)  138 LOAD_SPECIAL(__exit__)
      140 SWAP(2)  142 SWAP(3)  144 LOAD_SPECIAL(__enter__)  146 CALL(0)  154 STORE_FAST(db)
145   time.sleep(1)
      156 LOAD_GLOBAL(time)  166 LOAD_ATTR(sleep)  186 PUSH_NULL  188 LOAD_SMALL_INT(1)
      190 CALL(1)  198 POP_TOP
146   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      200 LOAD_GLOBAL(status + NULL)  210 LOAD_FAST_BORROW(db)  212 CALL(1)  220 LOAD_CONST('inventory')
      222 BINARY_OP([])  234 GET_ITER  236 LOAD_FAST_AND_CLEAR(r)  238 SWAP(2)  240 BUILD_SET(0)
      242 SWAP(2)
146   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      244 FOR_ITER(to 304)  248 STORE_FAST_LOAD_FAST(r, r)  250 LOAD_CONST('ready')
      252 BINARY_OP([])  264 TO_BOOL  272 POP_JUMP_IF_TRUE(to 282)  276 NOT_TAKEN  278 JUMP_BACKWARD(to 244)
146   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      282 LOAD_FAST_BORROW(r)  284 LOAD_CONST('pid')  286 BINARY_OP([])  298 SET_ADD(2)
      300 JUMP_BACKWARD(to 244)
146   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      304 END_FOR  306 POP_ITER  308 STORE_FAST(old)  310 STORE_FAST(r)
147   self.assertEqual(len(old), 3)
      312 LOAD_FAST_BORROW(self)  314 LOAD_ATTR(assertEqual + NULL|self)  334 LOAD_GLOBAL(len + NULL)
      344 LOAD_FAST_BORROW(old)  346 CALL(1)  354 LOAD_SMALL_INT(3)  356 CALL(2)  364 POP_TOP
148   victim = min(old)
      366 LOAD_GLOBAL(min + NULL)  376 LOAD_FAST_BORROW(old)  378 CALL(1)  386 STORE_FAST(victim)
149   attempts = errors = 0
      388 LOAD_SMALL_INT(0)  390 COPY(1)  392 STORE_FAST_STORE_FAST(attempts, errors)
150   replacement = detected = None
      394 LOAD_CONST(None)  396 COPY(1)  398 STORE_FAST_STORE_FAST(replacement, detected)
151   seen = set()
      400 LOAD_GLOBAL(set + NULL)  410 CALL(0)  418 STORE_FAST(seen)
152   start = time.monotonic_ns()
      420 LOAD_GLOBAL(time)  430 LOAD_ATTR(monotonic_ns)  450 PUSH_NULL  452 CALL(0)
      460 STORE_FAST(start)
153   os.kill(victim, signal.SIGKILL)
      462 LOAD_FAST_BORROW(os)  464 LOAD_ATTR(kill + NULL|self)  484 LOAD_FAST_BORROW_LOAD_FAST_BORROW(victim, signal)
      486 LOAD_ATTR(SIGKILL)  506 CALL(2)  514 POP_TOP
154   while time.monotonic_ns() - start < 8_000_000_000:
      516 LOAD_GLOBAL(time)  526 LOAD_ATTR(monotonic_ns)  546 PUSH_NULL  548 CALL(0)
      556 LOAD_FAST_BORROW(start)  558 BINARY_OP(-)  570 LOAD_CONST(8000000000)  572 COMPARE_OP(bool(<))
      576 EXTENDED_ARG(1)  578 POP_JUMP_IF_FALSE(to 1262)  582 NOT_TAKEN
155   attempts += 1
      584 LOAD_FAST_BORROW(attempts)  586 LOAD_SMALL_INT(1)  588 BINARY_OP(+=)  600 STORE_FAST(attempts)
156   try:
      602 NOP
157   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      604 LOAD_GLOBAL(closing + NULL)  614 LOAD_GLOBAL(HTTPConnection + NULL)  624 LOAD_CONST('127.0.0.1')
      626 LOAD_FAST_BORROW(port)  628 LOAD_SMALL_INT(2)  630 LOAD_CONST(('timeout',))
      632 CALL_KW(3)  640 CALL(1)  648 COPY(1)  650 LOAD_SPECIAL(__exit__)  652 SWAP(2)
      654 SWAP(3)  656 LOAD_SPECIAL(__enter__)  658 CALL(0)  666 STORE_FAST(client)
158   client.request("GET", "/")
      668 LOAD_FAST_BORROW(client)  670 LOAD_ATTR(request + NULL|self)  690 LOAD_CONST('GET')
      692 LOAD_CONST('/')  694 CALL(2)  702 POP_TOP
159   with client.getresponse() as reply:
      704 LOAD_FAST_BORROW(client)  706 LOAD_ATTR(getresponse + NULL|self)  726 CALL(0)
      734 COPY(1)  736 LOAD_SPECIAL(__exit__)  738 SWAP(2)  740 SWAP(3)  742 LOAD_SPECIAL(__enter__)
      744 CALL(0)  752 STORE_FAST(reply)
160   if reply.status == 200:
      754 LOAD_FAST_BORROW(reply)  756 LOAD_ATTR(status)  776 LOAD_SMALL_INT(200)
      778 COMPARE_OP(bool(==))  782 POP_JUMP_IF_FALSE(to 870)  786 NOT_TAKEN
161   seen.add(int(reply.read()))
      788 LOAD_FAST_BORROW(seen)  790 LOAD_ATTR(add + NULL|self)  810 LOAD_GLOBAL(int + NULL)
      820 LOAD_FAST_BORROW(reply)  822 LOAD_ATTR(read + NULL|self)  842 CALL(0)  850 CALL(1)
      858 CALL(1)  866 POP_TOP  868 JUMP_FORWARD(to 888)
163   errors += 1
      870 LOAD_FAST_BORROW(errors)  872 LOAD_SMALL_INT(1)  874 BINARY_OP(+=)  886 STORE_FAST(errors)
159   with client.getresponse() as reply:
      888 LOAD_CONST(None)  890 LOAD_CONST(None)  892 LOAD_CONST(None)  894 CALL(3)
      902 POP_TOP
157   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      904 LOAD_CONST(None)  906 LOAD_CONST(None)  908 LOAD_CONST(None)  910 CALL(3)
      918 POP_TOP
166   ready = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      920 LOAD_GLOBAL(status + NULL)  930 LOAD_FAST(db)  932 CALL(1)  940 LOAD_CONST('inventory')
      942 BINARY_OP([])  954 GET_ITER  956 LOAD_FAST_AND_CLEAR(r)  958 SWAP(2)  960 BUILD_SET(0)
      962 SWAP(2)
166   ready = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      964 FOR_ITER(to 1024)  968 STORE_FAST_LOAD_FAST(r, r)  970 LOAD_CONST('ready')
      972 BINARY_OP([])  984 TO_BOOL  992 POP_JUMP_IF_TRUE(to 1002)  996 NOT_TAKEN  998 JUMP_BACKWARD(to 964)
166   ready = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      1002 LOAD_FAST(r)  1004 LOAD_CONST('pid')  1006 BINARY_OP([])  1018 SET_ADD(2)
      1020 JUMP_BACKWARD(to 964)
166   ready = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      1024 END_FOR  1026 POP_ITER  1028 STORE_FAST(ready)  1030 STORE_FAST(r)
167   if victim not in ready and detected is None:
      1032 LOAD_FAST(victim)  1034 LOAD_FAST(ready)  1036 CONTAINS_OP(not in)  1040 POP_JUMP_IF_FALSE(to 1110)
      1044 NOT_TAKEN  1046 LOAD_FAST(detected)  1048 POP_JUMP_IF_NOT_NONE(to 1110)
      1052 NOT_TAKEN
168   detected = time.monotonic_ns() - start
      1054 LOAD_GLOBAL(time)  1064 LOAD_ATTR(monotonic_ns)  1084 PUSH_NULL  1086 CALL(0)
      1094 LOAD_FAST(start)  1096 BINARY_OP(-)  1108 STORE_FAST(detected)
169   if len(ready) == 3 and ready - old and ready <= seen:
      1110 LOAD_GLOBAL(len + NULL)  1120 LOAD_FAST(ready)  1122 CALL(1)  1130 LOAD_SMALL_INT(3)
      1132 COMPARE_OP(bool(==))  1136 POP_JUMP_IF_TRUE(to 1148)  1140 NOT_TAKEN  1142 EXTENDED_ARG(1)
      1144 JUMP_BACKWARD(to 516)
169   if len(ready) == 3 and ready - old and ready <= seen:
      1148 LOAD_FAST(ready)  1150 LOAD_FAST(old)  1152 BINARY_OP(-)  1164 TO_BOOL  1172 POP_JUMP_IF_TRUE(to 1184)
      1176 NOT_TAKEN  1178 EXTENDED_ARG(1)  1180 JUMP_BACKWARD(to 516)
169   if len(ready) == 3 and ready - old and ready <= seen:
      1184 LOAD_FAST(ready)  1186 LOAD_FAST(seen)  1188 COMPARE_OP(bool(<=))  1192 POP_JUMP_IF_TRUE(to 1204)
      1196 NOT_TAKEN  1198 EXTENDED_ARG(1)  1200 JUMP_BACKWARD(to 516)
170   replacement = time.monotonic_ns() - start
      1204 LOAD_GLOBAL(time)  1214 LOAD_ATTR(monotonic_ns)  1234 PUSH_NULL  1236 CALL(0)
      1244 LOAD_FAST(start)  1246 BINARY_OP(-)  1258 STORE_FAST(replacement)
171   break
      1260 NOP
172   self.assertIsNotNone(replacement)
      1262 LOAD_FAST_BORROW(self)  1264 LOAD_ATTR(assertIsNotNone + NULL|self)  1284 LOAD_FAST_BORROW(replacement)
      1286 CALL(1)  1294 POP_TOP
173   self.assertEqual(old - ready, {victim})
      1296 LOAD_FAST_BORROW(self)  1298 LOAD_ATTR(assertEqual + NULL|self)  1318 LOAD_FAST_BORROW(old)
      1320 LOAD_FAST_CHECK(ready)  1322 BINARY_OP(-)  1334 LOAD_FAST_BORROW(victim)
      1336 BUILD_SET(1)  1338 CALL(2)  1346 POP_TOP
174   print("worker-loss", attempts, errors, detected, replacement)
      1348 LOAD_GLOBAL(print + NULL)  1358 LOAD_CONST('worker-loss')  1360 LOAD_FAST_BORROW_LOAD_FAST_BORROW(attempts, errors)
      1362 LOAD_FAST_BORROW_LOAD_FAST_BORROW(detected, replacement)  1364 CALL(5)
      1372 POP_TOP
144   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1374 LOAD_CONST(None)  1376 LOAD_CONST(None)  1378 LOAD_CONST(None)  1380 CALL(3)
      1388 POP_TOP
144   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1390 LOAD_CONST(None)  1392 LOAD_CONST(None)  1394 LOAD_CONST(None)  1396 CALL(3)
      1404 POP_TOP  1406 LOAD_CONST(None)  1408 RETURN_VALUE
  -   (compiler-generated)
      1410 SWAP(2)  1412 POP_TOP
146   old = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      1414 SWAP(2)  1416 STORE_FAST(r)  1418 RERAISE(0)
159   with client.getresponse() as reply:
      1420 PUSH_EXC_INFO  1422 WITH_EXCEPT_START  1424 TO_BOOL  1432 POP_JUMP_IF_TRUE(to 1440)
      1436 NOT_TAKEN  1438 RERAISE(2)
159   with client.getresponse() as reply:
      1440 POP_TOP  1442 POP_EXCEPT  1444 POP_TOP  1446 POP_TOP  1448 POP_TOP  1450 EXTENDED_ARG(1)
      1452 JUMP_BACKWARD_NO_INTERRUPT(to 904)
  -   (compiler-generated)
      1454 COPY(3)  1456 POP_EXCEPT  1458 RERAISE(1)
157   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      1460 PUSH_EXC_INFO  1462 WITH_EXCEPT_START  1464 TO_BOOL  1472 POP_JUMP_IF_TRUE(to 1480)
      1476 NOT_TAKEN  1478 RERAISE(2)
157   with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
      1480 POP_TOP  1482 POP_EXCEPT  1484 POP_TOP  1486 POP_TOP  1488 POP_TOP  1490 EXTENDED_ARG(1)
      1492 JUMP_BACKWARD_NO_INTERRUPT(to 920)
  -   (compiler-generated)
      1494 COPY(3)  1496 POP_EXCEPT  1498 RERAISE(1)  1500 PUSH_EXC_INFO
164   except (OSError, HTTPException, ValueError):
      1502 LOAD_GLOBAL(OSError)  1512 LOAD_FAST(HTTPException)  1514 LOAD_GLOBAL(ValueError)
      1524 BUILD_TUPLE(3)  1526 CHECK_EXC_MATCH  1528 POP_JUMP_IF_FALSE(to 1560)  1532 NOT_TAKEN
      1534 POP_TOP
165   errors += 1
      1536 LOAD_FAST(errors)  1538 LOAD_SMALL_INT(1)  1540 BINARY_OP(+=)  1552 STORE_FAST(errors)
      1554 POP_EXCEPT  1556 EXTENDED_ARG(1)  1558 JUMP_BACKWARD_NO_INTERRUPT(to 920)
164   except (OSError, HTTPException, ValueError):
      1560 RERAISE(0)
  -   (compiler-generated)
      1562 COPY(3)  1564 POP_EXCEPT  1566 RERAISE(1)  1568 SWAP(2)  1570 POP_TOP
166   ready = {r["pid"] for r in status(db)["inventory"] if r["ready"]}
      1572 SWAP(2)  1574 STORE_FAST(r)  1576 RERAISE(0)
144   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1578 PUSH_EXC_INFO  1580 WITH_EXCEPT_START  1582 TO_BOOL  1590 POP_JUMP_IF_TRUE(to 1598)
      1594 NOT_TAKEN  1596 RERAISE(2)
144   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1598 POP_TOP  1600 POP_EXCEPT  1602 POP_TOP  1604 POP_TOP  1606 POP_TOP  1608 JUMP_BACKWARD_NO_INTERRUPT(to 1390)
  -   (compiler-generated)
      1610 COPY(3)  1612 POP_EXCEPT  1614 RERAISE(1)
144   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1616 PUSH_EXC_INFO  1618 WITH_EXCEPT_START  1620 TO_BOOL  1628 POP_JUMP_IF_TRUE(to 1636)
      1632 NOT_TAKEN  1634 RERAISE(2)
144   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      1636 POP_TOP  1638 POP_EXCEPT  1640 POP_TOP  1642 POP_TOP  1644 POP_TOP  1646 LOAD_CONST(None)
      1648 RETURN_VALUE
  -   (compiler-generated)
      1650 COPY(3)  1652 POP_EXCEPT  1654 RERAISE(1)
```

#### `ClusterTest.test_pending`

```text
176   def test_pending(self):
      0 RESUME(0)
177   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(cluster + NULL|self)  24 CALL(0)  32 COPY(1)
      34 LOAD_SPECIAL(__exit__)  36 SWAP(2)  38 SWAP(3)  40 LOAD_SPECIAL(__enter__)
      42 CALL(0)  50 UNPACK_SEQUENCE(2)  54 STORE_FAST_STORE_FAST(cli, port)  56 LOAD_GLOBAL(closing + NULL)
      66 LOAD_GLOBAL(connect + NULL)  76 LOAD_FAST_BORROW(cli)  78 LOAD_CONST(-1)
      80 BINARY_OP([])  92 CALL(1)  100 CALL(1)  108 COPY(1)  110 LOAD_SPECIAL(__exit__)
      112 SWAP(2)  114 SWAP(3)  116 LOAD_SPECIAL(__enter__)  118 CALL(0)  126 STORE_FAST(db)
178   path = Path(cli[-1]).with_suffix(".json")
      128 LOAD_GLOBAL(Path + NULL)  138 LOAD_FAST_BORROW(cli)  140 LOAD_CONST(-1)
      142 BINARY_OP([])  154 CALL(1)  162 LOAD_ATTR(with_suffix + NULL|self)  182 LOAD_CONST('.json')
      184 CALL(1)  192 STORE_FAST(path)
179   path.write_text(json.dumps(dict(status(db)["desired"]["demo"], mem_mb=512)))
      194 LOAD_FAST_BORROW(path)  196 LOAD_ATTR(write_text + NULL|self)  216 LOAD_GLOBAL(json)
      226 LOAD_ATTR(dumps)  246 PUSH_NULL  248 LOAD_GLOBAL(dict + NULL)  258 LOAD_GLOBAL(status + NULL)
      268 LOAD_FAST_BORROW(db)  270 CALL(1)  278 LOAD_CONST('desired')  280 BINARY_OP([])
      292 LOAD_CONST('demo')  294 BINARY_OP([])  306 LOAD_CONST(512)  308 LOAD_CONST(('mem_mb',))
      310 CALL_KW(2)  318 CALL(1)  326 CALL(1)  334 POP_TOP
180   update(db, Namespace(action="apply", file=path))
      336 LOAD_GLOBAL(update + NULL)  346 LOAD_FAST_BORROW(db)  348 LOAD_GLOBAL(Namespace + NULL)
      358 LOAD_CONST('apply')  360 LOAD_FAST_BORROW(path)  362 LOAD_CONST(('action', 'file'))
      364 CALL_KW(2)  372 CALL(2)  380 POP_TOP
181   time.sleep(1)
      382 LOAD_GLOBAL(time)  392 LOAD_ATTR(sleep)  412 PUSH_NULL  414 LOAD_SMALL_INT(1)
      416 CALL(1)  424 POP_TOP
182   rows = status(db)["inventory"]
      426 LOAD_GLOBAL(status + NULL)  436 LOAD_FAST_BORROW(db)  438 CALL(1)  446 LOAD_CONST('inventory')
      448 BINARY_OP([])  460 STORE_FAST(rows)
183   self.assertEqual(len(rows), 3)
      462 LOAD_FAST_BORROW(self)  464 LOAD_ATTR(assertEqual + NULL|self)  484 LOAD_GLOBAL(len + NULL)
      494 LOAD_FAST_BORROW(rows)  496 CALL(1)  504 LOAD_SMALL_INT(3)  506 CALL(2)  514 POP_TOP
184   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      516 LOAD_FAST(self)  518 LOAD_ATTR(assertTrue + NULL|self)  538 LOAD_GLOBAL(all)
      548 COPY(1)  550 LOAD_COMMON_CONSTANT(<built-in function all>)  552 IS_OP(is)
      554 POP_JUMP_IF_FALSE(to 614)  558 NOT_TAKEN  560 POP_TOP  562 LOAD_CONST(<genexpr>)
      564 MAKE_FUNCTION  566 LOAD_FAST_BORROW(rows)  568 GET_ITER  570 CALL(0)
184   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      578 FOR_ITER(to 606)  582 TO_BOOL  590 POP_JUMP_IF_FALSE(to 600)  594 NOT_TAKEN
      596 JUMP_BACKWARD(to 578)
184   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      600 POP_ITER  602 LOAD_CONST(False)  604 JUMP_FORWARD(to 640)
184   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      606 END_FOR  608 POP_ITER  610 LOAD_CONST(True)  612 JUMP_FORWARD(to 640)
184   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      614 PUSH_NULL  616 LOAD_CONST(<genexpr>)  618 MAKE_FUNCTION  620 LOAD_FAST_BORROW(rows)
      622 GET_ITER  624 CALL(0)  632 CALL(1)
184   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      640 CALL(1)  648 POP_TOP
177   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      650 LOAD_CONST(None)  652 LOAD_CONST(None)  654 LOAD_CONST(None)  656 CALL(3)
      664 POP_TOP
177   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      666 LOAD_CONST(None)  668 LOAD_CONST(None)  670 LOAD_CONST(None)  672 CALL(3)
      680 POP_TOP  682 LOAD_CONST(None)  684 RETURN_VALUE  686 PUSH_EXC_INFO  688 WITH_EXCEPT_START
      690 TO_BOOL  698 POP_JUMP_IF_TRUE(to 706)  702 NOT_TAKEN  704 RERAISE(2)
177   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      706 POP_TOP  708 POP_EXCEPT  710 POP_TOP  712 POP_TOP  714 POP_TOP  716 JUMP_BACKWARD_NO_INTERRUPT(to 666)
  -   (compiler-generated)
      718 COPY(3)  720 POP_EXCEPT  722 RERAISE(1)
177   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      724 PUSH_EXC_INFO  726 WITH_EXCEPT_START  728 TO_BOOL  736 POP_JUMP_IF_TRUE(to 744)
      740 NOT_TAKEN  742 RERAISE(2)
177   with self.cluster() as (cli, port), closing(connect(cli[-1])) as db:
      744 POP_TOP  746 POP_EXCEPT  748 POP_TOP  750 POP_TOP  752 POP_TOP  754 LOAD_CONST(None)
      756 RETURN_VALUE
  -   (compiler-generated)
      758 COPY(3)  760 POP_EXCEPT  762 RERAISE(1)
```

#### `ClusterTest.test_pending.<locals>.<genexpr>`

```text
184   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
184   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      8 FOR_ITER(to 68)  12 STORE_FAST_LOAD_FAST(r, r)  14 LOAD_CONST('bucket')  16 BINARY_OP([])
      28 LOAD_CONST(None)  30 IS_OP(is)  32 COPY(1)  34 TO_BOOL  42 POP_JUMP_IF_FALSE(to 58)
      46 NOT_TAKEN  48 POP_TOP  50 LOAD_CONST('pid')  52 LOAD_FAST_BORROW(r)  54 CONTAINS_OP(not in)
184   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      58 YIELD_VALUE(0)  60 RESUME(5)  62 POP_TOP  64 JUMP_BACKWARD(to 8)
184   self.assertTrue(all(r["bucket"] is None and "pid" not in r for r in rows))
      68 END_FOR  70 POP_ITER  72 LOAD_CONST(None)  74 RETURN_VALUE
  -   (compiler-generated)
      76 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  78 RERAISE(1)
```
