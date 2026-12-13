# 034 — Keep the accepted placement during controller elections

Suppose the agent accepted three slots in term 4. A term 5 vote appears,
but no new leader has published yet. The next read returns None. Keep
the accepted slots so the data plane remains available during the gap.

In the agent runner the new import, flag and initialization prepare voting
tables and an empty pair of dictionaries. The controlled branch replaces
that pair only after the [decision checks](032-explain-decisions.md).
A valid pair of empty dictionaries is truthy as a tuple, so scaling to
zero still works. Standalone mode retains local scheduling. The existing
probe and restart loop keeps operating on the accepted plan. The CLI adds
the last term, ID and PID if present. This records history and cannot prove
a controller is still alive.

The new test establishes an empty database, tries a minority publication,
records a majority and verifies an empty plan. Apply changes the input,
so a fresh publication must precede the new three-slot read. A later
term then fences the old writer and reader.

**Question.** What would an agent do during every election if it treated
a missing decision as an instruction to remove all replicas?

## Revisit this version

This change follows `1efc7e8`. Use `git log -1 --diff-filter=A -- explanations/034-explain-controlled.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](034-perf-controlled.md)
