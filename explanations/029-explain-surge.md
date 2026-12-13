# 029 — Promote a single ready replacement before draining the old worker

Apply v2 to three v1 workers. Starting all three replacements immediately
could double memory pressure. Start just one candidate and keep its predecessor
serving traffic through the readiness check.

Agent initialization adds one candidate slot and a separate retry record.
Line 49 in node.py invokes roll after reconciling missing slots. Lines 51–60
inspect any existing candidate, back off after a crash, cancel a superseded
version and bound readiness waiting to 15 seconds. Lines 61–68 promote a
ready candidate by moving the predecessor to [retirement](028-explain-drain.md)
and resetting its slot health. If unready, keep waiting. Lines 69–76 avoid
another surge until the previous retirement and retry delay finish. Compare
all fields except replica count and refresh the virtual placement. This
assumes capacity for one extra worker beyond the modeled steady state.

The test creates a mocked v1 slot, verifies scale alone avoids launch, then
requests v2 and checks that only one launch occurs while the v1 slot remains.
An invalid update can stall subsequent services because the surge slot is
shared across the node.

**Question.** Why does replacing the inventory before the first successful
probe expose a gap even if the new process already has a PID?

## Revisit this version

This change follows `3d4b38c`. Use `git log -1 --diff-filter=A -- explanations/029-explain-surge.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](029-perf-surge.md)
