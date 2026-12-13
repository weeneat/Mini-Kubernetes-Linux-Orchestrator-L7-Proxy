# 004 — Who owns the child after exec?

Run `python3 -m unittest -v test_process` at `982b823`. Suppose a parent
with PID 4100 starts PID 4217. The new process runs the
[worker from 003](003-explain-worker.md), announces port 38219, and exits
on SIGTERM. The parent receives −15 and proves that it cannot collect the
same exit twice. The earlier HTTP test still checks the response. This test
isolates the process lifecycle.

Read `git show 982b823:minikube_py/agent/process.py | nl -ba` and
`git show 982b823:test_process.py | nl -ba`. Linux call names below describe
the expected path. The [performance report](004-perf-process.md) measures
launch and reap separately using a minimal executable.

## From one process to two

- **Test 1–7.** Import OS calls, descriptor readiness, signal names, the
  interpreter path, test helpers and the two functions under test.
- **Test 10–12.** The test runner invokes `ProcessTest.test_worker`. Pass
  the interpreter path and module arguments as a list. The explicit launcher
  exposes the descriptor and PID ownership that `Popen` managed in 003.
- **Process 1, 4–6.** Import `os` and define `spawn` with its return contract.
  `os.pipe()` asks Linux for a read end and a write end, say descriptors 3
  and 4. CPython normally uses `pipe2` with close-on-exec. A pipe allocation
  error propagates before there is a child.
- **Process 7–12.** `fork` creates a child with a copy of the parent's
  descriptor table and copy-on-write memory. Both processes now have
  references to both pipe ends. If creation fails, the parent closes both
  descriptors and re-raises the original OS error.
- **Process 13–16.** In the child, `fork` returned zero. Close 3, then
  `dup2(4, 1)` replaces standard output with a duplicate of the pipe writer.
  Descriptor 1 survives exec. Descriptor 4 retains its close-on-exec flag.
  This example assumes standard descriptors were open before launch.
- **Process 17–19.** `execvp` uses the supplied argument vector and searches
  PATH for a bare command name. Here the interpreter path leads directly
  to `execve`. Success replaces the program while keeping PID 4217. The old
  Python frame disappears, so its `finally` never runs. If redirection or
  exec fails, `_exit(127)` ends the child without flushing duplicated parent
  buffers or resuming the parent's test. A real program can also exit 127,
  so that status alone cannot diagnose an exec failure.
- **Process 20–21.** In the parent, `fork` returned 4217. Close 4 and wrap 3
  as a binary file. The caller owns that file and must eventually reap 4217.
  Scheduling can let the parent return before the child attempts exec.
  A PID alone therefore gives no proof of readiness.

## Collecting the result

- **Test 13–16.** The file context will close the reader. Enter a `try`,
  wait up to five seconds for readable output and parse the line as a port
  from 1 to 65535 inclusive. EOF is readable too. A failed launch can yield
  empty bytes and a conversion error. A port announcement checks startup
  without proving the service can handle a GET.
- **Test 17–19.** The `finally` block calls `kill(4217, SIGTERM)` and then
  `reap(4217)` even if the startup assertion fails. Sending a signal returns
  before the parent necessarily knows whether the worker has stopped.
- **Process 24–26.** `waitpid(4217, 0)` blocks for this specific child.
  Linux commonly implements this through `wait4`. The kernel retains an
  exited child's status until collection. Waiting releases that record.
  Discard the returned PID and decode the packed status. A normal exit
  produces its exit code. Termination by signal 15 produces −15.
  A child that ignores TERM can block this version indefinitely.
- **Test 20–22.** Verify the signal result, then try another wait with
  `WNOHANG`. A live child would yield `(0, 0)`. The reaped child yields
  the kernel error `ECHILD`, exposed as the expected `ChildProcessError`.

**Reasoning question.** Suppose the parent keeps descriptor 4 open and
the child fails exec before printing anything. What prevents the parent
from seeing EOF on descriptor 3, even after the child exits?
