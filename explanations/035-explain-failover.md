# 035 — Verify controller failover and scaling during HTTP traffic

The leader is about to receive SIGKILL after ten GETs. Each worker
belongs to the agent, so losing a decision writer should leave all three
worker processes intact.

The shared cluster fixture adds an optional flag for controlled mode.
Test_failover opens the temporary database, reserves three distinct loopback
UDP ports, releases them and starts a controller per index. The exit stack
tracks each child by handle. A two-second startup wait precedes collecting
the decision and ready workers. The port reservation has a short race
between release and bind. Slow systems can exceed the startup wait.

The request loop records the monotonic clock and kills only a child whose
PID matches the last decision. Each GET must succeed and contribute its
PID. A later term must come from a different process, and all observed
workers at that point must match the original set. Apply a new replica
count of four. Stop after traffic reaches a fourth distinct PID. Requiring
the three originals to remain in the final inventory catches replacement
masquerading as preservation.

**Question.** Why is successfully scaling after the election stronger
evidence than observing a different PID in the decision row?

## Revisit this version

This change follows `714a6e4`. Use `git log -1 --diff-filter=A -- explanations/035-explain-failover.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](035-perf-failover.md)
