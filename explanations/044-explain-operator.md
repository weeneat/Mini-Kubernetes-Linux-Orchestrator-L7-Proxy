# 044 — Expose version rollout and local leader fault injection in the CLI

With three workers running v1, ask the CLI for v2. Rewriting the entire
spec from an old local copy could undo a recent scale. The new rollout
branch takes the same immediate transaction as scale, reads the current
spec, changes only version and revalidates before replacing it.

The kill-leader action is an explicit local fault injection. Under a SQLite
write transaction it checks for a decision, a current majority, Linux PID
descriptor support and a timestamp under a second old. It opens a pidfd,
reads the controller's command line in procfs and checks the Python module,
controller index and database identity, resolving relative paths against
the controller's working directory. Only then does it send SIGKILL through
the descriptor. Finally closes the handle. A process that has already exited
cannot be replaced under that same handle by a newly allocated PID.

The parser adds both actions. The cluster tests now call the CLI for
the rollout and leader failure. Their controllers are private subprocesses
on temporary databases and loopback ports. Invoking kill-leader on an empty
database returned a command error before opening any process handle.

**Question.** What can change between checking a process command line
and sending a signal to an ordinary numeric PID?

## Revisit this version

This change follows `2304853`. Use `git log -1 --diff-filter=A -- explanations/044-explain-operator.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](044-perf-operator.md)
