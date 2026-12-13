# 021 — Stream fixed and chunked HTTP bodies in bounded pieces

Feed the reader a size of 3, the bytes abc, a terminating zero chunk and
the word next. The consumer must leave next for the following message.

After [header parsing](020-explain-headers.md), `framing.py` lines 44–50
recognize chunked mode, read a CRLF-terminated size and convert validated
hexadecimal. Lines 51–53 copy a nonempty payload through the fixed-length
branch. Recursion is one level deep. Lines 54–59 verify the delimiter, emit
a canonical final chunk, honor output backpressure and stop at zero.
Chunk extensions and trailers are outside this subset. Lines 60–69 read
until EOF for an unspecified response length, or exactly the promised bytes
in pieces of at most 16 KiB. An early EOF raises an error for fixed lengths.
A request with no framing must pass zero here.

In `test_framing.py` lines 10–18 build a real stream reader and a recording
writer. Lines 19–25 compare writes in order, consume next separately and
ask for one more byte after EOF to exercise the failure case.

**Question.** Why would reading a full 16 KiB for the last three bytes
risk consuming bytes from a second response?

## Revisit this version

This change follows `7cd7222`. Use `git log -1 --diff-filter=A -- explanations/021-explain-bodies.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](021-perf-bodies.md)
