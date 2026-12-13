# 018 — Route to fresh ready workers

Send twelve requests to one proxy port while three workers are ready.
Scale to one, wait for the inventory change, and send twelve more. The
second group should all report the one surviving PID.

In `proxy/run.py` lines 1–9 import the event loop, database tools, port
rotation and [listener](006-explain-relay.md). Lines 12–17 open a short-lived
connection and read the [inventory](017-explain-inventory.md), treating an
unavailable table or lock as no endpoints. Lines 18–20 reject missing, future
or three-second-old snapshots and keep ready ports for one service only.
This wall-clock test assumes the host clock is stable.

Lines 23–28 prepare a closure over the current rotation. Lines 30–37 bind
the listener once, print its port and move SQLite work to another thread.
Only a changed list restarts rotation. Otherwise the same iterator survives
the next refresh and keeps distributing requests. Clients may receive 503
before the first refresh. Lines 40–48 parse the arguments, start the loop
and leave the server context on Ctrl+C.

**Question.** If a new iterator were created every 100 ms, which worker
would most likely answer when clients send one request per second?

## Revisit this version

This change follows `1b41a3f`. Use `git log -1 --diff-filter=A -- explanations/018-explain-discovery.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](018-perf-discovery.md)
