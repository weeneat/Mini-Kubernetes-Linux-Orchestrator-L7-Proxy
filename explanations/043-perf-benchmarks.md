# 043 — Run reproducible traffic and failure benchmarks with one command

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `6541372`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/043-perf-benchmarks.md`.

- `benchmark.py` at blob `20bad6d427d749023b4155298888efb397825107`

`./bench.sh --oom` passed on Linux. The proxy served 1,069 timed requests/s. The rollout had 0 errors in 1,448 GETs, failover 0 in 784 and an abrupt worker crash 5 in 1,189. All ten OOM checks passed.

The shell entry point has blob `daf9d285c58f8593e0d7dd0918235c0fd4d00513`
and contains no Python bytecode. The parent waits for one test at a time.
The child workloads include process startup, socket and database waits.
The rollout retains one sample per GET. The crash and election checks keep
sets of worker IDs. The OOM case deliberately ends one victim at a time.

For latency, subtract the fastest or third-fastest observation from the
mean, then divide the difference by that target for a percentage. Compare
only like workloads. The following figures use the raw data below.

| Scenario | Observed | Idealized target and excess | Practical target and excess |
| --- | ---: | ---: | ---: |
| Rollout, 13 full 100-GET batches after warm-up | 97.463 ms/batch | 86.071 ms, +11.392 ms (13.24%) | 89.633 ms, +7.829 ms (8.73%) |
| OOM, last nine launches | 65.983 ms | 59.162 ms, +6.821 ms (11.53%) | 60.600 ms, +5.383 ms (8.88%) |
| Worker loss | 1,237.565 ms | 1,000 ms, +237.565 ms (23.76%) | 1,242.360 ms, −4.795 ms (−0.39%) |
| Leader loss | 492.368 ms | 319.471 ms, +172.897 ms (54.12%) | 450.455 ms, +41.913 ms (9.30%) |

A single recovery observation cannot provide an independent target.
Use the one-second [worker delay and prior third-fastest recovery](038-perf-crash.md)
and [previous leader trials](035-perf-failover.md). Host load can shift.
The worker error fraction was 5 / 1,189 = 0.421%. Detection took 3.58 ms.
The full rollout included its partial last batch. All 1,448 requests
succeeded. All 784 failover requests succeeded before the fourth worker
was observed. No claim of uninterrupted service follows for other runs.

[Step-by-step explanation](043-explain-benchmarks.md)

### Measured loopback traffic

Run `python3 -m minikube_py.bench` on the host. The first row identifies the selector and PID to port mapping. Following rows give request count and elapsed ns. Exclude the 20 warm-up GETs. Each timed batch checked 100 status codes and PIDs with one fresh connection per request.

```text
EpollSelector {52536: 40419, 52537: 43377}
20 21399512
100 94384469
100 83215870
100 85086204
100 99894796
100 95126255
100 92669723
100 99727949
100 94080152
100 97798495
```

Observed 900 × 10⁹ / 841983913 = **1068.90 requests/s** with no failures. Mean elapsed time was 935.54 µs/request.

- Idealized best batch gives 100 × 10⁹ / 83215870 = 1201.69 requests/s. Gap = 132.79 requests/s (11.05%).
- Practical third-fastest batch gives 100 × 10⁹ / 92669723 = 1079.10 requests/s. Gap = 10.20 requests/s (0.94%).

The ideal scenario assumes all nine batches sustain the best observed rate. This is a workload-specific estimate. The hardware limit remains unknown. At least three batches met the practical target. Percentage gaps divide target minus measured throughput by target.

### Full host output

```text
Linux-7.0.0-48-generic-x86_64-with-glibc2.43 3.14.4
model name  Intel(R) Core(TM) i7-10750H CPU @ 2.60GHz 12 available CPUs

Two workers | requests, elapsed ns per batch
EpollSelector {52536: 40419, 52537: 43377}
20 21399512
100 94384469
100 83215870
100 85086204
100 99894796
100 95126255
100 92669723
100 99727949
100 94080152
100 97798495
Scenario elapsed ns 1094404563

Three workers | successes, errors, summed ns and batch times
test_rollout (test_cluster.ClusterTest.test_rollout) ... ok

----------------------------------------------------------------------
Ran 1 test in 2.662s

OK
1448 0 1398393691
[85149767, 89633222, 95172538, 87906630, 102679766, 97376582, 100300515, 90174078, 86070729, 95886652, 101473555, 118008726, 99858311, 102472166]
Scenario elapsed ns 2764553631

