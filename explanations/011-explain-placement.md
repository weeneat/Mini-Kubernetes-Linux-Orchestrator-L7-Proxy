# 011 — Place replicas within CPU and memory budgets

Two buckets have 256 and 192 MiB, each with one CPU. The database wants
128 MiB and 75% CPU. Three API replicas each need 64 MiB and 25% CPU.

In `scheduler.py` lines 1–5 copy the capacity list so the caller can reuse it,
make a separate set per bucket, and start an empty plan. Lines 7–11 sort
largest memory first, then CPU, then name to break ties. The database goes
first, even though API came first in the input. Lines 12–19 examine every
bucket for each replica. A candidate needs both budgets and cannot already
hold a copy of the same service. Lines 20–23 keep an explicit pending entry
when no candidate fits. Lines 24–28 choose the smallest memory remainder,
then idle CPU, then index. Record the placement, debit both budgets and
remember the name.

The database lands in bucket 1, leaving 64 MiB and 25% CPU. The first API
fills it exactly. The second uses bucket 0. A third would fit in bucket 0
but violate anti-affinity. This greedy method makes deterministic decisions
without searching every arrangement. It can miss feasible placements.

In `test_scheduler.py` lines 1–10 construct that example. Lines 11–15 check
the full plan and that the input stayed unchanged. Lines 17–19 verify that
one extra percentage point of CPU demand prevents placement despite free RAM.

**Question.** With identical service budgets, what would adding a third
bucket with 128 MiB and only 20% CPU change?

## Revisit this version

This change follows `d5cfb6c`. Use `git log -1 --diff-filter=A -- explanations/011-explain-placement.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](011-perf-placement.md)
