# 028 — Wait for proxy withdrawal before stopping a replica

The agent removes port 8081 from the plan. A client is still reading a
response through that port. Immediately killing the worker could truncate it.

The CLI connection creates a traffic table keyed by service. The proxy runner
timestamps the start of refresh, updates routes, then unions eligible ports
with the keys of active counters. It writes that list using a separate
connection in a thread. A failed acknowledgement is retried next cycle.
This assumes one proxy process per service.

Agent.reconcile now calls retire for unwanted slots. Retire records the
service, process and monotonic time. The agent runner reads traffic before
reconciliation. Drain polls retiring workers, compares the proxy timestamp
with the retirement time and requires the port to be absent. It then stops
the worker and drops its entry. Nine seconds allows for the three-second
inventory expiry and five-second request deadline plus a margin. This
fallback can interrupt requests if the proxy stalls longer. Closing the
agent itself collects all remaining workers directly.

In test_drain the mock stays alive. An older empty snapshot fails the time
check. A fresh snapshot with 8081 fails the port check. Only a fresh empty
snapshot triggers termination.

**Question.** Why take the proxy timestamp before reading membership
instead of after committing the acknowledgement?

## Revisit this version

This change follows `6c9f2f8`. Use `git log -1 --diff-filter=A -- explanations/028-explain-drain.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](028-perf-drain.md)
