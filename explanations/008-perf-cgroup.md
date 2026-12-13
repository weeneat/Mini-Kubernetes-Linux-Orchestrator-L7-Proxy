# 008 — Create a bounded worker cgroup

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `e327437`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/008-perf-cgroup.md`.

- `minikube_py/isolation/cgroup.py` at blob `c251b8b4fc390e8584401c729577cf31c08c1142`

The delegated systemd run in the report passed 200 create, read-back and delete cycles. The 180 measured cycles averaged 566 µs. The sandbox rejected preparation with missing controllers.

Each iteration asks the kernel to create a cgroup, writes four settings,
opens and reads each one back, then removes the empty directory. The fixed
number of file operations gives constant work per worker. Virtual file I/O
can wait on kernel locks. We did not time those waits separately. One group
is live at a time, although kernel reclamation may lag. The user service
reported 7.5 MiB peak memory including Python. No child allocations were
attempted in this check.

[Step-by-step explanation](008-explain-cgroup.md)

### Reproduce the measurement

```sh
systemd-run --user --wait --pipe --collect --property=Delegate=yes --same-dir python3 -c 'from minikube_py.isolation.cgroup import create,delegated_root
from time import perf_counter_ns
root = delegated_root()
for _ in range(10):
    start = perf_counter_ns()
    for i in range(20):
        group = create(root, 25, 64, 16)
        group.rmdir()
    print(perf_counter_ns()-start)'
```

Batch times in nanoseconds, including one initial warm-up excluded from the calculations, were 10684649, 10478617, 11243500, 11498175, 12359474, 10959512, 11733908, 11659698, 10978815, 11014834. Each batch ran 20 operation(s).

- Mean = 101926533 / 180 = **566258.52 ns/op**.
- Idealized target under best observed conditions = 10478617 / 20 = 523930.85 ns/op. Gap = 42327.67 ns/op (8.08%).
- Practical third-fastest batch = 10978815 / 20 = 548940.75 ns/op. Gap = 17317.77 ns/op (3.15%).

Each percentage is (mean / target − 1) × 100. Three batches reached the practical target. The idealized estimate assumes the fastest batch could be sustained. This finite run cannot establish a physical limit.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/isolation/cgroup.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import os
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)
  2   from pathlib import Path
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(('Path',))  14 IMPORT_NAME(pathlib)  16 IMPORT_FROM(Path)
      18 STORE_NAME(Path)  20 POP_TOP
  4   MOUNT = Path("/sys/fs/cgroup")
      22 LOAD_NAME(Path)  24 PUSH_NULL  26 LOAD_CONST('/sys/fs/cgroup')  28 CALL(1)
      36 STORE_NAME(MOUNT)
  7   def delegated_root():
      38 LOAD_CONST(delegated_root)  40 MAKE_FUNCTION  42 STORE_NAME(delegated_root)
 23   def create(root, cpu_pct, mem_mb, pids):
      44 LOAD_CONST(create)  46 MAKE_FUNCTION  48 STORE_NAME(create)
 42   if __name__ == "__main__":
      50 LOAD_NAME(__name__)  52 LOAD_CONST('__main__')  54 COMPARE_OP(bool(==))  58 POP_JUMP_IF_FALSE(to 240)
      62 NOT_TAKEN
 43   worker = create(delegated_root(), 25, 64, 16)
      64 LOAD_NAME(create)  66 PUSH_NULL  68 LOAD_NAME(delegated_root)  70 PUSH_NULL
      72 CALL(0)  80 LOAD_SMALL_INT(25)  82 LOAD_SMALL_INT(64)  84 LOAD_SMALL_INT(16)
      86 CALL(4)  94 STORE_NAME(worker)
 44   try:
      96 NOP
 45   for key in ("cpu.max", "memory.max", "memory.swap.max", "pids.max"):
      98 LOAD_CONST(('cpu.max', 'memory.max', 'memory.swap.max', 'pids.max'))
      100 GET_ITER
 45   for key in ("cpu.max", "memory.max", "memory.swap.max", "pids.max"):
      102 FOR_ITER(to 200)  106 STORE_NAME(key)
 46   print(key, (worker / key).read_text().strip())
      108 LOAD_NAME(print)  110 PUSH_NULL  112 LOAD_NAME(key)  114 LOAD_NAME(worker)
      116 LOAD_NAME(key)  118 BINARY_OP(/)  130 LOAD_ATTR(read_text + NULL|self)  150 CALL(0)
      158 LOAD_ATTR(strip + NULL|self)  178 CALL(0)  186 CALL(2)  194 POP_TOP  196 JUMP_BACKWARD(to 102)
 45   for key in ("cpu.max", "memory.max", "memory.swap.max", "pids.max"):
      200 END_FOR  202 POP_ITER
 48   worker.rmdir()
      204 LOAD_NAME(worker)  206 LOAD_ATTR(rmdir + NULL|self)  226 CALL(0)  234 POP_TOP
      236 LOAD_CONST(None)  238 RETURN_VALUE
 42   if __name__ == "__main__":
      240 LOAD_CONST(None)  242 RETURN_VALUE
  -   (compiler-generated)
      244 PUSH_EXC_INFO
 48   worker.rmdir()
      246 LOAD_NAME(worker)  248 LOAD_ATTR(rmdir + NULL|self)  268 CALL(0)  276 POP_TOP
      278 RERAISE(0)
  -   (compiler-generated)
      280 COPY(3)  282 POP_EXCEPT  284 RERAISE(1)
```

