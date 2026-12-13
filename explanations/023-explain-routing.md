# 023 — Select workers by load or a consistent hash ring

Assign session 42 to the first ring position at or after its hash.
If another worker disappears, this same position can still be selected.

In `routing.py` lines 1–7 use binary search, a counter and stable 64-bit
BLAKE2b values. Python's string hash can vary between interpreter runs.
Lines 10–16 store the policy, ports, outstanding work and rotating index.
Lines 17–23 rebuild a sorted ring only on membership changes. Each port
owns 100 positions to reduce imbalance. Port identity is stable only for
the lifetime of a listener.

Lines 25–30 handle an empty set and choose a round-robin candidate.
Lines 31–33 rotate tie order before minimizing active requests. Lines 34–36
look up X-Session and wrap past the final position. Missing keys fall back
to round robin. Lines 37–43 count active requests and remove zero counts
when a caller releases them. Every acquired port needs exactly one release.

**Question.** If a worker restarts on a different port, which session
assignments could change even though the worker count stays the same?

## Revisit this version

This change follows `7ff55dd`. Use `git log -1 --diff-filter=A -- explanations/023-explain-routing.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](023-perf-routing.md)
