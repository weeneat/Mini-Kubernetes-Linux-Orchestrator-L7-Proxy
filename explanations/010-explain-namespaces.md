# 010 — Check rootless namespace prerequisites

Imagine host UID 1000 asking for a private PID tree. The mapping should
make that one host UID appear as UID 0 inside the new user namespace.
Run this probe only as a fresh process. Its namespace changes are permanent
for that process.

Lines 1–9 select Linux's user, PID, IPC and UTS flags and load libc with
errno capture. Lines 12–15 call unshare. A return value of −1 becomes an
OSError with the kernel error number. Lines 18–25 remember the outside
UID and GID, create a user namespace and deny supplementary group changes
before writing single-ID maps. The last unshare requests separate IPC and
hostname state and a new PID namespace for future children.

Lines 28–30 read four namespace links through procfs. Lines 33–36 take the
original snapshot, attempt setup and fork. Only subsequent children enter
the PID namespace. Lines 37–41 print and compare all IDs and check for PID 1.
Line 42 reaps the child and converts its status. Lines 45–49 distinguish
a denied operation from a successful probe. The host stopped at setgroups.
No policies were modified and no unisolated replacement was launched.

**Question.** Why could checking the caller's PID just after unshare reject
a setup that would work for the next child?

## Revisit this version

This change follows `079683a`. Use `git log -1 --diff-filter=A -- explanations/010-explain-namespaces.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](010-perf-namespaces.md)
