# 008 — Create a bounded worker cgroup

For 25% of a CPU, 64 MiB of memory and 16 tasks, first obtain a delegated
service. The parent must stay outside its worker limits.

In `cgroup.py` lines 1–4 select the cgroup v2 mount. Lines 7–15 read this
process's unified membership from procfs, check the three controllers and
reject a shared service. Lines 16–20 create a manager leaf and move this
process there. The now-empty parent can distribute controllers to children.
Leaving the manager in the parent would violate the hierarchy rule for
domain controllers.

Lines 23–27 check for positive integer budgets, use kernel randomness for
a unique name and create a sibling of the manager. Lines 28–36 write and
reopen each virtual file. A 25,000 µs budget per 100,000 µs period gives
25% of one CPU. Memory is 64 × 1,048,576 bytes. Swap is disabled for the
worker, and the PID controller limits tasks, including threads.
Lines 37–39 remove an empty group on failure. Lines 42–48 demonstrate the
API, print the actual values and release the group even if printing fails.

**Question.** Why is reading back the limits before attaching a child safer
than spawning it first and configuring the limits afterwards?

## Revisit this version

This change follows `e327437`. Use `git log -1 --diff-filter=A -- explanations/008-explain-cgroup.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](008-perf-cgroup.md)
