# 025 — Apply a bounded token bucket per client IP

With rate two, a new IP can immediately send two requests. At 490 ms
it has earned 0.98 tokens and cannot send a third. At 500 ms it can.

In `limits.py` lines 1–8 choose a monotonic clock and a mapping ordered by
last use. Lines 10–15 bypass disabled limits, remove the old entry or start
full and add elapsed seconds times rate up to one second of capacity.
Lines 16–22 spend only whole tokens, refresh the timestamp, evict the least
recently used entry above 1,024 clients and return the decision. An evicted
client starts full on its next visit.

Routes owns one Buckets per listener. The runner parses a nonnegative integer
rate. The exchange checks the TCP peer address before selection and returns
429 when exhausted. A rejected request never increments active load.
The new refill test fixes time, exercises the first three calls and checks
a second client's independent budget before advancing the clock twice.

**Question.** What would happen at 500 ms if the rejection at 490 ms had
discarded the fractional credit?

## Revisit this version

This change follows `84f4cf4`. Use `git log -1 --diff-filter=A -- explanations/025-explain-rate.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](025-perf-rate.md)
