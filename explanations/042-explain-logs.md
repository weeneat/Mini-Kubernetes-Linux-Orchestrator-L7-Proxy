# 042 — Persist the last 64 KiB per worker slot and protect port discovery

A child sends 65,536 nonnumeric bytes, then the line 1234. Once the first
buffer disappears, that line can look like an initial port announcement.
The agent must never route traffic to 1234 on that evidence.

Replica now tracks whether the original first line can still be a valid
port. The first newline or a sixth byte ends that opportunity. Trimming
the log never resets the flag. On new data, save_log writes the retained
suffix under a temporary directory on the same filesystem and replaces
the destination atomically. A write failure disables snapshots for this
worker and reports the error while the in-memory buffer continues.

The agent runner creates a private log directory next to the database.
Agent.launch derives the filename from the service and slot, passing the
same identity for ordinary starts and rollouts. This limits files by
historical slots, though deleting old services does not reclaim their logs.
Two generations of a slot may briefly write the same file.

Test_logs constructs a reader with a full invalid first block, a numeric
line and enough data to rotate again. Three drains must leave exactly
the last 65,536 bytes on disk and no discovered port.

**Question.** What could a reader observe if the writer truncated the
destination and then failed before finishing a snapshot?

## Revisit this version

This change follows `289cbb5`. Use `git log -1 --diff-filter=A -- explanations/042-explain-logs.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](042-perf-logs.md)
