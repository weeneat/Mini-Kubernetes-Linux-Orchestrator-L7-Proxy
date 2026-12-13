# 005 — When will the parent escalate?

Resolve this revision with `git log -1 --diff-filter=A -- explanations/005-explain-shutdown.md`.
It follows `982b823`. Read [004](004-explain-process.md) for the original pipe,
fork and exec path and [003](003-explain-worker.md) for the worker itself.

Consider child 4821. It prints `ready` after installing a handler that ignores
SIGTERM. A blocking wait after SIGTERM could leave the supervisor stuck forever.

## minikube_py/agent/process.py

The new imports at lines 2–3 name Linux signals and access a monotonic clock.
Lines 6–28 preserve the launch and blocking reap operations from 004.

- Lines 31–34 take an owned, unreaped PID, compute an absolute deadline and
  call `kill(4821, SIGTERM)`. Only the parent should collect this child.
  Monotonic time remains useful if someone adjusts the wall clock.
- Lines 35–38 call `waitpid(4821, WNOHANG)`. An already exited child is
  collected once. Convert its status to a normal exit code or negative signal.
  A zero PID means that the child hasn't exited yet.
- Lines 39–42 recompute the remaining time. At the deadline send SIGKILL
  and wait for the kernel to report termination. SIGKILL cannot be ignored.
  A process in uninterruptible kernel sleep can still delay the final reap.
- Line 43 sleeps for at most 10 ms, or the remaining grace period when shorter.
  This avoids a busy loop but can delay noticing an early exit. At scale the
  agent should observe child exits asynchronously while serving other work.

## test_process.py

Lines 1–8 add timekeeping and import `stop`. Lines 11–22 keep the real worker
test, now calling `stop` in the cleanup block. A normal worker returns −15.
A second wait must fail because the kernel already released its exit status.

Lines 24–30 define a Python child that installs SIG_IGN before printing.
Without the readiness line, the parent might signal it before it installs the
handler. Lines 31–35 launch the child, close its pipe on scope exit, and
check for that line with a five-second readiness timeout. Lines 36–39 time
only shutdown. Lines 40–43 require −9, at least 30 ms of grace and no
remaining waitable child. The observed overhead is in [005 perf](005-perf-shutdown.md).

**Reasoning question.** If the child exits at 12 ms, when might this loop
notice it, and why would a blocking wait be a problem for another worker?
