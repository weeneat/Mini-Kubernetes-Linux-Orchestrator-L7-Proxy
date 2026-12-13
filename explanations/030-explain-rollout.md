# 030 — Verify three-worker rolling replacement under continuous traffic

Three workers run version v1. Start a serial HTTP client and apply the same
command with version v2. If the agent simply changes the version label,
the original and replacement PID sets will overlap and the check will fail.

New imports in test_cluster support a background thread, CLI storage calls,
and context-managed cleanup. The original setup now yields the CLI and proxy
port from cluster so both tests can use clean independent databases.
The scale test keeps its earlier assertions.

Test_rollout creates a stop event plus samples and errors lists. The load
function times each new HTTP connection through the status check and PID
read. An exception is counted so a connection reset cannot disappear from
the result. The main thread checks three ready old PIDs, starts the load
thread, writes a temporary v2 spec and calls apply. Each 100 ms poll reads
the published inventory and checks for three ready v2 workers whose PIDs
have all appeared in the client samples. A ten-second limit catches a stalled
rollout. Finally signals and joins the thread. The disjoint-set assertion,
totals, full batches and empty error check describe this run.

**Question.** If samples came only from the last new worker, which assertion
would prevent the benchmark from claiming all three had served traffic?

## Revisit this version

This change follows `e6df683`. Use `git log -1 --diff-filter=A -- explanations/030-explain-rollout.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](030-perf-rollout.md)
