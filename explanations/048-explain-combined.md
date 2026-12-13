# 048 — Verify namespace and cgroup isolation on the same replica

You ask for one isolated replica. Why should its cgroup contain **three**
processes? Follow `python3 tools/namespace_vm.py "$KERNEL" --combined`
through the same launch path as the node agent.

## Set up a delegated group inside the guest

The [guest runner](047-explain-guest.md) already supplies a kernel, Python,
loopback and the worker. In `tools/namespace_vm.py`, lines 38–39 reject
unknown arguments so a misspelled option cannot silently run the simpler
test. Lines 55–57 put an empty marker and four more modules in the
temporary image. The marker is visible only in the guest as `/combined`.

The shell at lines 13–20 checks that marker. It creates a mountpoint,
mounts the guest's cgroup v2 filesystem and enables CPU, memory and PID
controllers for children of its root. It creates a scope and delegates
control of its directory, membership and child controllers to UID 1000.
This small VM has no systemd. The host normally uses a delegated systemd
service for the same purpose.

At lines 24–27 Python selects the combined test and moves itself into the
scope by writing its PID. The shell stays outside. That distinction matters
because [delegated_root](008-explain-cgroup.md) expects a single process
before moving it to the manager subgroup. Lines 28–32 switch to the
ordinary account and exec the selected unittest module. With no marker the
runner continues to use the original namespace check.

## Find the process that actually handles the request

In `minikube_py/isolation/check_combined.py` lines 1–9 import the procfs,
timing and HTTP tools and the same replica and isolation helpers the
application uses. Lines 11–15 create one worker group with checked limits
and start the standard worker in modeled bucket zero. The child writes
its PID into `cgroup.procs` before executing the namespace launcher.
Forked children inherit that membership.

Lines 16–21 repeatedly drain the nonblocking output pipe until the worker
announces a port. A 20 ms sleep yields the CPU. A 20-second monotonic
deadline reports the accumulated log if startup stalls.

Lines 22–24 read three PIDs from the worker group. They belong to the
outer supervisor, namespace init and application. Linux lists a process's
PIDs from the procfs view down to its innermost namespace in `NSpid`.
For example, a line ending in `86 2` means that the guest can use
`/proc/86` while the application sees PID 2. The expression matches a
final field of 2. Single-element unpacking fails if zero or multiple
processes match. Reading the first PID in the membership file would
depend on an ordering we cannot assume.

Lines 25–28 compare the selected process's namespace links with the test
process's links and send a GET to its port. The response must be 200
with exactly `2\n`. Lines 29–32 stop the replica even when a check fails.
On success they also verify the propagated exit code and the removal
of the cgroup directory. A lingering member could prevent removal.

**Reasoning question.** If the child joined a cgroup only after forking
PID 1, which of the three processes would inherit the intended limits?

## Revisit this version

This change follows `0da7669`. Use `git log -1 --diff-filter=A -- explanations/048-explain-combined.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](048-perf-combined.md)
