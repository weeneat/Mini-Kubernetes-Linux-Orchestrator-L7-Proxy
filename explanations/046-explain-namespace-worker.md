# 046 — Verify a namespaced HTTP worker and fix signal exit status

A worker replies to `GET /` with `2\n`. If the operator now sends TERM to
the supervisor, why did the old launcher report 241? Start with the process
tree, then follow the status back in the opposite direction.

```text
ordinary test process
└─ outer supervisor (the PID the agent would own)
   └─ namespace init (PID 1)
      └─ Python HTTP worker (PID 2)
```

## Follow the check

- In `check_namespaces.py`, lines 1–11 import the pipe, clock, process,
  signal, HTTP, assertion and namespace helpers. Lines 13–18 are a program
  passed to a fresh interpreter. It reads four links in `/proc/self/ns`,
  records local PID, parent PID, UID and GID, and flushes one JSON line.
  `runpy` starts the existing HTTP worker in that same process. A separate
  probe process would tell us little about the worker that binds the port.
- Lines 20–24 run the real launcher in a new session with a pipe for
  stdout. This check runs explicitly because the ordinary test suite must
  also work on systems that deny UID mapping. Permission errors fail this
  check and stay visible on stderr.
- Lines 25–32 wait up to 15 seconds for two newlines. One read may return
  half a record or both records. `select` waits for the kernel to report
  readiness, then `os.read` takes bytes directly from the pipe. EOF is
  readable too, so an empty read fails. The monotonic deadline covers both
  records, even when several reads are necessary.
- Lines 33–38 separate metadata from the port. PID 2 must have parent 1.
  Local IDs 0 and 0 are mapped to the invoking user's IDs outside. All
  four link names must exist and their targets must differ from those of
  the test process. No network namespace is requested, so loopback is shared.
- Lines 39–42 connect to that port with a timeout, send a GET and verify
  both status and exact PID bytes. The two context managers close the
  response and socket even on failure. Lines 43–48 signal only the outer
  supervisor, drain the pipe and wait for it. A stuck launcher triggers
  cleanup of the test's private process group.

## Trace the status through launch.py

Lines 15–37 enter the namespaces, fork PID 1, check that its parent still
exists, then fork and exec the worker. See [036](036-explain-namespace-launch.md)
for the pipe and parent-death signal. Both supervisors use lines 7–13.
The TERM handler forwards the signal to the direct child. `waitpid(-1, 0)`
can reap another child first, so the loop checks which PID exited.

For a SIGTERM death, `os.waitstatus_to_exitcode` returns −15. Passing −15
to `os._exit` retained only the low eight bits, giving 256 − 15 = 241.
The new branch converts negative codes to 128 − (−15) = 143. A normal
exit keeps its value, so the outer supervisor receives 143 and returns
143 at lines 21–23 and 39–40. This convention cannot distinguish a program
that deliberately exits 143 from one killed by TERM. The original wait
status would be needed for that distinction.

**Reasoning question.** If two isolated workers both return 2, which two
values in the node's inventory let you tell the workers apart?

## Revisit this version

This change follows `7aac717`. Use `git log -1 --diff-filter=A -- explanations/046-explain-namespace-worker.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](046-perf-namespace-worker.md)
