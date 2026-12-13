# 033 — Elect a controller with loopback heartbeats and majority votes

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `5cec8c5`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/033-perf-elections.md`.

- `minikube_py/controlplane/controller.py` at blob `37e4b4d93aa9cce96534f351f259202014cae036`

The three-process command in the report passed ten leader replacements. Nine timed elections averaged 426 ms from SIGKILL to observing a newer decision.

Each campaign sends two datagrams per round and uses constant peer state.
Most wall time is spent waiting for a deadline since the last heartbeat.
A kill partway through that period leaves only its remainder to wait.
The measurement also includes scheduling, UDP and SQLite work and up to
roughly 10 ms between observations. There are no workers in this test.
Each old leader rejoins before the next trial. The new PID was checked
against the supervisor's own child handles.

[Step-by-step explanation](033-explain-elections.md)

### Reproduce the measurement

```sh
python3 - <<'PY'
import socket, subprocess, sys, tempfile, time
from contextlib import ExitStack, closing
from minikube_py.cli import connect
from minikube_py.controlplane.decision import initialize

with ExitStack() as stack:
    path = stack.enter_context(tempfile.TemporaryDirectory()) + "/db"
    db = stack.enter_context(closing(connect(path)))
    initialize(db)
    with ExitStack() as ports:
        sockets = [ports.enter_context(socket.socket(type=socket.SOCK_DGRAM)) for _ in range(3)]
        for s in sockets: s.bind(("127.0.0.1", 0))
        addresses = [str(s.getsockname()[1]) for s in sockets]
    children = {}
    def start(i):
        args = [sys.executable,"-m","minikube_py.controlplane.controller",path,str(i),*addresses]
        children[i] = stack.enter_context(subprocess.Popen(args))
        stack.callback(children[i].terminate)
    for i in range(3): start(i)
    def leader(previous):
        limit=time.monotonic()+4
        while time.monotonic()<limit:
            row = db.execute("SELECT term,leader,pid FROM decision").fetchone()
            if row and row[0]>previous and row[2]==children[row[1]].pid: return row
            time.sleep(.01)
        raise TimeoutError
    term,i,pid = leader(0)
    for _ in range(10):
        child=children[i]
        t=time.monotonic_ns()
        child.kill()
        child.wait()
        new=leader(term)
        assert new[1]!=i
        print(time.monotonic_ns()-t)
        start(i)
        term,i,pid=new
        time.sleep(.25)
