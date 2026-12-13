# 019 — Compare desired and observed state through the CLI

Immediately after applying three replicas, the CLI can show three desired
workers and null inventory. Once the agent has observed a scale to zero it
should show an empty array. The distinction matters when debugging startup.

In [the CLI](013-explain-store.md) connect now creates the inventory table
previously owned by the agent. The new status function reads the timestamp
and JSON snapshot if present and combines them with requested specs.
The print call now uses that result for all actions. Desired and observed
state can come from different instants because the agent updates separately.

In `test_cluster.py` lines 1–9 import test, subprocess, temporary folder and
HTTP helpers. Lines 10–16 create an isolated database and apply the fixture.
Lines 17–22 run the agent and proxy and read the dynamic port. Each terminate
callback runs before its corresponding subprocess context waits for exit.
Lines 23–31 change count and wait for matching inventory with bounded retries.
Line 32 gives the proxy time to refresh. Lines 33–42 issue six GETs, check
status and compare the entire observed PID set with the published workers.
The test exercises stable states after each change. It cannot establish
zero failures during transitions.

**Question.** Why would counting six HTTP 200 replies alone miss a proxy
that always selected slot zero?

## Revisit this version

This change follows `d9727b6`. Use `git log -1 --diff-filter=A -- explanations/019-explain-status.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](019-perf-status.md)
