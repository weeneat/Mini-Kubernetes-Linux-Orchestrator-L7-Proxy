# 039 — Apply routing policies only to eligible backends

Ports 8001 and 8002 have ten and one active requests respectively. Port
8003 is idle but has an open circuit. The old algorithm picked 8003 and
then fell back to the first port, 8001. That routed traffic to the busiest
worker.

The new choose code takes one monotonic reading and filters to closed
circuits and expired circuits with no outstanding probe. It returns None
when this list is empty. Rotation and minimum load both use that list.
Sticky routing binary-searches the full ring, then walks forward until a
node belongs to the eligible set. At least one node must qualify because
the ring and eligible ports share the same inventory.

Test_eligible_least recreates the ten-versus-one case and expects 8002.
Test_sticky_fallback compares 100 session keys on two rings. Temporarily
opening a port must give the same assignments as removing its virtual
nodes. Both tests originally returned 8001 when 8002 was required.

**Question.** Why is that second comparison stronger than just asserting
the proxy never returns 8003?

## Revisit this version

This change follows `d87f7a0`. Use `git log -1 --diff-filter=A -- explanations/039-explain-eligibility.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](039-perf-eligibility.md)
