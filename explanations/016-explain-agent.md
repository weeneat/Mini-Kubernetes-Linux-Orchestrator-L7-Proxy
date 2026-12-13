# 016 — Reconcile live workers with assigned slots

Three replicas are healthy. Kill the first. The plan still contains slots
0, 1 and 2. Until the first retry deadline, the agent should leave two
healthy workers in place and remember why slot 0 is empty.

In `node.py` lines 1–5 bring together [health](015-explain-health.md),
[child ownership](014-explain-replica.md) and [limits](008-explain-cgroup.md).
Lines 8–12 keep live children and health records in distinct dictionaries.
Lines 14–23 optionally provision a cgroup and remove it on a launch error.

Lines 25–27 ignore unplaced entries and iterate a snapshot so deletion is
safe. Lines 28–30 collect exits and schedule a retry. Lines 31–35 stop
unwanted workers or restart unhealthy ones. Lines 36–38 preserve a healthy
PID and remove a dead one. Lines 39–40 forget history for removed slots.
Lines 41–44 consider missing slots in stable order and launch only after
their deadline. Lines 46–47 use the same algorithm with an empty plan to
stop everything. A service version change in an occupied slot still needs
a separate rollout mechanism.

**Question.** If a slot disappeared from both dictionaries on every crash,
which line would cause a rapid crash loop?

## Revisit this version

This change follows `fdebef3`. Use `git log -1 --diff-filter=A -- explanations/016-explain-agent.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](016-perf-agent.md)
