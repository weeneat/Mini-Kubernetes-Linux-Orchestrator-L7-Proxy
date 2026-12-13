# 003 — How many fresh HTTP connections can one worker serve?

One client issued 4,500 timed GETs to one worker. **All 4,500 returned the
correct PID with status 200 in 1.478393212 seconds, or 3,043.85 requests/s.**
This measures a serial loopback client and server together. It excludes
process startup and says nothing yet about the future proxy.

## Reproduce the run

- Run `python3 -m unittest -v test_worker` from the root on Linux with procfs.
  One process starts the other and waits for its port. Each request opens a
  fresh TCP connection. The client checks the status and exact body.
- Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4,
  normal scheduler, no CPU pinning. The sandbox blocked sockets, so the
  passing run used host loopback. Test duration including setup was 1.578 s.
- Measured the two new Python files on the original documentation tree
  `a99e9c7`. Its re-signed equivalent is parent `0936230`. No other project
  code existed. Use `git log -1 --diff-filter=A -- explanations/003-perf-worker.md`
  for the commit and `git hash-object minikube_py/demo_svc/worker.py test_worker.py`
  to check source identities in that order.

```text
4cb31014245772dae1f6b9eec8a0c51a5281a916
e5ab2e9e1587fe83034f5588be5f75e64db69f39
```

| Batch | GETs | Wall ns | Worker CPU ns |
| --- | ---: | ---: | ---: |
| Warm-up, excluded | 100 | 36,633,369 | 19,252,575 |
| 1 | 500 | 154,065,094 | 86,886,431 |
| 2 | 500 | 155,282,171 | 86,402,976 |
| 3 | 500 | 162,190,259 | 82,525,890 |
| 4 | 500 | 153,559,087 | 74,540,954 |
| 5 | 500 | 165,966,317 | 92,774,864 |
| 6 | 500 | 168,336,019 | 86,559,402 |
| 7 | 500 | 157,145,167 | 78,472,038 |
| 8 | 500 | 187,566,245 | 93,006,896 |
| 9 | 500 | 174,282,853 | 96,149,265 |
| Timed total | 4,500 | 1,478,393,212 | 777,318,716 |

## What would be ideal here?

The worker runs one request at a time. The first field of its Linux
`schedstat` file counts time scheduled on CPU. The test reads that counter
just outside each wall-time interval. These are estimates at batch boundaries.

- **Observed** throughput is 4,500 / 1.478393212 = 3,043.85 requests/s.
  Mean elapsed time is 1,478,393,212 / 4,500 = 328,532 ns/request.
- **Idealized worker bound** assumes one fully occupied logical CPU, the same
  average CPU cost per request, and no gaps between requests. At
  777,318,716 / 4,500 = 172,737 ns/request, one CPU supplies
  1,000,000,000 / 172,737.49 = 5,789.13 requests/s. The serial client
  cannot keep the worker continuously busy. This model ignores changes in
  CPU frequency, contention and code paths at saturation.
- **Practical target** uses the third fastest of nine equal batches so that
  three batches reached or beat it. That gives 500 / 0.155282171 = 3,219.94
  requests/s, or 55.62% of the CPU bound. This is a short-run target on
  this host. A longer, independent run would test its sustainability.

Compute each gap as target minus observed using unrounded rates. Divide
that difference by the target for the percentage.

| Comparison | Gap in requests/s | Below target |
| --- | ---: | ---: |
| CPU model | 2,745.29 | 47.42% |
| Practical | 176.10 | 5.47% |

## Follow one request

Suppose the child PID is 4821. The server binds port zero and prints its
assigned port once. The parent reads this line through a pipe. On each
`GET /`, the handler calls `os.getpid()`, formats `4821\n`, encodes five
bytes, and sends the headers with length 5 followed by the body. The test
compares those bytes with the PID it got from the OS. A stale response from
another worker would fail this check.

In the listing below, `CALL` at offset 34 in `do_GET` obtains the PID.
`BUILD_STRING` and the next `CALL` prepare the body. The client's backward
jump to 572 repeats the request. The jump to 408 starts the next batch.

