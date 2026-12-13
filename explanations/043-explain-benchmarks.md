# 043 — Run reproducible traffic and failure benchmarks with one command

Run ./bench.sh from another working directory. The four shell lines select
a POSIX shell, fail on errors, change to the repository and replace that
shell with unbuffered Python, forwarding all flags.

In benchmark.py lines 1–8 import platform, clock, arguments and subprocess
helpers. Lines 11–15 print the scenario, start a monotonic clock, wait for
the child and stop on a failing command. The outer interval includes setup
and shutdown. Lines 18–25 select the optional memory stress case and print
Linux, Python, processor model and available CPU count. The CPU affinity
mask includes logical processors, which can share physical resources.

Lines 26–34 execute separate [proxy](007-explain-two-workers.md),
[rollout](030-explain-rollout.md), [crash](038-explain-crash.md) and
[leader](035-explain-failover.md) checks. Lines 35–42 run the optional
[memory test](009-explain-oom.md) in its own delegated service.
A crash test passes when recovery and preservation checks pass. Inspect
its error counter even when the process returns zero.

**Question.** Why is the scenario duration larger than the sum of the
timed client calls?

## Revisit this version

This change follows `6541372`. Use `git log -1 --diff-filter=A -- explanations/043-explain-benchmarks.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](043-perf-benchmarks.md)
