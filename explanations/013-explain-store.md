# 013 — Persist the desired replica count

Start with a fresh database, apply the three-replica demo, scale to two and
try to scale to −1. A fresh status process should still print two.

In `cli.py` lines 1–7 import argument, file and storage tools and the
[validator](012-explain-spec.md). Lines 10–13 open a database and ensure
each service name identifies one JSON document. Lines 15–16 read and decode
all rows. This is cheap for a handful of services and grows with the store.

Lines 18–20 parse apply input before taking a write lock. Lines 21–26 begin
an immediate transaction so two writers cannot read and overwrite the same
old value concurrently. Scaling modifies just the replica count and validates
again. Line 27 binds the two values as SQL parameters. Leaving the block
commits or rolls back if validation or writing fails. SQLite supplies local
locking and recovery, but the database still shares the host's failure domain.

Lines 30–39 configure the file argument and three actions. Lines 40–46 close
the connection after printing a sorted snapshot, or turn expected input
errors into command failures. Lines 49–50 avoid running the CLI on import.
Here status means requested state. Workers have not yet started.

**Question.** What could happen if scale read the row before taking the
write lock and apply changed its version in the meantime?

## Revisit this version

This change follows `6e04fac`. Use `git log -1 --diff-filter=A -- explanations/013-explain-store.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](013-perf-store.md)
