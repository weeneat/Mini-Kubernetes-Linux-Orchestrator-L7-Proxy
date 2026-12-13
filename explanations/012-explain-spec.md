# 012 — Validate service specifications

Take `demo.json` and change replicas from 3 to true. A naïve integer test
can read true as 1. That could silently reduce capacity.

In `spec.py` lines 1–9 require a decoded object and exactly the seven known
keys. A symmetric difference identifies missing and extra keys together.
Lines 10–12 limit service and version identifiers to 64 ASCII word characters,
dots and hyphens. Lines 13–17 require a nonempty argv with a real executable
name and reject embedded NULs, which exec cannot represent. The command is
trusted operator input. No shell parsing is needed.
Lines 18–20 accept a slash followed by visible ASCII to keep CR and LF out
of the probe request. Lines 21–24 check exact integer types and bounds.
Zero replicas stops the service. The 1,000 replica cap bounds plan size
per service. CPU is capped at one logical core and RAM at 65,536 MiB per
replica in this model. A valid request can still be pending.

In `test_spec.py` lines 1–6 mirror the demo. Lines 9–11 use a copy for the
zero case. Lines 13–18 vary one input at a time, so subtests identify which
invalid field slipped through. A typo must be rejected even if every
required field is also present.

**Question.** Why is a CPU request of 80% valid when the fullest remaining
bucket only has 50% free?

## Revisit this version

This change follows `4364d44`. Use `git log -1 --diff-filter=A -- explanations/012-explain-spec.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](012-perf-spec.md)