PY
```

Batch times in nanoseconds, including one initial warm-up excluded from the calculations, were 375839291, 333933186, 334378629, 415189357, 515840832, 394821954, 435502987, 496046458, 374551519, 536184309. Each batch ran 1 operation(s).

- Mean = 3836449231 / 9 = **426272136.78 ns/op**.
- Idealized target under best observed conditions = 333933186 / 1 = 333933186.00 ns/op. Gap = 92338950.78 ns/op (27.65%).
- Practical third-fastest batch = 374551519 / 1 = 374551519.00 ns/op. Gap = 51720617.78 ns/op (13.81%).

Each percentage is (mean / target − 1) × 100. Three batches reached the practical target. The idealized estimate assumes the fastest batch could be sustained. This finite run cannot establish a physical limit.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/controlplane/controller.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import random
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(random)  8 STORE_NAME(random)
  2   import select
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(select)  16 STORE_NAME(select)
  3   import socket
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(None)  22 IMPORT_NAME(socket)  24 STORE_NAME(socket)
  4   import struct
      26 LOAD_SMALL_INT(0)  28 LOAD_CONST(None)  30 IMPORT_NAME(struct)  32 STORE_NAME(struct)
  5   import sys
      34 LOAD_SMALL_INT(0)  36 LOAD_CONST(None)  38 IMPORT_NAME(sys)  40 STORE_NAME(sys)
  6   import time
      42 LOAD_SMALL_INT(0)  44 LOAD_CONST(None)  46 IMPORT_NAME(time)  48 STORE_NAME(time)
  8   from minikube_py.cli import connect
      50 LOAD_SMALL_INT(0)  52 LOAD_CONST(('connect',))  54 IMPORT_NAME(minikube_py.cli)
      56 IMPORT_FROM(connect)  58 STORE_NAME(connect)  60 POP_TOP
  9   from minikube_py.controlplane.decision import initialize, publish
      62 LOAD_SMALL_INT(0)  64 LOAD_CONST(('initialize', 'publish'))  66 IMPORT_NAME(minikube_py.controlplane.decision)
      68 IMPORT_FROM(initialize)  70 STORE_NAME(initialize)  72 IMPORT_FROM(publish)
      74 STORE_NAME(publish)  76 POP_TOP
 10   from minikube_py.controlplane.votes import grant, latest
      78 LOAD_SMALL_INT(0)  80 LOAD_CONST(('grant', 'latest'))  82 IMPORT_NAME(minikube_py.controlplane.votes)
      84 IMPORT_FROM(grant)  86 STORE_NAME(grant)  88 IMPORT_FROM(latest)  90 STORE_NAME(latest)
      92 POP_TOP
 12   PACKET = struct.Struct("!cQQ")
      94 LOAD_NAME(struct)  96 LOAD_ATTR(Struct)  116 PUSH_NULL  118 LOAD_CONST('!cQQ')
      120 CALL(1)  128 STORE_NAME(PACKET)
 14   def run(db, sock, peers, me):
      130 LOAD_CONST(run)  132 MAKE_FUNCTION  134 STORE_NAME(run)
 46   if __name__ == "__main__":
      136 LOAD_NAME(__name__)  138 LOAD_CONST('__main__')  140 COMPARE_OP(bool(==))
      144 POP_JUMP_IF_FALSE(to 540)  148 NOT_TAKEN
 47   peers = [("127.0.0.1", int(p)) for p in sys.argv[3:]]
      150 LOAD_NAME(sys)  152 LOAD_ATTR(argv)  172 LOAD_CONST(slice(3, None, None))
      174 BINARY_OP([])  186 GET_ITER  188 LOAD_FAST_AND_CLEAR(p)  190 SWAP(2)  192 BUILD_LIST(0)
      194 SWAP(2)
 47   peers = [("127.0.0.1", int(p)) for p in sys.argv[3:]]
      196 FOR_ITER(to 226)  200 STORE_FAST(p)  202 LOAD_CONST('127.0.0.1')  204 LOAD_NAME(int)
      206 PUSH_NULL  208 LOAD_FAST_BORROW(p)  210 CALL(1)  218 BUILD_TUPLE(2)  220 LIST_APPEND(2)
      222 JUMP_BACKWARD(to 196)
 47   peers = [("127.0.0.1", int(p)) for p in sys.argv[3:]]
      226 END_FOR  228 POP_ITER  230 SWAP(2)  232 STORE_FAST(p)  234 STORE_NAME(peers)
 48   with socket.socket(type=socket.SOCK_DGRAM) as sock:
      236 LOAD_NAME(socket)  238 LOAD_ATTR(socket)  258 PUSH_NULL  260 LOAD_NAME(socket)
      262 LOAD_ATTR(SOCK_DGRAM)  282 LOAD_CONST(('type',))  284 CALL_KW(1)  292 COPY(1)
      294 LOAD_SPECIAL(__exit__)  296 SWAP(2)  298 SWAP(3)  300 LOAD_SPECIAL(__enter__)
      302 CALL(0)  310 STORE_NAME(sock)
 49   sock.bind(peers[int(sys.argv[2])])
      312 LOAD_NAME(sock)  314 LOAD_ATTR(bind + NULL|self)  334 LOAD_NAME(peers)  336 LOAD_NAME(int)
      338 PUSH_NULL  340 LOAD_NAME(sys)  342 LOAD_ATTR(argv)  362 LOAD_SMALL_INT(2)
      364 BINARY_OP([])  376 CALL(1)  384 BINARY_OP([])  396 CALL(1)  404 POP_TOP
 50   run(connect(sys.argv[1]), sock, peers, int(sys.argv[2]))
      406 LOAD_NAME(run)  408 PUSH_NULL  410 LOAD_NAME(connect)  412 PUSH_NULL  414 LOAD_NAME(sys)
      416 LOAD_ATTR(argv)  436 LOAD_SMALL_INT(1)  438 BINARY_OP([])  450 CALL(1)  458 LOAD_NAME(sock)
      460 LOAD_NAME(peers)  462 LOAD_NAME(int)  464 PUSH_NULL  466 LOAD_NAME(sys)  468 LOAD_ATTR(argv)
      488 LOAD_SMALL_INT(2)  490 BINARY_OP([])  502 CALL(1)  510 CALL(4)  518 POP_TOP
 48   with socket.socket(type=socket.SOCK_DGRAM) as sock:
      520 LOAD_CONST(None)  522 LOAD_CONST(None)  524 LOAD_CONST(None)  526 CALL(3)
      534 POP_TOP  536 LOAD_CONST(None)  538 RETURN_VALUE
 46   if __name__ == "__main__":
      540 LOAD_CONST(None)  542 RETURN_VALUE
  -   (compiler-generated)
      544 SWAP(2)  546 POP_TOP
 47   peers = [("127.0.0.1", int(p)) for p in sys.argv[3:]]
      548 SWAP(2)  550 STORE_FAST(p)  552 RERAISE(0)
 48   with socket.socket(type=socket.SOCK_DGRAM) as sock:
      554 PUSH_EXC_INFO  556 WITH_EXCEPT_START  558 TO_BOOL  566 POP_JUMP_IF_TRUE(to 574)
      570 NOT_TAKEN  572 RERAISE(2)
 48   with socket.socket(type=socket.SOCK_DGRAM) as sock:
      574 POP_TOP  576 POP_EXCEPT  578 POP_TOP  580 POP_TOP  582 POP_TOP  584 LOAD_CONST(None)
      586 RETURN_VALUE
  -   (compiler-generated)
      588 COPY(3)  590 POP_EXCEPT  592 RERAISE(1)
```