#### `delegated_root`

```text
  7   def delegated_root():
      0 RESUME(0)
  9   path = Path("/proc/self/cgroup").read_text().split("0::", 1)[1].strip()
      2 LOAD_GLOBAL(Path + NULL)  12 LOAD_CONST('/proc/self/cgroup')  14 CALL(1)  22 LOAD_ATTR(read_text + NULL|self)
      42 CALL(0)  50 LOAD_ATTR(split + NULL|self)  70 LOAD_CONST('0::')  72 LOAD_SMALL_INT(1)
      74 CALL(2)  82 LOAD_SMALL_INT(1)  84 BINARY_OP([])  96 LOAD_ATTR(strip + NULL|self)
      116 CALL(0)  124 STORE_FAST(path)
 10   root = MOUNT / path.lstrip("/")
      126 LOAD_GLOBAL(MOUNT)  136 LOAD_FAST_BORROW(path)  138 LOAD_ATTR(lstrip + NULL|self)
      158 LOAD_CONST('/')  160 CALL(1)  168 BINARY_OP(/)  180 STORE_FAST(root)
 11   controllers = {"cpu", "memory", "pids"}
      182 BUILD_SET(0)  184 LOAD_CONST(frozenset({'pids', 'cpu', 'memory'}))  186 SET_UPDATE(1)
      188 STORE_FAST(controllers)
 12   if not controllers.issubset((root / "cgroup.controllers").read_text().split()):
      190 LOAD_FAST_BORROW(controllers)  192 LOAD_ATTR(issubset + NULL|self)  212 LOAD_FAST_BORROW(root)
      214 LOAD_CONST('cgroup.controllers')  216 BINARY_OP(/)  228 LOAD_ATTR(read_text + NULL|self)
      248 CALL(0)  256 LOAD_ATTR(split + NULL|self)  276 CALL(0)  284 CALL(1)  292 TO_BOOL
      300 POP_JUMP_IF_TRUE(to 328)  304 NOT_TAKEN
 13   raise RuntimeError("need delegated cpu, memory and pids controllers")
      306 LOAD_GLOBAL(RuntimeError + NULL)  316 LOAD_CONST('need delegated cpu, memory and pids controllers')
      318 CALL(1)  326 RAISE_VARARGS(1)
 14   if (root / "cgroup.procs").read_text().split() != [str(os.getpid())]:
      328 LOAD_FAST_BORROW(root)  330 LOAD_CONST('cgroup.procs')  332 BINARY_OP(/)
      344 LOAD_ATTR(read_text + NULL|self)  364 CALL(0)  372 LOAD_ATTR(split + NULL|self)
      392 CALL(0)  400 LOAD_GLOBAL(str + NULL)  410 LOAD_GLOBAL(os)  420 LOAD_ATTR(getpid)
      440 PUSH_NULL  442 CALL(0)  450 CALL(1)  458 BUILD_LIST(1)  460 COMPARE_OP(bool(!=))
      464 POP_JUMP_IF_FALSE(to 492)  468 NOT_TAKEN
 15   raise RuntimeError("run in a dedicated user service")
      470 LOAD_GLOBAL(RuntimeError + NULL)  480 LOAD_CONST('run in a dedicated user service')
      482 CALL(1)  490 RAISE_VARARGS(1)
 16   manager = root / "manager"
      492 LOAD_FAST_BORROW(root)  494 LOAD_CONST('manager')  496 BINARY_OP(/)  508 STORE_FAST(manager)
 17   manager.mkdir()
      510 LOAD_FAST_BORROW(manager)  512 LOAD_ATTR(mkdir + NULL|self)  532 CALL(0)
      540 POP_TOP
 18   (manager / "cgroup.procs").write_text(str(os.getpid()))
      542 LOAD_FAST_BORROW(manager)  544 LOAD_CONST('cgroup.procs')  546 BINARY_OP(/)
      558 LOAD_ATTR(write_text + NULL|self)  578 LOAD_GLOBAL(str + NULL)  588 LOAD_GLOBAL(os)
      598 LOAD_ATTR(getpid)  618 PUSH_NULL  620 CALL(0)  628 CALL(1)  636 CALL(1)  644 POP_TOP
 19   (root / "cgroup.subtree_control").write_text("+cpu +memory +pids")
      646 LOAD_FAST_BORROW(root)  648 LOAD_CONST('cgroup.subtree_control')  650 BINARY_OP(/)
      662 LOAD_ATTR(write_text + NULL|self)  682 LOAD_CONST('+cpu +memory +pids')
      684 CALL(1)  692 POP_TOP
 20   return root
      694 LOAD_FAST_BORROW(root)  696 RETURN_VALUE
```

