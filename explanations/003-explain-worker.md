# 003 — Which process answered the GET?

Run `python3 -m unittest -v test_worker` at `e950aec`. Imagine Linux assigns
the child PID 4217 and port 38219. The child writes `38219\n` to a pipe.
The parent connects to `127.0.0.1:38219`, sends `GET /`, and expects status
200 and exactly five bytes, `4217\n`. The port tells the client where to
connect. The PID tells it which process answered.

Read the numbered source with `git show e950aec:minikube_py/demo_svc/worker.py | nl -ba`
and `git show e950aec:test_worker.py | nl -ba`. The Linux calls below describe
the expected CPython path. The [measurements and bytecode](003-perf-worker.md)
come from the actual run.

## Starting the two processes

- **Test 1–7.** Import readiness polling, child management, the interpreter
  path, a clock, test assertions, an HTTP client and a filesystem path type.
- **Test 9–12.** The test runner finds `WorkerTest.test_pid`. The argument
  list runs the worker as a module with the same interpreter and no shell.
  `Popen` creates a pipe and starts the child with its standard output on
  the write end. The parent gets a readable file and the child's PID.
  The context manager closes its streams and waits for exit on the way out.
- **Worker 1–6, 14–15.** Import the OS interface and HTTP classes. Define
  a request handler using the library's parser and method dispatch.
  `log_message` accepts the library's format string and arguments. Its empty
  body avoids thousands of terminal writes during timing. That also hides
  useful diagnostics, including ordinary HTTP error logs.
- **Worker 17–18.** Only running the module starts a server. `socket`,
  `bind` and `listen` establish a TCP listener on loopback. Port zero lets
  Linux choose a free port without a race between checking and binding.
  The server retrieves the address with `getsockname`. The context manager
  closes the listener on normal exit or Python exception.
- **Worker 19–20.** `flush=True` pushes the decimal port and newline through
  the pipe now. A buffered print could leave the parent waiting while
  the worker waits for traffic. `serve_forever` polls for work, accepts a
  connection and runs one handler at a time. A slow client can hold it up.
- **Test 13–15.** A `try` protects cleanup. `select` waits up to five seconds
  for readable stdout. Index zero selects the readable list. `readline`
  reads the announcement and `int` parses it. Early exit can produce readable
  EOF and a conversion error. A partial line can still block after readiness.

## Following one request

- **Test 16–20.** The first field of `/proc/4217/schedstat` counts scheduled
  CPU nanoseconds for the worker's main thread. Reading that file opens,
  reads and closes it. Each batch records an initial CPU value and a monotonic
  wall clock. The inner loop runs 100 times for warm-up and 500 times for
  each of nine timed batches. The report excludes the first printed row.
- **Test 21–23.** Build a fresh client with a two-second socket timeout.
  `request` opens a socket, connects and sends the HTTP request. The client
  waits for the response. TCP can split a line across several reads.
- **Worker 6–7.** The handler reads the request line and headers from the
  accepted socket. For GET it calls `do_GET` regardless of path. `getpid`
  supplies 4217. Formatting appends the newline and ASCII encoding makes
  bytes that the socket can send.
- **Worker 8–12.** Queue the status line, standard server and date headers,
  plain-text type and byte count. `end_headers` adds the blank line and
  sends the headers. `wfile.write` sends the body. The library may need
  multiple socket sends. A disconnected client can cause a broken pipe.
  The default HTTP/1.0 response ends this connection.
- **Test 24–26.** Check status and read the body through the declared length.
  Comparing against the parent's independent copy of the PID catches a
  different worker's valid 200 response. Exit the response context and
  close the client socket before the next iteration.
- **Test 27–28.** Subtract the starting clock and read the CPU counter
  again. Print request count, elapsed nanoseconds and worker CPU nanoseconds.
  Elapsed time also covers client parsing, assertions and scheduling.
  Subtracting CPU time cannot isolate network latency.
- **Test 29–30.** Even on an assertion failure, `terminate` sends SIGTERM.
  Linux's default action ends this worker and closes its descriptors. The
  parent waits through `Popen` on context exit. A child ignoring SIGTERM
  could stall that wait.

**Reasoning question.** If a worker sends `Content-Length: 4` followed by
`4217\n`, which assertion fails, and what could happen to that fifth byte
if a later proxy reused the connection?
