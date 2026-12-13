# 047 — Reproduce namespace verification in a disposable Linux guest

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `8bd1150`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/047-perf-guest.md`.

- `tools/namespace_vm.py` at blob `77e277972f322c0c93d14c6793be35df2ff3d5bb`

`python3 tools/namespace_vm.py "$KERNEL"` passed in four fresh VMs. Three timed invocations averaged 27.430 s including boot and cleanup. The exit check rejected five synthetic failure cases.

Only `tools/namespace_vm.py` changes executable code. The serving path is
unchanged. The guest uses QEMU 10.2.1 with TCG, two virtual CPUs and
512 MiB. The kernel was extracted from Ubuntu's matching
`linux-image-7.0.0-48-generic` package (version `7.0.0-48.48`, amd64,
package SHA-256 `2dbea377706d1344c0bd9e98d094356e9698311bdc4d7b0aa457b42417e7d109`).
The guest printed Linux 7.0.0-48-generic, Python 3.14.4, UID 1000 and GID
1000. The host's own user mapping policy remained in effect.

The measured unit is one complete invocation from the host. It includes
a new interpreter, dependency discovery, copying, archive creation, boot,
the test from [046](046-perf-namespace-worker.md), poweroff and temporary
file cleanup. It excludes acquiring the kernel. QEMU's emulated guest
clock and the host clock are distinct. No subtraction of one from the
other is used to estimate boot overhead.

**Inferred costs.** With B bytes copied and N names, copying and
archiving require O(B + N) work for bounded path lengths. `find` and
`cpio` walk the tree separately. The host keeps the filename list and
serial output in memory while the staged tree and archive consume
temporary storage proportional to B. The configured 512 MiB describes
guest memory. No peak host RSS was collected. The host Python process
mostly waits on subprocess pipes and process exits. QEMU translates
guest instructions in software. Timings include any scheduling delays.

**Failure checks.** Evaluating the final exit expression against captured
format examples accepted a successful transcript and rejected all five
negative inputs below. These are synthetic checks of the parser.

- A skipped test with `OK (skipped=1)` and status zero
- A failure with `FAILED` and status one
- An empty suite with `Ran 0 tests` and status zero
- A passing test with no guest status
- A kernel panic with no test output

[Step-by-step explanation](047-explain-guest.md)

### Reproduce this measurement

Set `KERNEL` as in the [README](../README.md#reproduce-the-namespace-check-in-a-guest). The four runs with the final, color-free exit check all passed. Two earlier development runs with a different parser were excluded.

```sh
python3 - "$KERNEL" <<'PY'
import subprocess, sys, time
for i in range(4):
    start = time.perf_counter_ns()
    subprocess.run([sys.executable, "tools/namespace_vm.py", sys.argv[1]], check=True)
    print("HOST_CYCLE", i, time.perf_counter_ns() - start, flush=True)