#### `create`

```text
 23   def create(root, cpu_pct, mem_mb, pids):
      0 RESUME(0)
 24   if any(type(x) is not int or x <= 0 for x in (cpu_pct, mem_mb, pids)):
      2 LOAD_GLOBAL(any)  12 COPY(1)  14 LOAD_COMMON_CONSTANT(<built-in function any>)
      16 IS_OP(is)  18 POP_JUMP_IF_FALSE(to 82)  22 NOT_TAKEN  24 POP_TOP  26 LOAD_CONST(<genexpr>)
      28 MAKE_FUNCTION  30 LOAD_FAST_BORROW_LOAD_FAST_BORROW(cpu_pct, mem_mb)  32 LOAD_FAST_BORROW(pids)
      34 BUILD_TUPLE(3)  36 GET_ITER  38 CALL(0)
 24   if any(type(x) is not int or x <= 0 for x in (cpu_pct, mem_mb, pids)):
      46 FOR_ITER(to 74)  50 TO_BOOL  58 POP_JUMP_IF_TRUE(to 68)  62 NOT_TAKEN  64 JUMP_BACKWARD(to 46)
 24   if any(type(x) is not int or x <= 0 for x in (cpu_pct, mem_mb, pids)):
      68 POP_ITER  70 LOAD_CONST(True)  72 JUMP_FORWARD(to 112)
 24   if any(type(x) is not int or x <= 0 for x in (cpu_pct, mem_mb, pids)):
      74 END_FOR  76 POP_ITER  78 LOAD_CONST(False)  80 JUMP_FORWARD(to 112)
 24   if any(type(x) is not int or x <= 0 for x in (cpu_pct, mem_mb, pids)):
      82 PUSH_NULL  84 LOAD_CONST(<genexpr>)  86 MAKE_FUNCTION  88 LOAD_FAST_BORROW_LOAD_FAST_BORROW(cpu_pct, mem_mb)
      90 LOAD_FAST_BORROW(pids)  92 BUILD_TUPLE(3)  94 GET_ITER  96 CALL(0)  104 CALL(1)
 24   if any(type(x) is not int or x <= 0 for x in (cpu_pct, mem_mb, pids)):
      112 TO_BOOL  120 POP_JUMP_IF_FALSE(to 148)  124 NOT_TAKEN
 25   raise ValueError("limits must be positive integers")
      126 LOAD_GLOBAL(ValueError + NULL)  136 LOAD_CONST('limits must be positive integers')
      138 CALL(1)  146 RAISE_VARARGS(1)
 26   group = root / f"worker-{os.urandom(8).hex()}"
      148 LOAD_FAST_BORROW(root)  150 LOAD_CONST('worker-')  152 LOAD_GLOBAL(os)  162 LOAD_ATTR(urandom)
      182 PUSH_NULL  184 LOAD_SMALL_INT(8)  186 CALL(1)  194 LOAD_ATTR(hex + NULL|self)
      214 CALL(0)  222 FORMAT_SIMPLE  224 BUILD_STRING(2)  226 BINARY_OP(/)  238 STORE_FAST(group)
 27   group.mkdir()
      240 LOAD_FAST_BORROW(group)  242 LOAD_ATTR(mkdir + NULL|self)  262 CALL(0)  270 POP_TOP
 28   try:
      272 NOP
 29   limits = {"cpu.max": f"{cpu_pct * 1000} 100000",
      274 LOAD_CONST('cpu.max')  276 LOAD_FAST_BORROW(cpu_pct)  278 LOAD_CONST(1000)
      280 BINARY_OP(*)  292 FORMAT_SIMPLE  294 LOAD_CONST(' 100000')  296 BUILD_STRING(2)
 30   "memory.max": str(mem_mb * 1024**2),
      298 LOAD_CONST('memory.max')  300 LOAD_GLOBAL(str + NULL)  310 LOAD_FAST_BORROW(mem_mb)
      312 LOAD_CONST(1048576)  314 BINARY_OP(*)  326 CALL(1)
 31   "memory.swap.max": "0", "pids.max": str(pids)}
      334 LOAD_CONST('memory.swap.max')  336 LOAD_CONST('0')  338 LOAD_CONST('pids.max')
      340 LOAD_GLOBAL(str + NULL)  350 LOAD_FAST_BORROW(pids)  352 CALL(1)
 29   limits = {"cpu.max": f"{cpu_pct * 1000} 100000",
      360 BUILD_MAP(4)  362 STORE_FAST(limits)
 32   for name, value in limits.items():
      364 LOAD_FAST_BORROW(limits)  366 LOAD_ATTR(items + NULL|self)  386 CALL(0)
      394 GET_ITER
 32   for name, value in limits.items():
      396 FOR_ITER(to 566)  400 UNPACK_SEQUENCE(2)  404 STORE_FAST_STORE_FAST(name, value)
 33   (group / name).write_text(value)
      406 LOAD_FAST_BORROW_LOAD_FAST_BORROW(group, name)  408 BINARY_OP(/)  420 LOAD_ATTR(write_text + NULL|self)
      440 LOAD_FAST_BORROW(value)  442 CALL(1)  450 POP_TOP
 34   if (group / name).read_text().strip() != value:
      452 LOAD_FAST_BORROW_LOAD_FAST_BORROW(group, name)  454 BINARY_OP(/)  466 LOAD_ATTR(read_text + NULL|self)
      486 CALL(0)  494 LOAD_ATTR(strip + NULL|self)  514 CALL(0)  522 LOAD_FAST_BORROW(value)
      524 COMPARE_OP(bool(!=))  528 POP_JUMP_IF_TRUE(to 538)  532 NOT_TAKEN  534 JUMP_BACKWARD(to 396)
 35   raise RuntimeError(f"unexpected {name}")
      538 LOAD_GLOBAL(RuntimeError + NULL)  548 LOAD_CONST('unexpected ')  550 LOAD_FAST_BORROW(name)
      552 FORMAT_SIMPLE  554 BUILD_STRING(2)  556 CALL(1)  564 RAISE_VARARGS(1)
 32   for name, value in limits.items():
      566 END_FOR  568 POP_ITER
 36   return group
      570 LOAD_FAST_BORROW(group)  572 RETURN_VALUE
  -   (compiler-generated)
      574 PUSH_EXC_INFO
 37   except BaseException:
      576 LOAD_GLOBAL(BaseException)  586 CHECK_EXC_MATCH  588 POP_JUMP_IF_FALSE(to 630)
      592 NOT_TAKEN  594 POP_TOP
 38   group.rmdir()
      596 LOAD_FAST(group)  598 LOAD_ATTR(rmdir + NULL|self)  618 CALL(0)  626 POP_TOP
 39   raise
      628 RAISE_VARARGS(0)
 37   except BaseException:
      630 RERAISE(0)
  -   (compiler-generated)
      632 COPY(3)  634 POP_EXCEPT  636 RERAISE(1)
```

