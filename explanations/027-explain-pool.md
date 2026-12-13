# 027 — Reuse one idle HTTP connection per eligible backend

Two clients connect in sequence and request a one-byte response. The first
upstream connection can serve the second client if the proxy has consumed
exactly that byte and the server permits persistence.

Routes adds an idle dictionary. Discard removes a saved reader, writer
and timer, cancels expiry and closes the socket. Update discards departed
ports. In the relay, head now omits Connection close only on requests to
the backend. Acquire pops the idle entry, cancels its timer, rejects EOF
or a closing writer and otherwise reuses it. No saved connection means a
fresh nonblocking connect.

Only a completely copied HTTP/1.1 200 with explicit framing, no close
directive, continuing membership and a free idle slot qualifies for reuse.
A two-second timer expires the entry. Clearing the local writer transfers
responsibility to Routes so finally closes only sockets it still owns.
A stale connection can still fail on first use. The proxy does not replay
a POST that may already have been processed.

The new test server reads two requests in one callback and records its
writer twice. The clients connect separately, read a one-byte answer
within two seconds, and verify object identity before the test ends.
The single-threaded demo worker remains HTTP/1.0 so an idle connection
cannot monopolize its only request handler.

**Question.** Why would reusing a socket after a short body risk sending
the next client part of the previous reply?

## Revisit this version

This change follows `0f3eca5`. Use `git log -1 --diff-filter=A -- explanations/027-explain-pool.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](027-perf-pool.md)