PY
```

Host times in nanoseconds, in order, were 27936613816, 27095529945, 26333569169, 28859990994.
The first invocation warmed the filesystem cache and is excluded.

- Mean = 82289090108 / (3 × 10⁹) = **27.4297 s**.
- Idealized time = 26333569169 / 10⁹ = **26.3336 s**. The mean was 1.0961 s (4.16%) slower.
- Practical time = 27095529945 / 10⁹ = **27.0955 s**. The mean was 0.3342 s (1.23%) slower.

The optimistic estimate assumes the fastest measured boot and test cycle
can be repeated every time. The practical estimate uses the sample median
for a typical local run. Each gap is mean minus target and each percentage
is (mean / target − 1) × 100. These short runs provide local reference
times. They cannot establish a hardware minimum or a reliable tail latency.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `tools/namespace_vm.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   """Run the optional namespace test in a disposable x86-64 Linux guest."""
      2 LOAD_CONST('Run the optional namespace test in a disposable x86-64 Linux guest.')
      4 STORE_NAME(__doc__)
  2   import os
      6 LOAD_SMALL_INT(0)  8 LOAD_CONST(None)  10 IMPORT_NAME(os)  12 STORE_NAME(os)
  3   import re
      14 LOAD_SMALL_INT(0)  16 LOAD_CONST(None)  18 IMPORT_NAME(re)  20 STORE_NAME(re)
  4   import subprocess
      22 LOAD_SMALL_INT(0)  24 LOAD_CONST(None)  26 IMPORT_NAME(subprocess)  28 STORE_NAME(subprocess)
  5   import sys
      30 LOAD_SMALL_INT(0)  32 LOAD_CONST(None)  34 IMPORT_NAME(sys)  36 STORE_NAME(sys)
  6   from pathlib import Path
      38 LOAD_SMALL_INT(0)  40 LOAD_CONST(('Path',))  42 IMPORT_NAME(pathlib)  44 IMPORT_FROM(Path)
      46 STORE_NAME(Path)  48 POP_TOP
  7   from tempfile import TemporaryDirectory
      50 LOAD_SMALL_INT(0)  52 LOAD_CONST(('TemporaryDirectory',))  54 IMPORT_NAME(tempfile)
      56 IMPORT_FROM(TemporaryDirectory)  58 STORE_NAME(TemporaryDirectory)  60 POP_TOP
  8   INIT = """#!/bin/sh
      62 LOAD_CONST('#!/bin/sh\nexport PATH=/bin:/usr/bin PYTHONDONTWRITEBYTECODE=1 NO_COLOR=1\nbusybox mount -t proc proc /proc || exit 1\nbusybox mount -t devtmpfs devtmpfs /dev || exit 1\nbusybox ip link set lo up || exit 1\ncd /work || exit 1\npython3 -I -S -c \'\nimport os, sys\nos.setgroups([])\nos.setgid(1000)\nos.setuid(1000)\nprint(os.uname().release, sys.version.split()[0], os.getuid(), os.getgid(), flush=True)\nos.execl(sys.executable, "python3", "-m", "unittest", "-v", "minikube_py.isolation.check_namespaces")\n\'\necho "GUEST EXIT $?"\nbusybox poweroff -f\n')
      64 STORE_NAME(INIT)
 25   if __name__ == "__main__":
      66 LOAD_NAME(__name__)  68 LOAD_CONST('__main__')  70 COMPARE_OP(bool(==))  74 EXTENDED_ARG(2)
      76 POP_JUMP_IF_FALSE(to 1488)  80 NOT_TAKEN
 26   with TemporaryDirectory() as tmp:
      82 LOAD_NAME(TemporaryDirectory)  84 PUSH_NULL  86 CALL(0)  94 COPY(1)  96 LOAD_SPECIAL(__exit__)
      98 SWAP(2)  100 SWAP(3)  102 LOAD_SPECIAL(__enter__)  104 CALL(0)  112 STORE_NAME(tmp)
 27   os.umask(0o022)
      114 LOAD_NAME(os)  116 LOAD_ATTR(umask)  136 PUSH_NULL  138 LOAD_SMALL_INT(18)
      140 CALL(1)  148 POP_TOP
 28   kernel = Path(sys.argv[1]).resolve(strict=True)
      150 LOAD_NAME(Path)  152 PUSH_NULL  154 LOAD_NAME(sys)  156 LOAD_ATTR(argv)  176 LOAD_SMALL_INT(1)
      178 BINARY_OP([])  190 CALL(1)  198 LOAD_ATTR(resolve + NULL|self)  218 LOAD_CONST(True)
      220 LOAD_CONST(('strict',))  222 CALL_KW(1)  230 STORE_NAME(kernel)
 29   root, image = Path(tmp) / "root", Path(tmp) / "initrd"
      232 LOAD_NAME(Path)  234 PUSH_NULL  236 LOAD_NAME(tmp)  238 CALL(1)  246 LOAD_CONST('root')
      248 BINARY_OP(/)  260 LOAD_NAME(Path)  262 PUSH_NULL  264 LOAD_NAME(tmp)  266 CALL(1)
      274 LOAD_CONST('initrd')  276 BINARY_OP(/)  288 SWAP(2)  290 STORE_NAME(root)
      292 STORE_NAME(image)
 30   for name in ("bin", "dev", "proc", "etc", "work"):
      294 LOAD_CONST(('bin', 'dev', 'proc', 'etc', 'work'))  296 GET_ITER
 30   for name in ("bin", "dev", "proc", "etc", "work"):
      298 FOR_ITER(to 358)  302 STORE_NAME(name)
 31   (root / name).mkdir(parents=True)
      304 LOAD_NAME(root)  306 LOAD_NAME(name)  308 BINARY_OP(/)  320 LOAD_ATTR(mkdir + NULL|self)
      340 LOAD_CONST(True)  342 LOAD_CONST(('parents',))  344 CALL_KW(1)  352 POP_TOP
      354 JUMP_BACKWARD(to 298)
 30   for name in ("bin", "dev", "proc", "etc", "work"):
      358 END_FOR  360 POP_ITER
 32   (root / "init").write_text(INIT)
      362 LOAD_NAME(root)  364 LOAD_CONST('init')  366 BINARY_OP(/)  378 LOAD_ATTR(write_text + NULL|self)
      398 LOAD_NAME(INIT)  400 CALL(1)  408 POP_TOP
 33   (root / "init").chmod(0o755)
      410 LOAD_NAME(root)  412 LOAD_CONST('init')  414 BINARY_OP(/)  426 LOAD_ATTR(chmod + NULL|self)
      446 LOAD_CONST(493)  448 CALL(1)  456 POP_TOP
 34   (root / "bin/sh").symlink_to("busybox")
      458 LOAD_NAME(root)  460 LOAD_CONST('bin/sh')  462 BINARY_OP(/)  474 LOAD_ATTR(symlink_to + NULL|self)
      494 LOAD_CONST('busybox')  496 CALL(1)  504 POP_TOP
 35   (root / "etc/hosts").write_text("127.0.0.1 localhost\n")
      506 LOAD_NAME(root)  508 LOAD_CONST('etc/hosts')  510 BINARY_OP(/)  522 LOAD_ATTR(write_text + NULL|self)
      542 LOAD_CONST('127.0.0.1 localhost\n')  544 CALL(1)  552 POP_TOP
 36   lib = Path("/usr/lib") / Path("/usr/bin/python3").resolve().name
      554 LOAD_NAME(Path)  556 PUSH_NULL  558 LOAD_CONST('/usr/lib')  560 CALL(1)  568 LOAD_NAME(Path)
      570 PUSH_NULL  572 LOAD_CONST('/usr/bin/python3')  574 CALL(1)  582 LOAD_ATTR(resolve + NULL|self)
      602 CALL(0)  610 LOAD_ATTR(name)  630 BINARY_OP(/)  642 STORE_NAME(lib)
 37   deps = subprocess.check_output(["ldd", "/usr/bin/python3", *lib.glob("lib-dynload/*.so")], text=True)
      644 LOAD_NAME(subprocess)  646 LOAD_ATTR(check_output)  666 PUSH_NULL  668 LOAD_CONST('ldd')
      670 LOAD_CONST('/usr/bin/python3')  672 BUILD_LIST(2)  674 LOAD_NAME(lib)  676 LOAD_ATTR(glob + NULL|self)
      696 LOAD_CONST('lib-dynload/*.so')  698 CALL(1)  706 LIST_EXTEND(1)  708 LOAD_CONST(True)
      710 LOAD_CONST(('text',))  712 CALL_KW(2)  720 STORE_NAME(deps)
 38   libs = set(re.findall(r"\s(/\S+) \(0x", deps))
      722 LOAD_NAME(set)  724 PUSH_NULL  726 LOAD_NAME(re)  728 LOAD_ATTR(findall)  748 PUSH_NULL
      750 LOAD_CONST('\\s(/\\S+) \\(0x')  752 LOAD_NAME(deps)  754 CALL(2)  762 CALL(1)
      770 STORE_NAME(libs)
 39   subprocess.run(["cp", "-Hr", "--parents", "/bin/busybox", "/usr/bin/python3", lib, *libs, root], check=True)
      772 LOAD_NAME(subprocess)  774 LOAD_ATTR(run)  794 PUSH_NULL  796 LOAD_CONST('cp')
      798 LOAD_CONST('-Hr')  800 LOAD_CONST('--parents')  802 LOAD_CONST('/bin/busybox')
      804 LOAD_CONST('/usr/bin/python3')  806 LOAD_NAME(lib)  808 BUILD_LIST(6)  810 LOAD_NAME(libs)
      812 LIST_EXTEND(1)  814 LOAD_NAME(root)  816 LIST_APPEND(1)  818 LOAD_CONST(True)
      820 LOAD_CONST(('check',))  822 CALL_KW(2)  830 POP_TOP
 40   files = ["demo_svc/worker", "isolation/launch", "isolation/namespaces", "isolation/check_namespaces"]
      832 BUILD_LIST(0)  834 LOAD_CONST(('demo_svc/worker', 'isolation/launch', 'isolation/namespaces', 'isolation/check_namespaces'))
      836 LIST_EXTEND(1)  838 STORE_NAME(files)
 41   subprocess.run(["cp", "--parents", *(f"minikube_py/{f}.py" for f in files), root / "work"], check=True)
      840 LOAD_NAME(subprocess)  842 LOAD_ATTR(run)  862 PUSH_NULL  864 LOAD_CONST('cp')
      866 LOAD_CONST('--parents')  868 BUILD_LIST(2)  870 LOAD_CONST(<genexpr>)  872 MAKE_FUNCTION
      874 LOAD_NAME(files)  876 GET_ITER  878 CALL(0)  886 LIST_EXTEND(1)  888 LOAD_NAME(root)
      890 LOAD_CONST('work')  892 BINARY_OP(/)  904 LIST_APPEND(1)  906 LOAD_CONST(True)
      908 LOAD_CONST(('check',))  910 CALL_KW(2)  918 POP_TOP
 42   names = subprocess.check_output(["find", ".", "-print0"], cwd=root)
      920 LOAD_NAME(subprocess)  922 LOAD_ATTR(check_output)  942 PUSH_NULL  944 BUILD_LIST(0)
      946 LOAD_CONST(('find', '.', '-print0'))  948 LIST_EXTEND(1)  950 LOAD_NAME(root)
      952 LOAD_CONST(('cwd',))  954 CALL_KW(2)  962 STORE_NAME(names)
 43   with image.open("wb") as out:
      964 LOAD_NAME(image)  966 LOAD_ATTR(open + NULL|self)  986 LOAD_CONST('wb')
      988 CALL(1)  996 COPY(1)  998 LOAD_SPECIAL(__exit__)  1000 SWAP(2)  1002 SWAP(3)
      1004 LOAD_SPECIAL(__enter__)  1006 CALL(0)  1014 STORE_NAME(out)
 44   subprocess.run(["cpio", "-o0", "-Hnewc", "--owner=0:0", "--quiet"], cwd=root, input=names, stdout=out, check=True)
      1016 LOAD_NAME(subprocess)  1018 LOAD_ATTR(run)  1038 PUSH_NULL  1040 BUILD_LIST(0)
      1042 LOAD_CONST(('cpio', '-o0', '-Hnewc', '--owner=0:0', '--quiet'))  1044 LIST_EXTEND(1)
      1046 LOAD_NAME(root)  1048 LOAD_NAME(names)  1050 LOAD_NAME(out)  1052 LOAD_CONST(True)
      1054 LOAD_CONST(('cwd', 'input', 'stdout', 'check'))  1056 CALL_KW(5)  1064 POP_TOP
 43   with image.open("wb") as out:
      1066 LOAD_CONST(None)  1068 LOAD_CONST(None)  1070 LOAD_CONST(None)  1072 CALL(3)
      1080 POP_TOP
 45   cmd = "qemu-system-x86_64 -nodefaults -nographic -serial stdio -monitor none -no-reboot -nic none".split()
      1082 LOAD_CONST('qemu-system-x86_64 -nodefaults -nographic -serial stdio -monitor none -no-reboot -nic none')
      1084 LOAD_ATTR(split + NULL|self)  1104 CALL(0)  1112 STORE_NAME(cmd)
 46   cmd.extend("-accel tcg -cpu max -smp 2 -m 512M".split())
      1114 LOAD_NAME(cmd)  1116 LOAD_ATTR(extend + NULL|self)  1136 LOAD_CONST('-accel tcg -cpu max -smp 2 -m 512M')
      1138 LOAD_ATTR(split + NULL|self)  1158 CALL(0)  1166 CALL(1)  1174 POP_TOP
 47   cmd.extend(["-kernel", kernel, "-initrd", image, "-append", "console=ttyS0 quiet panic=1"])
      1176 LOAD_NAME(cmd)  1178 LOAD_ATTR(extend + NULL|self)  1198 LOAD_CONST('-kernel')
      1200 LOAD_NAME(kernel)  1202 LOAD_CONST('-initrd')  1204 LOAD_NAME(image)  1206 LOAD_CONST('-append')
      1208 LOAD_CONST('console=ttyS0 quiet panic=1')  1210 BUILD_LIST(6)  1212 CALL(1)
      1220 POP_TOP
 48   output = subprocess.check_output(cmd, timeout=120)
      1222 LOAD_NAME(subprocess)  1224 LOAD_ATTR(check_output)  1244 PUSH_NULL  1246 LOAD_NAME(cmd)
      1248 LOAD_SMALL_INT(120)  1250 LOAD_CONST(('timeout',))  1252 CALL_KW(2)  1260 STORE_NAME(output)
 49   sys.stdout.buffer.write(output)
      1262 LOAD_NAME(sys)  1264 LOAD_ATTR(stdout)  1284 LOAD_ATTR(buffer)  1304 LOAD_ATTR(write + NULL|self)
      1324 LOAD_NAME(output)  1326 CALL(1)  1334 POP_TOP
 50   sys.exit(0 if {b"OK", b"GUEST EXIT 0"}.issubset(output.splitlines()) and b"Ran 1 test in " in output else 1)
      1336 LOAD_NAME(sys)  1338 LOAD_ATTR(exit)  1358 PUSH_NULL  1360 LOAD_CONST(b'OK')
      1362 LOAD_CONST(b'GUEST EXIT 0')  1364 BUILD_SET(2)  1366 LOAD_ATTR(issubset + NULL|self)
      1386 LOAD_NAME(output)  1388 LOAD_ATTR(splitlines + NULL|self)  1408 CALL(0)
      1416 CALL(1)  1424 TO_BOOL  1432 POP_JUMP_IF_FALSE(to 1456)  1436 NOT_TAKEN  1438 LOAD_CONST(b'Ran 1 test in ')
      1440 LOAD_NAME(output)  1442 CONTAINS_OP(in)  1446 POP_JUMP_IF_FALSE(to 1456)
      1450 NOT_TAKEN  1452 LOAD_SMALL_INT(0)  1454 JUMP_FORWARD(to 1458)
 50   sys.exit(0 if {b"OK", b"GUEST EXIT 0"}.issubset(output.splitlines()) and b"Ran 1 test in " in output else 1)
      1456 LOAD_SMALL_INT(1)
 50   sys.exit(0 if {b"OK", b"GUEST EXIT 0"}.issubset(output.splitlines()) and b"Ran 1 test in " in output else 1)
      1458 CALL(1)  1466 POP_TOP
 26   with TemporaryDirectory() as tmp:
      1468 LOAD_CONST(None)  1470 LOAD_CONST(None)  1472 LOAD_CONST(None)  1474 CALL(3)
      1482 POP_TOP  1484 LOAD_CONST(None)  1486 RETURN_VALUE
 25   if __name__ == "__main__":
      1488 LOAD_CONST(None)  1490 RETURN_VALUE
 43   with image.open("wb") as out:
      1492 PUSH_EXC_INFO  1494 WITH_EXCEPT_START  1496 TO_BOOL  1504 POP_JUMP_IF_TRUE(to 1512)
      1508 NOT_TAKEN  1510 RERAISE(2)
 43   with image.open("wb") as out:
      1512 POP_TOP  1514 POP_EXCEPT  1516 POP_TOP  1518 POP_TOP  1520 POP_TOP  1522 JUMP_BACKWARD_NO_INTERRUPT(to 1082)
  -   (compiler-generated)
      1524 COPY(3)  1526 POP_EXCEPT  1528 RERAISE(1)
 26   with TemporaryDirectory() as tmp:
      1530 PUSH_EXC_INFO  1532 WITH_EXCEPT_START  1534 TO_BOOL  1542 POP_JUMP_IF_TRUE(to 1550)
      1546 NOT_TAKEN  1548 RERAISE(2)
 26   with TemporaryDirectory() as tmp:
      1550 POP_TOP  1552 POP_EXCEPT  1554 POP_TOP  1556 POP_TOP  1558 POP_TOP  1560 LOAD_CONST(None)
      1562 RETURN_VALUE
  -   (compiler-generated)
      1564 COPY(3)  1566 POP_EXCEPT  1568 RERAISE(1)
```

#### `<genexpr>`

```text
 41   subprocess.run(["cp", "--parents", *(f"minikube_py/{f}.py" for f in files), root / "work"], check=True)
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 41   subprocess.run(["cp", "--parents", *(f"minikube_py/{f}.py" for f in files), root / "work"], check=True)
      8 FOR_ITER(to 34)  12 STORE_FAST(f)  14 LOAD_CONST('minikube_py/')  16 LOAD_FAST_BORROW(f)
      18 FORMAT_SIMPLE  20 LOAD_CONST('.py')  22 BUILD_STRING(3)  24 YIELD_VALUE(0)
      26 RESUME(5)  28 POP_TOP  30 JUMP_BACKWARD(to 8)
 41   subprocess.run(["cp", "--parents", *(f"minikube_py/{f}.py" for f in files), root / "work"], check=True)
      34 END_FOR  36 POP_ITER  38 LOAD_CONST(None)  40 RETURN_VALUE
  -   (compiler-generated)
      42 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  44 RERAISE(1)
```

### Python privilege drop inside the guest

Line numbers count from the newline after the opening quote of the Python command. BusyBox shell commands have no CPython bytecode.

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  2   import os, sys
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(os)  8 STORE_NAME(os)  10 LOAD_SMALL_INT(0)
      12 LOAD_CONST(None)  14 IMPORT_NAME(sys)  16 STORE_NAME(sys)
  3   os.setgroups([])
      18 LOAD_NAME(os)  20 LOAD_ATTR(setgroups)  40 PUSH_NULL  42 BUILD_LIST(0)  44 CALL(1)
      52 POP_TOP
  4   os.setgid(1000)
      54 LOAD_NAME(os)  56 LOAD_ATTR(setgid)  76 PUSH_NULL  78 LOAD_CONST(1000)  80 CALL(1)
      88 POP_TOP
  5   os.setuid(1000)
      90 LOAD_NAME(os)  92 LOAD_ATTR(setuid)  112 PUSH_NULL  114 LOAD_CONST(1000)  116 CALL(1)
      124 POP_TOP
  6   print(os.uname().release, sys.version.split()[0], os.getuid(), os.getgid(), flush=True)
      126 LOAD_NAME(print)  128 PUSH_NULL  130 LOAD_NAME(os)  132 LOAD_ATTR(uname)  152 PUSH_NULL
      154 CALL(0)  162 LOAD_ATTR(release)  182 LOAD_NAME(sys)  184 LOAD_ATTR(version)
      204 LOAD_ATTR(split + NULL|self)  224 CALL(0)  232 LOAD_SMALL_INT(0)  234 BINARY_OP([])
      246 LOAD_NAME(os)  248 LOAD_ATTR(getuid)  268 PUSH_NULL  270 CALL(0)  278 LOAD_NAME(os)
      280 LOAD_ATTR(getgid)  300 PUSH_NULL  302 CALL(0)  310 LOAD_CONST(True)  312 LOAD_CONST(('flush',))
      314 CALL_KW(5)  322 POP_TOP
  7   os.execl(sys.executable, "python3", "-m", "unittest", "-v", "minikube_py.isolation.check_namespaces")
      324 LOAD_NAME(os)  326 LOAD_ATTR(execl)  346 PUSH_NULL  348 LOAD_NAME(sys)  350 LOAD_ATTR(executable)
      370 LOAD_CONST('python3')  372 LOAD_CONST('-m')  374 LOAD_CONST('unittest')
      376 LOAD_CONST('-v')  378 LOAD_CONST('minikube_py.isolation.check_namespaces')
      380 CALL(6)  388 POP_TOP  390 LOAD_CONST(None)  392 RETURN_VALUE
```