#### `create.<locals>.<genexpr>`

```text
 24   if any(type(x) is not int or x <= 0 for x in (cpu_pct, mem_mb, pids)):
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 24   if any(type(x) is not int or x <= 0 for x in (cpu_pct, mem_mb, pids)):
      8 FOR_ITER(to 82)  12 STORE_FAST(x)  14 LOAD_GLOBAL(type + NULL)  24 LOAD_FAST_BORROW(x)
      26 CALL(1)  34 LOAD_GLOBAL(int)  44 IS_OP(is not)  46 COPY(1)  48 TO_BOOL  56 POP_JUMP_IF_TRUE(to 72)
      60 NOT_TAKEN  62 POP_TOP  64 LOAD_FAST_BORROW(x)  66 LOAD_SMALL_INT(0)  68 COMPARE_OP(<=)
 24   if any(type(x) is not int or x <= 0 for x in (cpu_pct, mem_mb, pids)):
      72 YIELD_VALUE(0)  74 RESUME(5)  76 POP_TOP  78 JUMP_BACKWARD(to 8)
 24   if any(type(x) is not int or x <= 0 for x in (cpu_pct, mem_mb, pids)):
      82 END_FOR  84 POP_ITER  86 LOAD_CONST(None)  88 RETURN_VALUE
  -   (compiler-generated)
      90 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  92 RERAISE(1)
```
