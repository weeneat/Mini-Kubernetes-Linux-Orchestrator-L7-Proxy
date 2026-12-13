# 033 — Elect a controller with loopback heartbeats and majority votes

Suppose controller 1 stops receiving messages for 420 ms and its election
timer expires. In controller.py lines 1–12 import the vote and decision
stores and define a network-order packet containing a tag and two unsigned
64-bit numbers. Lines 14–19 check the three peers and randomize a deadline
so contenders usually start at different times.

Lines 20–25 advance the term after expiry and persist a self-vote. Lines
26–31 send a request to both peers about every 100 ms. A monotonic nonce
identifies this heartbeat round. Lines 32–37 wait at most 20 ms for UDP
and filter unexpected sender addresses, self messages and malformed sizes.
Lines 38–41 persist a grant, stop campaigning and echo the token. Lines
42–44 accept a reply to the current round and publish only with the
[majority check](032-explain-decisions.md). One reply plus a self-vote
can form a majority. Lines 46–50 bind this process's configured port.

This is a local election exercise using one shared SQLite database. It
assumes trusted loopback peers, has no replicated log and cannot recover
from losing the host. UDP packets can disappear or arrive late. Periodic
requests help with loss and a new term fences older decisions.

**Question.** Why can a measured election take less than 350 ms from
killing the leader when the shortest configured timeout is 350 ms?

## Revisit this version

This change follows `5cec8c5`. Use `git log -1 --diff-filter=A -- explanations/033-explain-elections.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](033-perf-elections.md)
