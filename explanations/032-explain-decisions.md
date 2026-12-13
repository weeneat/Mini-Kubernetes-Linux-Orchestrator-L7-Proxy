# 032 — Fence placement decisions by term and service specification

A client scales the demo while a controller is about to write a three-slot
plan. The agent should reject that old plan once the scale has committed.

In decision.py lines 1–14 import [placement](011-explain-placement.md)
and [majority checks](031-explain-votes.md) and create one decision row.
Lines 17–24 lock writers before checking votes and reading the current
specs. Convert tuple keys to JSON triples. Lines 25–27 store term, leader,
PID, clock, complete input and result together. A newer term cannot commit
midway through this write.

Lines 30–36 start a consistent read and handle an empty decision table.
Lines 37–42 check the age against one second, recheck majority and compare
the full input with the latest desired state in that transaction. A valid
plan regains its tuple keys. This protects against stale observations at
read time. It cannot make the subsequent OS process changes transactional.

**Question.** If the current desired state is empty, why should the agent
distinguish a valid empty plan from a missing one?

## Revisit this version

This change follows `af03192`. Use `git log -1 --diff-filter=A -- explanations/032-explain-decisions.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](032-perf-decisions.md)