**Inferred costs.** Accepting TCP connections, parsing requests, building
headers, writing responses and closing sockets recur per request. The worker
can sleep waiting for a request or a slow client. The 155.79 µs difference
between elapsed and worker CPU time per request includes client work,
scheduling and waits. Some client work overlaps worker CPU time. We did
not separately time system calls or profile memory. For a fixed-size GET,
CPU work grows linearly with request count. Only one handler and one
response need be live at once. Kernel TCP state can outlive closed sockets.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/demo_svc/worker.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)
  2   from http.server import BaseHTTPRequestHandler, HTTPServer
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(('BaseHTTPRequestHandler', 'HTTPServer'))
      14 IMPORT_NAME(http.server)  16 IMPORT_FROM(BaseHTTPRequestHandler)  18 STORE_NAME(BaseHTTPRequestHandler)
      20 IMPORT_FROM(HTTPServer)  22 STORE_NAME(HTTPServer)  24 POP_TOP
  5   class Worker(BaseHTTPRequestHandler):
      26 LOAD_BUILD_CLASS  28 PUSH_NULL  30 LOAD_CONST(Worker)  32 MAKE_FUNCTION  34 LOAD_CONST('Worker')
      36 LOAD_NAME(BaseHTTPRequestHandler)  38 CALL(3)  46 STORE_NAME(Worker)
 17   if __name__ == "__main__":
      48 LOAD_NAME(__name__)  50 LOAD_CONST('__main__')  52 COMPARE_OP(bool(==))  56 POP_JUMP_IF_FALSE(to 190)
      60 NOT_TAKEN
 18   with HTTPServer(("127.0.0.1", 0), Worker) as server:
      62 LOAD_NAME(HTTPServer)  64 PUSH_NULL  66 LOAD_CONST(('127.0.0.1', 0))  68 LOAD_NAME(Worker)
      70 CALL(2)  78 COPY(1)  80 LOAD_SPECIAL(__exit__)  82 SWAP(2)  84 SWAP(3)  86 LOAD_SPECIAL(__enter__)
      88 CALL(0)  96 STORE_NAME(server)
 19   print(server.server_port, flush=True)
      98 LOAD_NAME(print)  100 PUSH_NULL  102 LOAD_NAME(server)  104 LOAD_ATTR(server_port)
      124 LOAD_CONST(True)  126 LOAD_CONST(('flush',))  128 CALL_KW(2)  136 POP_TOP
 20   server.serve_forever()
      138 LOAD_NAME(server)  140 LOAD_ATTR(serve_forever + NULL|self)  160 CALL(0)
      168 POP_TOP
 18   with HTTPServer(("127.0.0.1", 0), Worker) as server:
      170 LOAD_CONST(None)  172 LOAD_CONST(None)  174 LOAD_CONST(None)  176 CALL(3)
      184 POP_TOP  186 LOAD_CONST(None)  188 RETURN_VALUE
 17   if __name__ == "__main__":
      190 LOAD_CONST(None)  192 RETURN_VALUE
 18   with HTTPServer(("127.0.0.1", 0), Worker) as server:
      194 PUSH_EXC_INFO  196 WITH_EXCEPT_START  198 TO_BOOL  206 POP_JUMP_IF_TRUE(to 214)
      210 NOT_TAKEN  212 RERAISE(2)
 18   with HTTPServer(("127.0.0.1", 0), Worker) as server:
      214 POP_TOP  216 POP_EXCEPT  218 POP_TOP  220 POP_TOP  222 POP_TOP  224 LOAD_CONST(None)
      226 RETURN_VALUE
  -   (compiler-generated)
      228 COPY(3)  230 POP_EXCEPT  232 RERAISE(1)
```

#### `Worker`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  5   class Worker(BaseHTTPRequestHandler):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('Worker')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(5)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
  6   def do_GET(self):
      20 LOAD_CONST(do_GET)  22 MAKE_FUNCTION  24 STORE_NAME(do_GET)
 14   def log_message(self, format, *args):
      26 LOAD_CONST(log_message)  28 MAKE_FUNCTION  30 STORE_NAME(log_message)  32 LOAD_CONST(())
      34 STORE_NAME(__static_attributes__)  36 LOAD_FAST_BORROW(__classdict__)  38 STORE_NAME(__classdictcell__)
      40 LOAD_CONST(None)  42 RETURN_VALUE
```

#### `Worker.do_GET`

