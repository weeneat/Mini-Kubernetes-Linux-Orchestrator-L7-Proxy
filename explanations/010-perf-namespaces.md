# 010 — Check rootless namespace prerequisites

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `079683a`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/010-perf-namespaces.md`.

- `minikube_py/isolation/namespaces.py` at blob `f046124e650f53672629f78ced43b950ecaa94d4`

`python3 -m minikube_py.isolation.namespaces` returned exit 1 on this host with EACCES on /proc/self/setgroups. A mock checked mapping order. Reading the four existing IDs averaged 8.41 µs. Successful isolation remains unverified.

The benchmark covers only four readlink calls and a fixed-size dictionary
per snapshot. Waiting in procfs and Python string allocations are included.
No successful namespace creation timings or gaps can be inferred from a
denied operation. A mock checked NEWUSER first, then deny, uid_map and gid_map,
then NEWIPC | NEWUTS | NEWPID. Kernel acceptance still requires a compatible
unprivileged host. This probe does not attach namespaces to managed workers.

[Step-by-step explanation](010-explain-namespaces.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 10,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 10000 -s 'from minikube_py.isolation.namespaces import identities' 'identities()'
```

Batch times in ns were 77774759, 80155064, 77369437, 76325861, 85311701, 86450728, 112503493, 82949488, 78259127.

- Mean = 757,099,658 / 90,000 = **8,412.22 ns/op**.
- Idealized local target = fastest batch / 10,000 = **7,632.59 ns/op**.
  Gap = 779.63 ns/op or 10.21%.
- Practical target = third fastest batch / 10,000 = **7,777.48 ns/op**.
  Gap = 634.74 ns/op or 8.16%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/isolation/namespaces.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import ctypes
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(ctypes)  8 STORE_NAME(ctypes)
  2   import os
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(None)  14 IMPORT_NAME(os)  16 STORE_NAME(os)
  3   from pathlib import Path
      18 LOAD_SMALL_INT(0)  20 LOAD_CONST(('Path',))  22 IMPORT_NAME(pathlib)  24 IMPORT_FROM(Path)
      26 STORE_NAME(Path)  28 POP_TOP
  5   NEWUSER = 0x10000000
      30 LOAD_CONST(268435456)  32 STORE_NAME(NEWUSER)
  6   NEWPID = 0x20000000
      34 LOAD_CONST(536870912)  36 STORE_NAME(NEWPID)
  7   NEWIPC = 0x08000000
      38 LOAD_CONST(134217728)  40 STORE_NAME(NEWIPC)
  8   NEWUTS = 0x04000000
      42 LOAD_CONST(67108864)  44 STORE_NAME(NEWUTS)
  9   LIBC = ctypes.CDLL(None, use_errno=True)
      46 LOAD_NAME(ctypes)  48 LOAD_ATTR(CDLL)  68 PUSH_NULL  70 LOAD_CONST(None)  72 LOAD_CONST(True)
      74 LOAD_CONST(('use_errno',))  76 CALL_KW(2)  84 STORE_NAME(LIBC)
 12   def unshare(flags):
      86 LOAD_CONST(unshare)  88 MAKE_FUNCTION  90 STORE_NAME(unshare)
 18   def enter():
      92 LOAD_CONST(enter)  94 MAKE_FUNCTION  96 STORE_NAME(enter)
 28   def identities():
      98 LOAD_CONST(identities)  100 MAKE_FUNCTION  102 STORE_NAME(identities)
 33   def probe():
      104 LOAD_CONST(probe)  106 MAKE_FUNCTION  108 STORE_NAME(probe)
 45   if __name__ == "__main__":
      110 LOAD_NAME(__name__)  112 LOAD_CONST('__main__')  114 COMPARE_OP(bool(==))
      118 POP_JUMP_IF_FALSE(to 152)  122 NOT_TAKEN
 46   try:
      124 NOP
 47   raise SystemExit(probe())
      126 LOAD_NAME(SystemExit)  128 PUSH_NULL  130 LOAD_NAME(probe)  132 PUSH_NULL
      134 CALL(0)  142 CALL(1)  150 RAISE_VARARGS(1)
 45   if __name__ == "__main__":
      152 LOAD_CONST(None)  154 RETURN_VALUE
  -   (compiler-generated)
      156 PUSH_EXC_INFO
 48   except PermissionError as error:
      158 LOAD_NAME(PermissionError)  160 CHECK_EXC_MATCH  162 POP_JUMP_IF_FALSE(to 200)
      166 NOT_TAKEN  168 STORE_NAME(error)
 49   raise SystemExit(f"Rootless namespaces denied by host policy: {error}")
      170 LOAD_NAME(SystemExit)  172 PUSH_NULL  174 LOAD_CONST('Rootless namespaces denied by host policy: ')
      176 LOAD_NAME(error)  178 FORMAT_SIMPLE  180 BUILD_STRING(2)  182 CALL(1)  190 RAISE_VARARGS(1)
  -   (compiler-generated)
      192 LOAD_CONST(None)  194 STORE_NAME(error)  196 DELETE_NAME(error)  198 RERAISE(1)
 48   except PermissionError as error:
      200 RERAISE(0)
  -   (compiler-generated)
      202 COPY(3)  204 POP_EXCEPT  206 RERAISE(1)
