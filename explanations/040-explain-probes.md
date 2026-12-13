# 040 — Bound readiness checks with concurrent deadlines

One of ten workers responds and nine stall. Nine consecutive 250 ms waits
would total at least 2.25 seconds before ordinary scheduling costs. This
could push the healthy worker close to the proxy's freshness threshold.

In health.py probe opens a nonblocking connection, writes the readiness
GET, drains it and reads a bounded header. It accepts a recognizable final
HTTP status for liveness and only 2xx or 3xx for readiness. Finally closes
the writer. Health.check now wraps the whole operation in a deadline and
maps malformed or timed-out peers to failed probes. Unhealthy gathers one
task per slot, retaining the iteration order so each result maps to its key.

Node.reconcile first collects exits and retirements, then runs the probe
batch and stops failed workers. The event loop finishes before subsequent
fork calls. A rollout candidate has its own separate deadline. The new
test injects nine ten-second sleeps and one immediate success. It checks
elapsed time and the exact ready set. This test leaves network work to
the live cluster suite.

**Question.** Why can a timeout that resets on every read permit a server
that sends one byte at a time to hold up the whole probe?

## Revisit this version

This change follows `b3e3517`. Use `git log -1 --diff-filter=A -- explanations/040-explain-probes.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](040-perf-probes.md)
