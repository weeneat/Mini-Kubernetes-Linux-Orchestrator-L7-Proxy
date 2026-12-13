# 026 — Suspend failing backends and admit one recovery probe

A backend replies 500, 200, 500, 200, 500. For two seconds the proxy
should avoid it. At the deadline let one caller test whether it recovered.

In [routing](023-explain-routing.md), monotonic time and five-entry deques
support one recent history and one optional retry deadline per port.
Membership changes discard departed histories. After the normal policy
choice, the candidate loop first tries that port, then other destinations.
A closed circuit admits traffic. An expired circuit admits a request only
with zero current users. Incrementing active before yielding prevents
two tasks from taking the same half-open slot. Exhaustion yields 503.

Finish releases active load, ignores departed ports and updates history.
An isolated successful probe clears history. A failed probe restarts the
cooldown. A full five-outcome window trips on three failures.
The relay initially assumes an upstream failure and classifies the response
at its status line. Client input errors do not count as backend failures.
This policy cannot distinguish every late body truncation from success.
The test fixes time, injects five outcomes, checks refusal, advances exactly
two seconds and verifies exclusivity before and after a successful probe.

**Question.** Why might allowing all queued requests through as soon as the
cooldown ends make recovery harder?

## Revisit this version

This change follows `28483fe`. Use `git log -1 --diff-filter=A -- explanations/026-explain-circuit.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](026-perf-circuit.md)