Worker SIGKILL | requests, errors, detection ns, recovery ns
test_worker_loss (test_cluster.ClusterTest.test_worker_loss) ... ok

----------------------------------------------------------------------
Ran 1 test in 2.535s

OK
worker-loss 1189 5 3578212 1237564663
Scenario elapsed ns 2636785785

Leader SIGKILL | election ns and successful requests
test_failover (test_cluster.ClusterTest.test_failover) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.082s

OK
failover 492367815 784
Scenario elapsed ns 3180428181

64 MiB cgroups | victim PID, elapsed ns, sibling PID
Running as unit: run-p52995-i8443462.service; invocation ID: 7a003774e67745a294b1caa0b077428b
53008 63650465 52999
53009 70251855 52999
53012 87339328 52999
53021 60599695 52999
53023 59960709 52999
53026 65873884 52999
53029 62947803 52999
53036 59162079 52999
53037 65217387 52999
53040 62495849 52999
          Finished with result: success
Main processes terminated with: code=exited, status=0/SUCCESS
               Service runtime: 818ms
             CPU time consumed: 689ms
                   Memory peak: 83.6M (swap: 0B)
Scenario elapsed ns 849931657
```

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `benchmark.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   """Run the local benchmarks with independent temporary service databases."""
      2 LOAD_CONST('Run the local benchmarks with independent temporary service databases.')
      4 STORE_NAME(__doc__)
  2   import argparse
      6 LOAD_SMALL_INT(0)  8 LOAD_CONST(None)  10 IMPORT_NAME(argparse)  12 STORE_NAME(argparse)
  3   import os
      14 LOAD_SMALL_INT(0)  16 LOAD_CONST(None)  18 IMPORT_NAME(os)  20 STORE_NAME(os)
  4   import platform
      22 LOAD_SMALL_INT(0)  24 LOAD_CONST(None)  26 IMPORT_NAME(platform)  28 STORE_NAME(platform)
  5   import subprocess
      30 LOAD_SMALL_INT(0)  32 LOAD_CONST(None)  34 IMPORT_NAME(subprocess)  36 STORE_NAME(subprocess)
  6   import sys
      38 LOAD_SMALL_INT(0)  40 LOAD_CONST(None)  42 IMPORT_NAME(sys)  44 STORE_NAME(sys)
  7   import time
      46 LOAD_SMALL_INT(0)  48 LOAD_CONST(None)  50 IMPORT_NAME(time)  52 STORE_NAME(time)
  8   from pathlib import Path
      54 LOAD_SMALL_INT(0)  56 LOAD_CONST(('Path',))  58 IMPORT_NAME(pathlib)  60 IMPORT_FROM(Path)
      62 STORE_NAME(Path)  64 POP_TOP
 11   def run(label, command):
      66 LOAD_CONST(run)  68 MAKE_FUNCTION  70 STORE_NAME(run)
 18   def main():
      72 LOAD_CONST(main)  74 MAKE_FUNCTION  76 STORE_NAME(main)
 41   if __name__ == "__main__":
      78 LOAD_NAME(__name__)  80 LOAD_CONST('__main__')  82 COMPARE_OP(bool(==))  86 POP_JUMP_IF_FALSE(to 110)
      90 NOT_TAKEN
 42   main()
      92 LOAD_NAME(main)  94 PUSH_NULL  96 CALL(0)  104 POP_TOP  106 LOAD_CONST(None)
      108 RETURN_VALUE
 41   if __name__ == "__main__":
      110 LOAD_CONST(None)  112 RETURN_VALUE
```

#### `run`

```text
 11   def run(label, command):
      0 RESUME(0)
 12   print(f"\n{label}")
      2 LOAD_GLOBAL(print + NULL)  12 LOAD_CONST('\n')  14 LOAD_FAST_BORROW(label)
      16 FORMAT_SIMPLE  18 BUILD_STRING(2)  20 CALL(1)  28 POP_TOP
 13   start = time.monotonic_ns()
      30 LOAD_GLOBAL(time)  40 LOAD_ATTR(monotonic_ns)  60 PUSH_NULL  62 CALL(0)  70 STORE_FAST(start)
 14   subprocess.run(command, check=True)
      72 LOAD_GLOBAL(subprocess)  82 LOAD_ATTR(run)  102 PUSH_NULL  104 LOAD_FAST_BORROW(command)
      106 LOAD_CONST(True)  108 LOAD_CONST(('check',))  110 CALL_KW(2)  118 POP_TOP
 15   print("Scenario elapsed ns", time.monotonic_ns() - start)
      120 LOAD_GLOBAL(print + NULL)  130 LOAD_CONST('Scenario elapsed ns')  132 LOAD_GLOBAL(time)
      142 LOAD_ATTR(monotonic_ns)  162 PUSH_NULL  164 CALL(0)  172 LOAD_FAST_BORROW(start)
      174 BINARY_OP(-)  186 CALL(2)  194 POP_TOP  196 LOAD_CONST(None)  198 RETURN_VALUE