```

#### `unshare`

```text
 12   def unshare(flags):
      0 RESUME(0)
 13   if LIBC.unshare(flags) == -1:
      2 LOAD_GLOBAL(LIBC)  12 LOAD_ATTR(unshare + NULL|self)  32 LOAD_FAST_BORROW(flags)
      34 CALL(1)  42 LOAD_CONST(-1)  44 COMPARE_OP(bool(==))  48 POP_JUMP_IF_FALSE(to 162)
      52 NOT_TAKEN
 14   error = ctypes.get_errno()
      54 LOAD_GLOBAL(ctypes)  64 LOAD_ATTR(get_errno)  84 PUSH_NULL  86 CALL(0)  94 STORE_FAST(error)
 15   raise OSError(error, os.strerror(error), "unshare")
      96 LOAD_GLOBAL(OSError + NULL)  106 LOAD_FAST_BORROW(error)  108 LOAD_GLOBAL(os)
      118 LOAD_ATTR(strerror)  138 PUSH_NULL  140 LOAD_FAST_BORROW(error)  142 CALL(1)
      150 LOAD_CONST('unshare')  152 CALL(3)  160 RAISE_VARARGS(1)
 13   if LIBC.unshare(flags) == -1:
      162 LOAD_CONST(None)  164 RETURN_VALUE
```

#### `enter`

```text
 18   def enter():
      0 RESUME(0)
 20   uid, gid = os.getuid(), os.getgid()
      2 LOAD_GLOBAL(os)  12 LOAD_ATTR(getuid)  32 PUSH_NULL  34 CALL(0)  42 LOAD_GLOBAL(os)
      52 LOAD_ATTR(getgid)  72 PUSH_NULL  74 CALL(0)  82 STORE_FAST_STORE_FAST(gid, uid)
 21   unshare(NEWUSER)
      84 LOAD_GLOBAL(unshare + NULL)  94 LOAD_GLOBAL(NEWUSER)  104 CALL(1)  112 POP_TOP
 22   Path("/proc/self/setgroups").write_text("deny")
      114 LOAD_GLOBAL(Path + NULL)  124 LOAD_CONST('/proc/self/setgroups')  126 CALL(1)
      134 LOAD_ATTR(write_text + NULL|self)  154 LOAD_CONST('deny')  156 CALL(1)  164 POP_TOP
 23   Path("/proc/self/uid_map").write_text(f"0 {uid} 1\n")
      166 LOAD_GLOBAL(Path + NULL)  176 LOAD_CONST('/proc/self/uid_map')  178 CALL(1)
      186 LOAD_ATTR(write_text + NULL|self)  206 LOAD_CONST('0 ')  208 LOAD_FAST_BORROW(uid)
      210 FORMAT_SIMPLE  212 LOAD_CONST(' 1\n')  214 BUILD_STRING(3)  216 CALL(1)  224 POP_TOP
 24   Path("/proc/self/gid_map").write_text(f"0 {gid} 1\n")
      226 LOAD_GLOBAL(Path + NULL)  236 LOAD_CONST('/proc/self/gid_map')  238 CALL(1)
      246 LOAD_ATTR(write_text + NULL|self)  266 LOAD_CONST('0 ')  268 LOAD_FAST_BORROW(gid)
      270 FORMAT_SIMPLE  272 LOAD_CONST(' 1\n')  274 BUILD_STRING(3)  276 CALL(1)  284 POP_TOP
 25   unshare(NEWIPC | NEWUTS | NEWPID)
      286 LOAD_GLOBAL(unshare + NULL)  296 LOAD_GLOBAL(NEWIPC)  306 LOAD_GLOBAL(NEWUTS)
      316 BINARY_OP(|)  328 LOAD_GLOBAL(NEWPID)  338 BINARY_OP(|)  350 CALL(1)  358 POP_TOP
      360 LOAD_CONST(None)  362 RETURN_VALUE
