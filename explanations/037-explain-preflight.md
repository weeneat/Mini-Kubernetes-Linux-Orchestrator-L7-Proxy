# 037 — Check namespace access before starting the agent

Request namespace isolation on a machine where writing setgroups fails.
Retrying the same forbidden setup for every slot wastes CPU and hides the
real error behind failure backoff. The runner now launches one probe in a
fresh interpreter and rejects startup on a nonzero result before opening
SQLite or creating workers.

In test_namespace.py lines 1–9 isolate the regression in its own interpreter
so a forked process cannot reenter unittest. Lines 10–18 count descriptors
before and after running the [wrapper](036-explain-namespace-launch.md) with
entry mocked. Lines 19–21 bound the subprocess lifetime and require one
line showing successful exit and no net descriptor growth. An init process
that returned through the caller would print a second line.

Lines 23–36 simulate denial of namespace entry and verify no subsequent
fork took place. A fresh subprocess lets the second test check a different
failure without inheriting state from the first one.

**Question.** Why does the agent use a subprocess for the real probe
when importing and calling probe directly would save interpreter startup?

## Revisit this version

This change follows `1d22043`. Use `git log -1 --diff-filter=A -- explanations/037-explain-preflight.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](037-perf-preflight.md)