```

#### `main`

```text
 18   def main():
      0 RESUME(0)
 19   parser = argparse.ArgumentParser()
      2 LOAD_GLOBAL(argparse)  12 LOAD_ATTR(ArgumentParser)  32 PUSH_NULL  34 CALL(0)
      42 STORE_FAST(parser)
 20   parser.add_argument("--oom", action="store_true", help="enable deliberate cgroup OOM tests")
      44 LOAD_FAST_BORROW(parser)  46 LOAD_ATTR(add_argument + NULL|self)  66 LOAD_CONST('--oom')
      68 LOAD_CONST('store_true')  70 LOAD_CONST('enable deliberate cgroup OOM tests')
      72 LOAD_CONST(('action', 'help'))  74 CALL_KW(3)  82 POP_TOP
 21   args = parser.parse_args()
      84 LOAD_FAST_BORROW(parser)  86 LOAD_ATTR(parse_args + NULL|self)  106 CALL(0)
      114 STORE_FAST(args)
 22   print(platform.platform(), platform.python_version())
      116 LOAD_GLOBAL(print + NULL)  126 LOAD_GLOBAL(platform)  136 LOAD_ATTR(platform)
      156 PUSH_NULL  158 CALL(0)  166 LOAD_GLOBAL(platform)  176 LOAD_ATTR(python_version)
      196 PUSH_NULL  198 CALL(0)  206 CALL(2)  214 POP_TOP
 23   print(next((line for line in Path("/proc/cpuinfo").read_text().splitlines()
      216 LOAD_GLOBAL(print + NULL)  226 LOAD_GLOBAL(next + NULL)  236 LOAD_CONST(<genexpr>)
      238 MAKE_FUNCTION  240 LOAD_GLOBAL(Path + NULL)  250 LOAD_CONST('/proc/cpuinfo')
      252 CALL(1)  260 LOAD_ATTR(read_text + NULL|self)  280 CALL(0)  288 LOAD_ATTR(splitlines + NULL|self)
      308 CALL(0)  316 GET_ITER  318 CALL(0)
 24   if line.startswith("model name")), platform.machine()), len(os.sched_getaffinity(0)), "available CPUs")
      326 LOAD_GLOBAL(platform)  336 LOAD_ATTR(machine)  356 PUSH_NULL  358 CALL(0)
 23   print(next((line for line in Path("/proc/cpuinfo").read_text().splitlines()
      366 CALL(2)
 24   if line.startswith("model name")), platform.machine()), len(os.sched_getaffinity(0)), "available CPUs")
      374 LOAD_GLOBAL(len + NULL)  384 LOAD_GLOBAL(os)  394 LOAD_ATTR(sched_getaffinity)
      414 PUSH_NULL  416 LOAD_SMALL_INT(0)  418 CALL(1)  426 CALL(1)  434 LOAD_CONST('available CPUs')
 23   print(next((line for line in Path("/proc/cpuinfo").read_text().splitlines()
      436 CALL(3)  444 POP_TOP
 25   py = [sys.executable, "-m"]
      446 LOAD_GLOBAL(sys)  456 LOAD_ATTR(executable)  476 LOAD_CONST('-m')  478 BUILD_LIST(2)
      480 STORE_FAST(py)
 26   run("Two workers | requests, elapsed ns per batch", py + ["minikube_py.bench"])
      482 LOAD_GLOBAL(run + NULL)  492 LOAD_CONST('Two workers | requests, elapsed ns per batch')
      494 LOAD_FAST_BORROW(py)  496 LOAD_CONST('minikube_py.bench')  498 BUILD_LIST(1)
      500 BINARY_OP(+)  512 CALL(2)  520 POP_TOP
 27   test = py + ["unittest", "-v"]
      522 LOAD_FAST_BORROW(py)  524 LOAD_CONST('unittest')  526 LOAD_CONST('-v')  528 BUILD_LIST(2)
      530 BINARY_OP(+)  542 STORE_FAST(test)
 28   run("Three workers | successes, errors, summed ns and batch times",
      544 LOAD_GLOBAL(run + NULL)  554 LOAD_CONST('Three workers | successes, errors, summed ns and batch times')
 29   test + ["test_cluster.ClusterTest.test_rollout"])
      556 LOAD_FAST_BORROW(test)  558 LOAD_CONST('test_cluster.ClusterTest.test_rollout')
      560 BUILD_LIST(1)  562 BINARY_OP(+)
 28   run("Three workers | successes, errors, summed ns and batch times",
      574 CALL(2)  582 POP_TOP
 30   run("Worker SIGKILL | requests, errors, detection ns, recovery ns",
      584 LOAD_GLOBAL(run + NULL)  594 LOAD_CONST('Worker SIGKILL | requests, errors, detection ns, recovery ns')
 31   test + ["test_cluster.ClusterTest.test_worker_loss"])
      596 LOAD_FAST_BORROW(test)  598 LOAD_CONST('test_cluster.ClusterTest.test_worker_loss')
      600 BUILD_LIST(1)  602 BINARY_OP(+)
 30   run("Worker SIGKILL | requests, errors, detection ns, recovery ns",
      614 CALL(2)  622 POP_TOP
 32   run("Leader SIGKILL | election ns and successful requests",
      624 LOAD_GLOBAL(run + NULL)  634 LOAD_CONST('Leader SIGKILL | election ns and successful requests')
 33   test + ["test_cluster.ClusterTest.test_failover"])
      636 LOAD_FAST_BORROW(test)  638 LOAD_CONST('test_cluster.ClusterTest.test_failover')
      640 BUILD_LIST(1)  642 BINARY_OP(+)
 32   run("Leader SIGKILL | election ns and successful requests",
      654 CALL(2)  662 POP_TOP
 34   if args.oom:
      664 LOAD_FAST_BORROW(args)  666 LOAD_ATTR(oom)  686 TO_BOOL  694 POP_JUMP_IF_FALSE(to 740)
      698 NOT_TAKEN
 35   run("64 MiB cgroups | victim PID, elapsed ns, sibling PID",
      700 LOAD_GLOBAL(run + NULL)  710 LOAD_CONST('64 MiB cgroups | victim PID, elapsed ns, sibling PID')
 36   ["systemd-run", "--user", "--wait", "--pipe", "--collect", "--same-dir",
      712 BUILD_LIST(0)  714 LOAD_CONST(('systemd-run', '--user', '--wait', '--pipe', '--collect', '--same-dir', '--property=Delegate=yes', '--property=OOMPolicy=continue'))
      716 LIST_EXTEND(1)
 38   *py, "minikube_py.isolation.check"])
      718 LOAD_FAST_BORROW(py)
 36   ["systemd-run", "--user", "--wait", "--pipe", "--collect", "--same-dir",
      720 LIST_EXTEND(1)
 38   *py, "minikube_py.isolation.check"])
      722 LOAD_CONST('minikube_py.isolation.check')
 36   ["systemd-run", "--user", "--wait", "--pipe", "--collect", "--same-dir",
      724 LIST_APPEND(1)
 35   run("64 MiB cgroups | victim PID, elapsed ns, sibling PID",
      726 CALL(2)  734 POP_TOP  736 LOAD_CONST(None)  738 RETURN_VALUE
 34   if args.oom:
      740 LOAD_CONST(None)  742 RETURN_VALUE
```

#### `main.<locals>.<genexpr>`

```text
 23   print(next((line for line in Path("/proc/cpuinfo").read_text().splitlines()
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 23   print(next((line for line in Path("/proc/cpuinfo").read_text().splitlines()
      8 FOR_ITER(to 76)  12 STORE_FAST(line)
 24   if line.startswith("model name")), platform.machine()), len(os.sched_getaffinity(0)), "available CPUs")
      14 LOAD_FAST_BORROW(line)  16 LOAD_ATTR(startswith + NULL|self)  36 LOAD_CONST('model name')
      38 CALL(1)  46 TO_BOOL
 23   print(next((line for line in Path("/proc/cpuinfo").read_text().splitlines()
      54 POP_JUMP_IF_TRUE(to 64)  58 NOT_TAKEN  60 JUMP_BACKWARD(to 8)
 23   print(next((line for line in Path("/proc/cpuinfo").read_text().splitlines()
      64 LOAD_FAST_BORROW(line)  66 YIELD_VALUE(0)  68 RESUME(5)  70 POP_TOP  72 JUMP_BACKWARD(to 8)
 23   print(next((line for line in Path("/proc/cpuinfo").read_text().splitlines()
      76 END_FOR  78 POP_ITER  80 LOAD_CONST(None)  82 RETURN_VALUE
  -   (compiler-generated)
      84 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  86 RERAISE(1)
```
