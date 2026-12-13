# 038 — Measure worker loss under load and verify pending capacity

Kill the lowest PID from the three ready workers of a private test cluster.
The proxy may still send traffic to its former port until the next refresh.
Unlike a [planned rollout](030-explain-rollout.md), there is no drain period.

Test_worker_loss imports signal and HTTP error helpers, waits for the
initial inventory and requires three ready workers. It saves the original
set, starts the clock, sends SIGKILL and issues fresh GETs for up to eight
seconds. Each response either contributes a PID or increments the failure
count. Each status read checks when the victim disappears. The replacement
time requires both a new ready PID and actual responses from all three.
The final set difference catches loss of an unrelated worker.

Test_pending changes the memory budget in a temporary copy of the desired
spec. A 512 MiB request exceeds all ten 256 MiB buckets. Three rows must
remain visible with no bucket and no PID.

**Question.** Why can the agent report the replacement ready before a
client has any chance to reach that worker?

## Revisit this version

This change follows `a52e2c0`. Use `git log -1 --diff-filter=A -- explanations/038-explain-crash.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](038-perf-crash.md)
