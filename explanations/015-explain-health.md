# 015 — Separate readiness from restart decisions

A worker that returns 503 can still answer HTTP. Remove it from traffic,
then give it a chance to recover. A worker that never answers may need
replacement.

In `health.py` lines 1–8 import the clock and HTTP client, then handle a
missing port as an unsuccessful probe. Lines 9–16 send GET to the configured
path and close every connection. A valid response counts as live. Only 2xx
and 3xx count as ready. Connection errors and invalid replies fail both tests.
The 250 ms timeout applies per socket operation. Keep probes off the proxy loop.

Lines 19–23 initialize one record per replica slot. Lines 25–30 update readiness,
clear consecutive failures on any live reply and reset escalation for live
workers at least a minute old. Request a restart after three missed probes
once the worker has had two seconds to start. Lines 32–35 compute the next
eligible launch time. At exponent 5, 32 seconds becomes 30. Capping the
exponent too avoids creating increasingly large integers on every failure.

In `test_health.py` lines 1–8 substitute a monotonic reading of 100. Lines
9–12 verify the seven deadlines 101, 102, 104, 108, 116, 130 and 130. No
sleep is needed because this tests calculation of deadlines.

**Question.** What would happen if a fresh Health object were created
after every crash of the same slot?

## Revisit this version

This change follows `0a35947`. Use `git log -1 --diff-filter=A -- explanations/015-explain-health.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](015-perf-health.md)
