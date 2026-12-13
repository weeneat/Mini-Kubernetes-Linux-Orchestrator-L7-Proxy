# 024 — Use selectable routing policies in the live proxy

Two requests overlap. The first is waiting for a backend to write.
With least-connections enabled, the second should prefer a different idle
port until the first finishes.

In [the relay](022-explain-framed-relay.md), exchange now passes validated
headers to [Routes](023-explain-routing.md) and saves the acquired port.
Each handle call creates a fresh SimpleNamespace with an error marker and
a port. Its finally block releases exactly one selected port even after
a failed connect or timeout, then closes the client. The listener binds
the same Routes instance into every callback. Keeping counters local to
individual requests would hide the overlap.

In [the runner](018-explain-discovery.md) the policy argument selects round,
least or sticky. The refresh loop replaces membership without resetting
counters. [The benchmark](007-explain-two-workers.md) builds a default Routes
from its two demo ports. In test_proxy the empty case creates empty routes.
The POST test checks that active counts return to zero. The new assignment
helper routes and releases 1,000 keys before and after port removal, then
checks all ports participated and surviving assignments stayed fixed.

**Question.** How would a leaked counter after a failed connect bias
least-connections even once that backend is healthy?

## Revisit this version

This change follows `8819f2d`. Use `git log -1 --diff-filter=A -- explanations/024-explain-policies.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](024-perf-policies.md)