#### `run`

```text
 14   def run(db, sock, peers, me):
      0 RESUME(0)
 15   if len(set(peers)) != 3 or len(peers) != 3 or me not in range(3):
      2 LOAD_GLOBAL(len + NULL)  12 LOAD_GLOBAL(set + NULL)  22 LOAD_FAST_BORROW(peers)
      24 CALL(1)  32 CALL(1)  40 LOAD_SMALL_INT(3)  42 COMPARE_OP(bool(!=))  46 POP_JUMP_IF_TRUE(to 116)
      50 NOT_TAKEN  52 LOAD_GLOBAL(len + NULL)  62 LOAD_FAST_BORROW(peers)  64 CALL(1)
      72 LOAD_SMALL_INT(3)  74 COMPARE_OP(bool(!=))  78 POP_JUMP_IF_TRUE(to 116)  82 NOT_TAKEN
      84 LOAD_FAST_BORROW(me)  86 LOAD_GLOBAL(range + NULL)  96 LOAD_SMALL_INT(3)
      98 CALL(1)  106 CONTAINS_OP(not in)  110 POP_JUMP_IF_FALSE(to 138)  114 NOT_TAKEN
 16   raise ValueError("need three distinct controller ports and an id from 0 to 2")
      116 LOAD_GLOBAL(ValueError + NULL)  126 LOAD_CONST('need three distinct controller ports and an id from 0 to 2')
      128 CALL(1)  136 RAISE_VARARGS(1)
 17   initialize(db)
      138 LOAD_GLOBAL(initialize + NULL)  148 LOAD_FAST_BORROW(db)  150 CALL(1)  158 POP_TOP
 18   deadline = time.monotonic() + random.uniform(0.35, 0.65)
      160 LOAD_GLOBAL(time)  170 LOAD_ATTR(monotonic)  190 PUSH_NULL  192 CALL(0)  200 LOAD_GLOBAL(random)
      210 LOAD_ATTR(uniform)  230 PUSH_NULL  232 LOAD_CONST(0.35)  234 LOAD_CONST(0.65)
      236 CALL(2)  244 BINARY_OP(+)  256 STORE_FAST(deadline)
 19   term = sent = nonce = 0
      258 LOAD_SMALL_INT(0)  260 COPY(1)  262 STORE_FAST(term)  264 COPY(1)  266 STORE_FAST_STORE_FAST(sent, nonce)
 20   while True:
      268 NOP
 21   now = time.monotonic()
      270 LOAD_GLOBAL(time)  280 LOAD_ATTR(monotonic)  300 PUSH_NULL  302 CALL(0)  310 STORE_FAST(now)
 22   if now >= deadline:
      312 LOAD_FAST_BORROW_LOAD_FAST_BORROW(now, deadline)  314 COMPARE_OP(bool(>=))
      318 POP_JUMP_IF_FALSE(to 464)  322 NOT_TAKEN
 23   epoch = latest(db) + 1
      324 LOAD_GLOBAL(latest + NULL)  334 LOAD_FAST_BORROW(db)  336 CALL(1)  344 LOAD_SMALL_INT(1)
      346 BINARY_OP(+)  358 STORE_FAST(epoch)
 24   term = epoch if grant(db, me, epoch, me) else 0
      360 LOAD_GLOBAL(grant + NULL)  370 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, me)
      372 LOAD_FAST_BORROW_LOAD_FAST_BORROW(epoch, me)  374 CALL(4)  382 TO_BOOL  390 POP_JUMP_IF_FALSE(to 400)
      394 NOT_TAKEN  396 LOAD_FAST(epoch)  398 JUMP_FORWARD(to 402)
 24   term = epoch if grant(db, me, epoch, me) else 0
      400 LOAD_SMALL_INT(0)
 24   term = epoch if grant(db, me, epoch, me) else 0
      402 STORE_FAST(term)
 25   deadline = now + random.uniform(0.35, 0.65)
      404 LOAD_FAST_BORROW(now)  406 LOAD_GLOBAL(random)  416 LOAD_ATTR(uniform)  436 PUSH_NULL
      438 LOAD_CONST(0.35)  440 LOAD_CONST(0.65)  442 CALL(2)  450 BINARY_OP(+)  462 STORE_FAST(deadline)
 26   if term and now - sent >= 0.1:
      464 LOAD_FAST_BORROW(term)  466 TO_BOOL  474 POP_JUMP_IF_FALSE(to 684)  478 NOT_TAKEN
      480 LOAD_FAST_BORROW_LOAD_FAST_BORROW(now, sent)  482 BINARY_OP(-)  494 LOAD_CONST(0.1)
      496 COMPARE_OP(bool(>=))  500 POP_JUMP_IF_FALSE(to 684)  504 NOT_TAKEN
 27   sent = now
      506 LOAD_FAST(now)  508 STORE_FAST(sent)
 28   nonce = time.monotonic_ns()
      510 LOAD_GLOBAL(time)  520 LOAD_ATTR(monotonic_ns)  540 PUSH_NULL  542 CALL(0)
      550 STORE_FAST(nonce)
 29   for i, peer in enumerate(peers):
      552 LOAD_GLOBAL(enumerate + NULL)  562 LOAD_FAST_BORROW(peers)  564 CALL(1)
      572 GET_ITER
 29   for i, peer in enumerate(peers):
      574 FOR_ITER(to 680)  578 UNPACK_SEQUENCE(2)  582 STORE_FAST_STORE_FAST(i, peer)
 30   if i != me:
      584 LOAD_FAST_BORROW_LOAD_FAST_BORROW(i, me)  586 COMPARE_OP(bool(!=))  590 POP_JUMP_IF_TRUE(to 600)
      594 NOT_TAKEN  596 JUMP_BACKWARD(to 574)
 31   sock.sendto(PACKET.pack(b"?", term, nonce), peer)
      600 LOAD_FAST_BORROW(sock)  602 LOAD_ATTR(sendto + NULL|self)  622 LOAD_GLOBAL(PACKET)
      632 LOAD_ATTR(pack + NULL|self)  652 LOAD_CONST(b'?')  654 LOAD_FAST_BORROW_LOAD_FAST_BORROW(term, nonce)
      656 CALL(3)  664 LOAD_FAST_BORROW(peer)  666 CALL(2)  674 POP_TOP  676 JUMP_BACKWARD(to 574)
 29   for i, peer in enumerate(peers):
      680 END_FOR  682 POP_ITER
 32   if not select.select([sock], [], [], 0.02)[0]:
      684 LOAD_GLOBAL(select)  694 LOAD_ATTR(select)  714 PUSH_NULL  716 LOAD_FAST_BORROW(sock)
      718 BUILD_LIST(1)  720 BUILD_LIST(0)  722 BUILD_LIST(0)  724 LOAD_CONST(0.02)
      726 CALL(4)  734 LOAD_SMALL_INT(0)  736 BINARY_OP([])  748 TO_BOOL  756 POP_JUMP_IF_TRUE(to 766)
      760 NOT_TAKEN
 33   continue
      762 JUMP_BACKWARD(to 268)
 34   packet, peer = sock.recvfrom(128)
      766 LOAD_FAST_BORROW(sock)  768 LOAD_ATTR(recvfrom + NULL|self)  788 LOAD_SMALL_INT(128)
      790 CALL(1)  798 UNPACK_SEQUENCE(2)  802 STORE_FAST_STORE_FAST(packet, peer)
 35   if peer not in peers or peer == peers[me] or len(packet) != PACKET.size:
      804 LOAD_FAST_BORROW_LOAD_FAST_BORROW(peer, peers)  806 CONTAINS_OP(not in)
      810 POP_JUMP_IF_TRUE(to 902)  814 NOT_TAKEN  816 LOAD_FAST_BORROW_LOAD_FAST_BORROW(peer, peers)
      818 LOAD_FAST_BORROW(me)  820 BINARY_OP([])  832 COMPARE_OP(bool(==))  836 POP_JUMP_IF_TRUE(to 902)
      840 NOT_TAKEN  842 LOAD_GLOBAL(len + NULL)  852 LOAD_FAST_BORROW(packet)  854 CALL(1)
      862 LOAD_GLOBAL(PACKET)  872 LOAD_ATTR(size)  892 COMPARE_OP(bool(!=))  896 POP_JUMP_IF_FALSE(to 908)
      900 NOT_TAKEN
 36   continue
      902 EXTENDED_ARG(1)  904 JUMP_BACKWARD(to 268)
 37   kind, epoch, token = PACKET.unpack(packet)
      908 LOAD_GLOBAL(PACKET)  918 LOAD_ATTR(unpack + NULL|self)  938 LOAD_FAST_BORROW(packet)
      940 CALL(1)  948 UNPACK_SEQUENCE(3)  952 STORE_FAST_STORE_FAST(kind, epoch)
      954 STORE_FAST(token)
 38   if kind == b"?" and grant(db, me, epoch, peers.index(peer)):
      956 LOAD_FAST_BORROW(kind)  958 LOAD_CONST(b'?')  960 COMPARE_OP(bool(==))  964 POP_JUMP_IF_FALSE(to 1220)
      968 NOT_TAKEN  970 LOAD_GLOBAL(grant + NULL)  980 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, me)
      982 LOAD_FAST_BORROW_LOAD_FAST_BORROW(epoch, peers)  984 LOAD_ATTR(index + NULL|self)
      1004 LOAD_FAST_BORROW(peer)  1006 CALL(1)  1014 CALL(4)  1022 TO_BOOL  1030 POP_JUMP_IF_FALSE(to 1220)
      1034 NOT_TAKEN
 39   term = 0
      1036 LOAD_SMALL_INT(0)  1038 STORE_FAST(term)
 40   sock.sendto(PACKET.pack(b"!", epoch, token), peer)
      1040 LOAD_FAST_BORROW(sock)  1042 LOAD_ATTR(sendto + NULL|self)  1062 LOAD_GLOBAL(PACKET)
      1072 LOAD_ATTR(pack + NULL|self)  1092 LOAD_CONST(b'!')  1094 LOAD_FAST_BORROW_LOAD_FAST_BORROW(epoch, token)
      1096 CALL(3)  1104 LOAD_FAST_BORROW(peer)  1106 CALL(2)  1114 POP_TOP
 41   deadline = time.monotonic() + random.uniform(0.35, 0.65)
      1116 LOAD_GLOBAL(time)  1126 LOAD_ATTR(monotonic)  1146 PUSH_NULL  1148 CALL(0)
      1156 LOAD_GLOBAL(random)  1166 LOAD_ATTR(uniform)  1186 PUSH_NULL  1188 LOAD_CONST(0.35)
      1190 LOAD_CONST(0.65)  1192 CALL(2)  1200 BINARY_OP(+)  1212 STORE_FAST(deadline)
      1214 EXTENDED_ARG(1)  1216 JUMP_BACKWARD(to 268)
 42   elif kind == b"!" and term and term == epoch and token == nonce:
      1220 LOAD_FAST_BORROW(kind)  1222 LOAD_CONST(b'!')  1224 COMPARE_OP(bool(==))
      1228 POP_JUMP_IF_TRUE(to 1240)  1232 NOT_TAKEN  1234 EXTENDED_ARG(1)  1236 JUMP_BACKWARD(to 268)
 42   elif kind == b"!" and term and term == epoch and token == nonce:
      1240 LOAD_FAST_BORROW(term)  1242 TO_BOOL  1250 POP_JUMP_IF_TRUE(to 1262)  1254 NOT_TAKEN
      1256 EXTENDED_ARG(1)  1258 JUMP_BACKWARD(to 268)
 42   elif kind == b"!" and term and term == epoch and token == nonce:
      1262 LOAD_FAST_BORROW_LOAD_FAST_BORROW(term, epoch)  1264 COMPARE_OP(bool(==))
      1268 POP_JUMP_IF_TRUE(to 1280)  1272 NOT_TAKEN  1274 EXTENDED_ARG(1)  1276 JUMP_BACKWARD(to 268)
 42   elif kind == b"!" and term and term == epoch and token == nonce:
      1280 LOAD_FAST_BORROW_LOAD_FAST_BORROW(token, nonce)  1282 COMPARE_OP(bool(==))
      1286 POP_JUMP_IF_TRUE(to 1298)  1290 NOT_TAKEN  1292 EXTENDED_ARG(2)  1294 JUMP_BACKWARD(to 268)
 43   if publish(db, term, me):
      1298 LOAD_GLOBAL(publish + NULL)  1308 LOAD_FAST_BORROW_LOAD_FAST_BORROW(db, term)
      1310 LOAD_FAST_BORROW(me)  1312 CALL(3)  1320 TO_BOOL  1328 POP_JUMP_IF_TRUE(to 1340)
      1332 NOT_TAKEN  1334 EXTENDED_ARG(2)  1336 JUMP_BACKWARD(to 268)
 44   deadline = time.monotonic() + 0.5
      1340 LOAD_GLOBAL(time)  1350 LOAD_ATTR(monotonic)  1370 PUSH_NULL  1372 CALL(0)
      1380 LOAD_CONST(0.5)  1382 BINARY_OP(+)  1394 STORE_FAST(deadline)  1396 EXTENDED_ARG(2)
      1398 JUMP_BACKWARD(to 268)
```
