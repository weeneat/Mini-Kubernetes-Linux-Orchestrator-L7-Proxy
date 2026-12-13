# 007 — Reach two workers through one listener

Suppose Linux assigned ports 41375 and 46317 to PIDs 3232197 and 3232200.
A client sends an incomplete request and goes quiet. A second client must
still reach the first worker and a third should reach the second.

In `bench.py`, lines 1–10 import the event loop, readiness and time helpers,
cleanup stack, rotation iterator, [process functions](005-explain-shutdown.md)
and [proxy](006-explain-relay.md). Lines 49–50 enter the program.

Lines 35–40 create a PID-to-port dictionary and an exit stack. Each forked
worker gets a cleanup callback immediately. If the second launch fails,
the first still gets stopped. Lines 41–44 wait up to five seconds for pipe
readiness, convert the port and close the pipe. This assumes a complete
newline-terminated startup message. Lines 45–46 print the selector and
inventory and run the event loop. Startup uses blocking calls before traffic.

Lines 13–16 cycle through ports in insertion order and obtain one listener.
Lines 17–19 deliberately omit the final blank line on the slow socket.
Lines 20–22 start ten batches, each with an even count so rotation returns
to the first port. Lines 23–26 connect, send, wait at most two seconds for
the response and close. Lines 27–30 split headers from body, verify status
and PID, and print elapsed time. An HTTP error or a wrong destination fails
the run. Lines 31–32 close the slow connection on exit. The server context
closes the listener, then the exit stack stops and reaps workers in reverse order.

**Question.** If the first client's header read blocked the whole event loop,
which timeout would still be able to run on that same loop?

## Revisit this version

This change follows `fadffa1`. Use `git log -1 --diff-filter=A -- explanations/007-explain-two-workers.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](007-perf-two-workers.md)