```

#### `identities`

```text
 28   def identities():
      0 RESUME(0)
 30   for name in ("user", "ipc", "uts", "pid")}
      2 LOAD_CONST(('user', 'ipc', 'uts', 'pid'))  4 GET_ITER
 29   return {name: os.readlink(f"/proc/self/ns/{name}")
      6 LOAD_FAST_AND_CLEAR(name)  8 SWAP(2)  10 BUILD_MAP(0)  12 SWAP(2)
 30   for name in ("user", "ipc", "uts", "pid")}
      14 FOR_ITER(to 76)  18 STORE_FAST(name)
 29   return {name: os.readlink(f"/proc/self/ns/{name}")
      20 LOAD_FAST_BORROW(name)  22 LOAD_GLOBAL(os)  32 LOAD_ATTR(readlink)  52 PUSH_NULL
      54 LOAD_CONST('/proc/self/ns/')  56 LOAD_FAST_BORROW(name)  58 FORMAT_SIMPLE
      60 BUILD_STRING(2)  62 CALL(1)  70 MAP_ADD(2)  72 JUMP_BACKWARD(to 14)
 30   for name in ("user", "ipc", "uts", "pid")}
      76 END_FOR  78 POP_ITER
 29   return {name: os.readlink(f"/proc/self/ns/{name}")
      80 SWAP(2)  82 STORE_FAST(name)  84 RETURN_VALUE
  -   (compiler-generated)
      86 SWAP(2)  88 POP_TOP
 29   return {name: os.readlink(f"/proc/self/ns/{name}")
      90 SWAP(2)  92 STORE_FAST(name)  94 RERAISE(0)
```

#### `probe`

```text
  -   (compiler-generated)
      0 MAKE_CELL(after)  2 MAKE_CELL(before)
 33   def probe():
      4 RESUME(0)
 34   before = identities()
      6 LOAD_GLOBAL(identities + NULL)  16 CALL(0)  24 STORE_DEREF(before)
 35   enter()
      26 LOAD_GLOBAL(enter + NULL)  36 CALL(0)  44 POP_TOP
 36   pid = os.fork()
      46 LOAD_GLOBAL(os)  56 LOAD_ATTR(fork)  76 PUSH_NULL  78 CALL(0)  86 STORE_FAST(pid)
 37   if pid == 0:
      88 LOAD_FAST_BORROW(pid)  90 LOAD_SMALL_INT(0)  92 COMPARE_OP(bool(==))  96 POP_JUMP_IF_FALSE(to 426)
      100 NOT_TAKEN
 38   after = identities()
      102 LOAD_GLOBAL(identities + NULL)  112 CALL(0)  120 STORE_DEREF(after)
 39   print(before, after, os.getpid(), flush=True)
      122 LOAD_GLOBAL(print + NULL)  132 LOAD_DEREF(before)  134 LOAD_DEREF(after)
      136 LOAD_GLOBAL(os)  146 LOAD_ATTR(getpid)  166 PUSH_NULL  168 CALL(0)  176 LOAD_CONST(True)
      178 LOAD_CONST(('flush',))  180 CALL_KW(4)  188 POP_TOP
 40   changed = all(before[key] != after[key] for key in before)
      190 LOAD_GLOBAL(all)  200 COPY(1)  202 LOAD_COMMON_CONSTANT(<built-in function all>)
      204 IS_OP(is)  206 POP_JUMP_IF_FALSE(to 274)  210 NOT_TAKEN  212 POP_TOP  214 LOAD_FAST_BORROW(after)
      216 LOAD_FAST_BORROW(before)  218 BUILD_TUPLE(2)  220 LOAD_CONST(<genexpr>)
      222 MAKE_FUNCTION  224 SET_FUNCTION_ATTRIBUTE(closure)  226 LOAD_DEREF(before)
      228 GET_ITER  230 CALL(0)
 40   changed = all(before[key] != after[key] for key in before)
      238 FOR_ITER(to 266)  242 TO_BOOL  250 POP_JUMP_IF_FALSE(to 260)  254 NOT_TAKEN
      256 JUMP_BACKWARD(to 238)
 40   changed = all(before[key] != after[key] for key in before)
      260 POP_ITER  262 LOAD_CONST(False)  264 JUMP_FORWARD(to 308)
 40   changed = all(before[key] != after[key] for key in before)
      266 END_FOR  268 POP_ITER  270 LOAD_CONST(True)  272 JUMP_FORWARD(to 308)
 40   changed = all(before[key] != after[key] for key in before)
      274 PUSH_NULL  276 LOAD_FAST_BORROW(after)  278 LOAD_FAST_BORROW(before)  280 BUILD_TUPLE(2)
      282 LOAD_CONST(<genexpr>)  284 MAKE_FUNCTION  286 SET_FUNCTION_ATTRIBUTE(closure)
      288 LOAD_DEREF(before)  290 GET_ITER  292 CALL(0)  300 CALL(1)
 40   changed = all(before[key] != after[key] for key in before)
      308 STORE_FAST(changed)
 41   os._exit(0 if changed and os.getpid() == 1 else 1)
      310 LOAD_GLOBAL(os)  320 LOAD_ATTR(_exit)  340 PUSH_NULL  342 LOAD_FAST_BORROW(changed)
      344 TO_BOOL  352 POP_JUMP_IF_FALSE(to 414)  356 NOT_TAKEN  358 LOAD_GLOBAL(os)
      368 LOAD_ATTR(getpid)  388 PUSH_NULL  390 CALL(0)  398 LOAD_SMALL_INT(1)  400 COMPARE_OP(bool(==))
      404 POP_JUMP_IF_FALSE(to 414)  408 NOT_TAKEN  410 LOAD_SMALL_INT(0)  412 JUMP_FORWARD(to 416)
 41   os._exit(0 if changed and os.getpid() == 1 else 1)
      414 LOAD_SMALL_INT(1)
 41   os._exit(0 if changed and os.getpid() == 1 else 1)
      416 CALL(1)  424 POP_TOP
 42   return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
      426 LOAD_GLOBAL(os)  436 LOAD_ATTR(waitstatus_to_exitcode)  456 PUSH_NULL  458 LOAD_GLOBAL(os)
      468 LOAD_ATTR(waitpid)  488 PUSH_NULL  490 LOAD_FAST_BORROW(pid)  492 LOAD_SMALL_INT(0)
      494 CALL(2)  502 LOAD_SMALL_INT(1)  504 BINARY_OP([])  516 CALL(1)  524 RETURN_VALUE
```

#### `probe.<locals>.<genexpr>`

```text
  -   (compiler-generated)
      0 COPY_FREE_VARS(2)
 40   changed = all(before[key] != after[key] for key in before)
      2 RETURN_GENERATOR  4 POP_TOP  6 RESUME(0)  8 LOAD_FAST(.0)
 40   changed = all(before[key] != after[key] for key in before)
      10 FOR_ITER(to 62)  14 STORE_FAST(key)  16 LOAD_DEREF(before)  18 LOAD_FAST_BORROW(key)
      20 BINARY_OP([])  32 LOAD_DEREF(after)  34 LOAD_FAST_BORROW(key)  36 BINARY_OP([])
      48 COMPARE_OP(!=)  52 YIELD_VALUE(0)  54 RESUME(5)  56 POP_TOP  58 JUMP_BACKWARD(to 10)
 40   changed = all(before[key] != after[key] for key in before)
      62 END_FOR  64 POP_ITER  66 LOAD_CONST(None)  68 RETURN_VALUE
  -   (compiler-generated)
      70 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  72 RERAISE(1)
```
