# 020 — Validate HTTP framing and remove connection-specific fields

Consider a request advertising both length zero and chunked encoding.
The proxy needs one unambiguous rule before forwarding any bytes.

In `framing.py` lines 1–5 describe allowed field names and connection-only
headers. Lines 8–14 require the final blank line, a 16 KiB limit and a clean
first line. Lines 15–22 keep ordered pairs, validate field bytes and normalize
names and surrounding whitespace. Lines 23–26 collect extra connection-only
fields and reject protocol switches or expectations that require negotiation.
Lines 27–35 distinguish a numeric byte count, chunked framing and absence
of framing. Even two identical lengths are rejected in this subset.
Lines 36–41 keep repeated end-to-end fields in order, reject attempts to
hide framing or Host via Connection and return the peer's close preference.

In `test_framing.py` lines 1–7 a POST with competing delimiters must raise
ValueError before any body is handled. The parser is standalone in this step.

**Question.** Why could converting every header to a dictionary before
validation hide a conflicting length?

## Revisit this version

This change follows `098fce5`. Use `git log -1 --diff-filter=A -- explanations/020-explain-headers.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](020-perf-headers.md)
