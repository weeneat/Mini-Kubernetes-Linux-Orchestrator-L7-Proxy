# 017 — Publish the running inventory

Run the CLI and agent against the same new database. When the CLI asks
for one replica instead of three, two slots should disappear and the
remaining worker should retain its PID and listening socket.

In `agent/run.py`, lines 1–11 import the storage, placement and ownership
modules. Lines 13–21 build a fresh list, starting each planned slot unready.
A live worker contributes its host PID, port, version and probe result.
Lines 22–23 replace the single timestamped snapshot in a transaction so
a reader sees either complete version.

Lines 25–33 choose the database, take a nonblocking exclusive file lock
to reject duplicate agents using that path, initialize storage and optionally
prepare a delegated cgroup. Lines 34–36 install TERM and INT handlers that
request shutdown between iterations. Lines 37–44 own the agent, read specs,
schedule on ten modeled one-CPU, 256 MiB buckets, reconcile, publish and
sleep for 200 ms. Work adds to that interval. Lines 45–49 clear the snapshot,
close the agent on scope exit and launch this loop when invoked. A hard kill
can leave stale data so consumers should check freshness.

**Question.** Why would publishing each worker in its own transaction
allow a proxy to see an inventory that never existed?

## Revisit this version

This change follows `89c2470`. Use `git log -1 --diff-filter=A -- explanations/017-explain-inventory.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](017-perf-inventory.md)
