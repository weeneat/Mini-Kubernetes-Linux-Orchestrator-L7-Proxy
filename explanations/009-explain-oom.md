# 009 — Test memory enforcement with a sibling worker

Child 3240516 requests 500 MiB. Its group has 64 MiB with swap disabled.
Sibling 3240515 listens in another group. Which one will still answer?

The change to [spawn](004-explain-process.md) adds an optional group. After
fork and descriptor setup, the child writes its own PID to cgroup.procs.
Only then can it exec. A failed write exits 127 so an unconstrained allocation
cannot run through this path.

In `isolation/check.py` lines 1–9 import timing, process control, HTTP
and [verified limits](008-explain-cgroup.md). Lines 12–18 put a worker in a
fresh sibling group. Last-in-first-out callbacks stop it before removing
its group. Lines 19–22 wait for the startup port with a readiness timeout.
Lines 23–31 create a fresh group per attempt, time startup through waitpid
and close the unused pipe. The allocator touches pages as it zeroes memory.

Lines 32–34 check both the signal and the new group's OOM counter. Signal
9 alone could mean the parent killed the child. Lines 35–41 use a real GET
to verify HTTP 200 and the original sibling's PID, then print victim PID,
elapsed ns and sibling PID. Lines 42–47 release the empty group and select
this check only when the module is launched as a program.

**Question.** How could reusing one group's cumulative OOM counter give
a false positive on a later trial?

## Revisit this version

This change follows `0d69863`. Use `git log -1 --diff-filter=A -- explanations/009-explain-oom.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](009-perf-oom.md)