```text
  6   def do_GET(self):
      0 RESUME(0)
  7   body = f"{os.getpid()}\n".encode("ascii")
      2 LOAD_GLOBAL(os)  12 LOAD_ATTR(getpid)  32 PUSH_NULL  34 CALL(0)  42 FORMAT_SIMPLE
      44 LOAD_CONST('\n')  46 BUILD_STRING(2)  48 LOAD_ATTR(encode + NULL|self)  68 LOAD_CONST('ascii')
      70 CALL(1)  78 STORE_FAST(body)
  8   self.send_response(200)
      80 LOAD_FAST_BORROW(self)  82 LOAD_ATTR(send_response + NULL|self)  102 LOAD_SMALL_INT(200)
      104 CALL(1)  112 POP_TOP
  9   self.send_header("Content-Type", "text/plain")
      114 LOAD_FAST_BORROW(self)  116 LOAD_ATTR(send_header + NULL|self)  136 LOAD_CONST('Content-Type')
      138 LOAD_CONST('text/plain')  140 CALL(2)  148 POP_TOP
 10   self.send_header("Content-Length", str(len(body)))
      150 LOAD_FAST_BORROW(self)  152 LOAD_ATTR(send_header + NULL|self)  172 LOAD_CONST('Content-Length')
      174 LOAD_GLOBAL(str + NULL)  184 LOAD_GLOBAL(len + NULL)  194 LOAD_FAST_BORROW(body)
      196 CALL(1)  204 CALL(1)  212 CALL(2)  220 POP_TOP
 11   self.end_headers()
      222 LOAD_FAST_BORROW(self)  224 LOAD_ATTR(end_headers + NULL|self)  244 CALL(0)
      252 POP_TOP
 12   self.wfile.write(body)
      254 LOAD_FAST_BORROW(self)  256 LOAD_ATTR(wfile)  276 LOAD_ATTR(write + NULL|self)
      296 LOAD_FAST_BORROW(body)  298 CALL(1)  306 POP_TOP  308 LOAD_CONST(None)  310 RETURN_VALUE
```

#### `Worker.log_message`

```text
 14   def log_message(self, format, *args):
      0 RESUME(0)
 15   pass  # Keep per-request logs out of the demo benchmark.
      2 LOAD_CONST(None)  4 RETURN_VALUE
```

### `test_worker.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import select
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(select)  8 STORE_NAME(select)
  2   import subprocess
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(subprocess)  16 STORE_NAME(subprocess)
  3   import sys
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(sys)  24 STORE_NAME(sys)
  4   import time
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(time)  32 STORE_NAME(time)
  5   import unittest
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(unittest)  40 STORE_NAME(unittest)
  6   from http.client import HTTPConnection
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(('HTTPConnection',))  46 IMPORT_NAME(http.client)
      48 IMPORT_FROM(HTTPConnection)  50 STORE_NAME(HTTPConnection)  52 POP_TOP
  7   from pathlib import Path
      54 LOAD_SMALL_INT(0)  56 LOAD_CONST(('Path',))  58 IMPORT_NAME(pathlib)  60 IMPORT_FROM(Path)
      62 STORE_NAME(Path)  64 POP_TOP
  9   class WorkerTest(unittest.TestCase):
      66 LOAD_BUILD_CLASS  68 PUSH_NULL  70 LOAD_CONST(WorkerTest)  72 MAKE_FUNCTION
      74 LOAD_CONST('WorkerTest')  76 LOAD_NAME(unittest)  78 LOAD_ATTR(TestCase)
      98 CALL(3)  106 STORE_NAME(WorkerTest)  108 LOAD_CONST(None)  110 RETURN_VALUE
