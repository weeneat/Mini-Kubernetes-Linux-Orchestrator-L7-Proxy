# 045 — Trace a change across the finished prototype

This documentation revision follows `9511ea9`. Find its own identifier with
`git log -1 --diff-filter=A -- IMPLEMENTATION.md`. The
[implementation history](../IMPLEMENTATION.md) links the line-by-line
walkthrough for every change. This final step changes no program instructions.

Take an operator who asks for three demo replicas, then changes version.
The CLI commits the spec to SQLite. In controlled mode a majority-backed
decision includes a copy of the spec and its placement. The agent checks
that snapshot, keeps children with unchanged slots and starts a candidate
for the first changed slot. Fork, pipe redirection and exec establish
ownership. The worker binds a loopback socket and announces its port.

A successful GET probe lets the agent publish the replacement. The proxy
refreshes eligible ports off the event loop, counts new exchanges against
the new set and retains old active counts. Only when the old port has gone
from both sets does the agent have evidence to stop that worker early.
It sends TERM, escalates if necessary and collects the exit. Without a fresh
acknowledgement the fallback waits nine seconds. Repeat for the next slot.

The CLI, controller, agent and proxy read different snapshots. There is
no transaction containing a socket write, a process exit and a database
commit. The tests therefore check the externally observable consequences
of each step. [The final run](045-perf-final.md) separates replacement
during a rollout from killing a worker mid-request.

**Reasoning question.** After a leader election, the PID set looks right
but a scale request never starts another worker. Which term, desired-state,
placement and capacity evidence would you inspect, in what order?
