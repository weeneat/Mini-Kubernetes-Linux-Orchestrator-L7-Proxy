# 014 — Observe worker output without blocking

A worker announces 43000 on stdout, then writes 200,000 bytes on stderr.
If the supervisor waits for the exit first, a full pipe can prevent the
worker from ever reaching exit.

The optional merge flag in [spawn](004-explain-process.md) duplicates the
pipe writer onto descriptor 2 as well as 1. A worker must print the port
before either stream emits logs. In `replica.py`, lines 1–7 import process
tools. Lines 8–17 keep the spec, placement and monotonic start time, mark
the replica unready, launch it and switch the reader to nonblocking mode.

Lines 19–27 try one read, append any returned bytes, and parse a complete
first line only if it is a valid TCP port. The suffix survives trimming.
This is a bounded in-memory log. A busy child may still encounter backpressure
between polls. Lines 29–35 ask the kernel about this PID without waiting.
A collected exit triggers a final read and cleanup. The zero exit code
is a real exit and must be distinguished from None. Lines 37–45 handle
requested termination and release the pipe and optional cgroup.

**Question.** Why could checking `if replica.poll()` lose a clean exit?

## Revisit this version

This change follows `a2e1b49`. Use `git log -1 --diff-filter=A -- explanations/014-explain-replica.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](014-perf-replica.md)
