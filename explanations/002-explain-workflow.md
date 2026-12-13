# 002 — What can a performance walkthrough prove?

Imagine sending the single word `perf` at revision `0936230`. Running
`git ls-tree -r --name-only 0936230` finds only the brief and three Markdown
files. The worker in [the design](001-explain-design.md) still exists only
on paper. There is no project bytecode, application system call or request
latency to inspect. [Performance record](002-perf-workflow.md)

## Read the change

`git diff 77c760d 0936230 -- AGENTS.md PROGRESS.md` shows two edits.
The first defines what a standalone `perf` message asks the assistant to do.
The second records the empty Python file list and names the worker as the
next step. Neither file installs a shell command.

1. Record the revision, local edits and Python version. A commit alone cannot
   identify uncommitted changes, and interpreter versions can emit different
   instructions for the same line.
2. Match source lines to `dis` output. For the planned worker, distinguish
   opening a listener once from formatting a PID for every request.
3. Measure a named workload. A worker can spend most of a quiet second asleep
   waiting for a connection. Elapsed time alone cannot tell us how much CPU
   the worker used, and counting Python instructions misses time in the kernel.
4. Save the command, observations and assumptions together so a later run
   can repeat the same experiment.

**Reasoning question** If two runs execute identical Python bytecode but one
takes twice as long, what would you measure to separate CPU work from waiting?
