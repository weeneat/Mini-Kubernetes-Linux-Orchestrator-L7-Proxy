# 045 — Final verification and direct worker capacity

The documentation commit following `9511ea9` changes no executable paths.
Resolve it with `git log -1 --diff-filter=A -- explanations/045-perf-final.md`.
The tested source tree was clean. Only the guide, design, README, progress
record and these Markdown reports were added or revised afterwards. There
is no new Python bytecode. [The worker disassembly](003-perf-worker.md)
and [current CLI and integration test bytecode](044-perf-operator.md)
remain applicable. Each linked implementation step in the
[chronological guide](../IMPLEMENTATION.md) includes its source and instructions.

## Test environment and workload

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, 12 logical CPUs available,
CPython 3.14.4, local loopback, default scheduling. The following command
passed 32 tests in 13.570 seconds. Every discovered test module was included.

```sh
python3 -m unittest -v test_cluster test_drain test_framing test_health test_logs test_namespace test_process test_proxy test_scheduler test_spec test_votes test_worker
```

The suite exercised three different failure scenarios. These client counts
belong to this run. The [packaged benchmark](043-perf-benchmarks.md) is a
separate run and includes cgroup enforcement.

| Event | Requests | Errors | Timing |
| --- | ---: | ---: | --- |
| Three workers, version rollout | 1,455 | 0 | Sum of client intervals 1.380090034 s |
| Leader SIGKILL and scale to four | 756 | 0 | Command start to observed decision 396.28 ms |
| One worker SIGKILL | 1,204 | 5 | Observed missing at 3.22 ms, replacement set at 1,238.85 ms |

These counts do not establish a tail-latency or availability guarantee.
The final controller timing includes the new CLI process. The earlier
[election timings](035-perf-failover.md) used a direct signal. Worker timing
includes a deliberate one-second delay. Its 238.85 ms excess over this ideal
floor is 23.89%. Relative to the earlier [1,242.36 ms practical reference](038-perf-crash.md)
this run finished 3.51 ms earlier, about 0.28%. This single observation
cannot distinguish an improvement from scheduling noise.

## Direct worker calculation

Each fresh serial GET parses headers, formats an integer PID, writes its
ASCII representation plus a newline, and verifies status and bytes in the
client. The handler owns one connection at a time. Copying the fixed-size body
uses bounded space. Connection setup, request parsing and kernel waits recur.
The client and worker can overlap. No subtraction of CPU from wall time
can isolate a single system call here.

Discard the initial 100 warm-up GETs. Summing the nine 500-request rows gives
1,610,114,199 ns elapsed and 833,242,807 ns of scheduled worker CPU.

- Measured rate = 4,500 × 10⁹ / 1,610,114,199 = **2,794.83 requests/s**.
- An ideal continuously busy worker at the measured CPU cost would reach
  4,500 × 10⁹ / 833,242,807 = **5,400.59 requests/s**. The 2,605.75 requests/s
  shortfall is 48.25% of this conditional limit.
- A practical target reached in three batches is 500 × 10⁹ / 173,317,838 =
  **2,884.87 requests/s**. The gap is 90.04 requests/s or 3.12% of that
  target. This target is 53.42% of the CPU model.

The CPU estimate assumes fixed work per request on one continuously occupied
logical CPU. The practical estimate is an order statistic for a short run.
A serial client cannot keep the server busy between connections. Compare
the earlier [same-workload baseline](003-perf-worker.md) to see how results
can change on unchanged worker code. For the proxy use the separately
measured [two-worker path](043-perf-benchmarks.md).

## Raw test output after the pass summary

The first line records election nanoseconds and client count. The next two
lines are rollout successes, errors, summed client ns and complete batches
of 100. The worker-loss line is attempts, errors, detection and recovery ns.
The remaining rows are direct GET count, elapsed ns and worker CPU ns.

```text
failover 396277737 756
1455 0 1380090034
[99617316, 103535264, 97057516, 96770365, 98535118, 96714363, 86345524, 86355362, 90539450, 96027005, 90763349, 99468581, 94467875, 93530422]
worker-loss 1204 5 3219849 1238850111
100 36235598 17092763
500 175399431 94037628
500 175187829 95774974
500 197664803 98073828
500 186843063 90661577
500 183379932 97054433
500 171690400 89219668
500 176794651 92872527
500 173317838 91973908
500 169836252 83574264
```
