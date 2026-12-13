# 041 — Wake the agent on child exit without reaping in signal handlers

A worker exits just as the agent finishes publishing a snapshot. Waiting
the full 200 ms would delay detection. Waking the agent lets its normal
ownership loop collect the exact child.

In events.py lines 1–10 create a nonblocking close-on-exec pipe. Lines
11–12 save the previous handler and direct Python's low-level signal
notifications to the writer. No handler calls waitpid. Lines 14–18 wait
for readability or a timeout, consume available bytes and indicate a wake.
Notifications can coalesce. One byte is enough because the next iteration
checks every worker. Lines 20–26 restore the process-wide settings before
closing the descriptors.

Agent.run enters this context before the agent and replaces sleep with
the interruptible wait. The new process test verifies an empty initial
pipe, a wake after a short command, a zero exit collected by the caller
and restoration of the previous signal handler.

**Question.** If three children exit during one probe batch, why must the
agent still check every child even if it reads only one signal byte?

## Revisit this version

This change follows `1997070`. Use `git log -1 --diff-filter=A -- explanations/041-explain-events.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](041-perf-events.md)