```

#### `WorkerTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  9   class WorkerTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('WorkerTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(9)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 10   def test_pid(self):
      20 LOAD_CONST(test_pid)  22 MAKE_FUNCTION  24 STORE_NAME(test_pid)  26 LOAD_CONST(())
      28 STORE_NAME(__static_attributes__)  30 LOAD_FAST_BORROW(__classdict__)  32 STORE_NAME(__classdictcell__)
      34 LOAD_CONST(None)  36 RETURN_VALUE
```

#### `WorkerTest.test_pid`

```text
 10   def test_pid(self):
      0 RESUME(0)
 11   command = [sys.executable, "-m", "minikube_py.demo_svc.worker"]
      2 LOAD_GLOBAL(sys)  12 LOAD_ATTR(executable)  32 LOAD_CONST('-m')  34 LOAD_CONST('minikube_py.demo_svc.worker')
      36 BUILD_LIST(3)  38 STORE_FAST(command)
 12   with subprocess.Popen(command, stdout=subprocess.PIPE) as child:
      40 LOAD_GLOBAL(subprocess)  50 LOAD_ATTR(Popen)  70 PUSH_NULL  72 LOAD_FAST_BORROW(command)
      74 LOAD_GLOBAL(subprocess)  84 LOAD_ATTR(PIPE)  104 LOAD_CONST(('stdout',))
      106 CALL_KW(2)  114 COPY(1)  116 LOAD_SPECIAL(__exit__)  118 SWAP(2)  120 SWAP(3)
      122 LOAD_SPECIAL(__enter__)  124 CALL(0)  132 STORE_FAST(child)
 13   try:
      134 NOP
 14   self.assertTrue(select.select([child.stdout], [], [], 5)[0])
      136 LOAD_FAST_BORROW(self)  138 LOAD_ATTR(assertTrue + NULL|self)  158 LOAD_GLOBAL(select)
      168 LOAD_ATTR(select)  188 PUSH_NULL  190 LOAD_FAST_BORROW(child)  192 LOAD_ATTR(stdout)
      212 BUILD_LIST(1)  214 BUILD_LIST(0)  216 BUILD_LIST(0)  218 LOAD_SMALL_INT(5)
      220 CALL(4)  228 LOAD_SMALL_INT(0)  230 BINARY_OP([])  242 CALL(1)  250 POP_TOP
 15   port = int(child.stdout.readline())
      252 LOAD_GLOBAL(int + NULL)  262 LOAD_FAST_BORROW(child)  264 LOAD_ATTR(stdout)
      284 LOAD_ATTR(readline + NULL|self)  304 CALL(0)  312 CALL(1)  320 STORE_FAST(port)
 16   stats = Path(f"/proc/{child.pid}/schedstat")
      322 LOAD_GLOBAL(Path + NULL)  332 LOAD_CONST('/proc/')  334 LOAD_FAST_BORROW(child)
      336 LOAD_ATTR(pid)  356 FORMAT_SIMPLE  358 LOAD_CONST('/schedstat')  360 BUILD_STRING(3)
      362 CALL(1)  370 STORE_FAST(stats)
 17   for count in [100] + [500] * 9:
      372 LOAD_SMALL_INT(100)  374 BUILD_LIST(1)  376 LOAD_CONST(500)  378 BUILD_LIST(1)
      380 LOAD_SMALL_INT(9)  382 BINARY_OP(*)  394 BINARY_OP(+)  406 GET_ITER
 17   for count in [100] + [500] * 9:
      408 EXTENDED_ARG(1)  410 FOR_ITER(to 1110)  414 STORE_FAST(count)
 18   cpu = int(stats.read_text().split()[0])
      416 LOAD_GLOBAL(int + NULL)  426 LOAD_FAST_BORROW(stats)  428 LOAD_ATTR(read_text + NULL|self)
      448 CALL(0)  456 LOAD_ATTR(split + NULL|self)  476 CALL(0)  484 LOAD_SMALL_INT(0)
      486 BINARY_OP([])  498 CALL(1)  506 STORE_FAST(cpu)
 19   start = time.perf_counter_ns()
      508 LOAD_GLOBAL(time)  518 LOAD_ATTR(perf_counter_ns)  538 PUSH_NULL  540 CALL(0)
      548 STORE_FAST(start)
 20   for _ in range(count):
      550 LOAD_GLOBAL(range + NULL)  560 LOAD_FAST_BORROW(count)  562 CALL(1)  570 GET_ITER
 20   for _ in range(count):
      572 FOR_ITER(to 918)  576 STORE_FAST(_)
 21   client = HTTPConnection("127.0.0.1", port, timeout=2)
      578 LOAD_GLOBAL(HTTPConnection + NULL)  588 LOAD_CONST('127.0.0.1')  590 LOAD_FAST_BORROW(port)
      592 LOAD_SMALL_INT(2)  594 LOAD_CONST(('timeout',))  596 CALL_KW(3)  604 STORE_FAST(client)
 22   client.request("GET", "/")
      606 LOAD_FAST_BORROW(client)  608 LOAD_ATTR(request + NULL|self)  628 LOAD_CONST('GET')
      630 LOAD_CONST('/')  632 CALL(2)  640 POP_TOP
 23   with client.getresponse() as reply:
      642 LOAD_FAST_BORROW(client)  644 LOAD_ATTR(getresponse + NULL|self)  664 CALL(0)
      672 COPY(1)  674 LOAD_SPECIAL(__exit__)  676 SWAP(2)  678 SWAP(3)  680 LOAD_SPECIAL(__enter__)
      682 CALL(0)  690 STORE_FAST(reply)
 24   self.assertEqual(reply.status, 200)
      692 LOAD_FAST_BORROW(self)  694 LOAD_ATTR(assertEqual + NULL|self)  714 LOAD_FAST_BORROW(reply)
      716 LOAD_ATTR(status)  736 LOAD_SMALL_INT(200)  738 CALL(2)  746 POP_TOP
 25   self.assertEqual(reply.read(), f"{child.pid}\n".encode())
      748 LOAD_FAST_BORROW(self)  750 LOAD_ATTR(assertEqual + NULL|self)  770 LOAD_FAST_BORROW(reply)
      772 LOAD_ATTR(read + NULL|self)  792 CALL(0)  800 LOAD_FAST_BORROW(child)  802 LOAD_ATTR(pid)
      822 FORMAT_SIMPLE  824 LOAD_CONST('\n')  826 BUILD_STRING(2)  828 LOAD_ATTR(encode + NULL|self)
      848 CALL(0)  856 CALL(2)  864 POP_TOP
 23   with client.getresponse() as reply:
      866 LOAD_CONST(None)  868 LOAD_CONST(None)  870 LOAD_CONST(None)  872 CALL(3)
      880 POP_TOP
 26   client.close()
      882 LOAD_FAST_BORROW(client)  884 LOAD_ATTR(close + NULL|self)  904 CALL(0)
      912 POP_TOP  914 JUMP_BACKWARD(to 572)
 20   for _ in range(count):
      918 END_FOR  920 POP_ITER
 27   wall = time.perf_counter_ns() - start
      922 LOAD_GLOBAL(time)  932 LOAD_ATTR(perf_counter_ns)  952 PUSH_NULL  954 CALL(0)
      962 LOAD_FAST_BORROW(start)  964 BINARY_OP(-)  976 STORE_FAST(wall)
 28   print(count, wall, int(stats.read_text().split()[0]) - cpu)
      978 LOAD_GLOBAL(print + NULL)  988 LOAD_FAST_BORROW_LOAD_FAST_BORROW(count, wall)
      990 LOAD_GLOBAL(int + NULL)  1000 LOAD_FAST_BORROW(stats)  1002 LOAD_ATTR(read_text + NULL|self)
      1022 CALL(0)  1030 LOAD_ATTR(split + NULL|self)  1050 CALL(0)  1058 LOAD_SMALL_INT(0)
      1060 BINARY_OP([])  1072 CALL(1)  1080 LOAD_FAST_BORROW(cpu)  1082 BINARY_OP(-)
      1094 CALL(3)  1102 POP_TOP  1104 EXTENDED_ARG(1)  1106 JUMP_BACKWARD(to 408)
 17   for count in [100] + [500] * 9:
      1110 END_FOR  1112 POP_ITER
 30   child.terminate()
      1114 LOAD_FAST_BORROW(child)  1116 LOAD_ATTR(terminate + NULL|self)  1136 CALL(0)
      1144 POP_TOP  1146 NOP
 12   with subprocess.Popen(command, stdout=subprocess.PIPE) as child:
      1148 LOAD_CONST(None)  1150 LOAD_CONST(None)  1152 LOAD_CONST(None)  1154 CALL(3)
      1162 POP_TOP  1164 LOAD_CONST(None)  1166 RETURN_VALUE
 23   with client.getresponse() as reply:
      1168 PUSH_EXC_INFO  1170 WITH_EXCEPT_START  1172 TO_BOOL  1180 POP_JUMP_IF_TRUE(to 1188)
      1184 NOT_TAKEN  1186 RERAISE(2)
 23   with client.getresponse() as reply:
      1188 POP_TOP  1190 POP_EXCEPT  1192 POP_TOP  1194 POP_TOP  1196 POP_TOP  1198 JUMP_BACKWARD_NO_INTERRUPT(to 882)
  -   (compiler-generated)
      1200 COPY(3)  1202 POP_EXCEPT  1204 RERAISE(1)  1206 PUSH_EXC_INFO
 30   child.terminate()
      1208 LOAD_FAST(child)  1210 LOAD_ATTR(terminate + NULL|self)  1230 CALL(0)  1238 POP_TOP
      1240 RERAISE(0)
  -   (compiler-generated)
      1242 COPY(3)  1244 POP_EXCEPT  1246 RERAISE(1)
 12   with subprocess.Popen(command, stdout=subprocess.PIPE) as child:
      1248 PUSH_EXC_INFO  1250 WITH_EXCEPT_START  1252 TO_BOOL  1260 POP_JUMP_IF_TRUE(to 1268)
      1264 NOT_TAKEN  1266 RERAISE(2)
 12   with subprocess.Popen(command, stdout=subprocess.PIPE) as child:
      1268 POP_TOP  1270 POP_EXCEPT  1272 POP_TOP  1274 POP_TOP  1276 POP_TOP  1278 LOAD_CONST(None)
      1280 RETURN_VALUE
  -   (compiler-generated)
      1282 COPY(3)  1284 POP_EXCEPT  1286 RERAISE(1)
```
