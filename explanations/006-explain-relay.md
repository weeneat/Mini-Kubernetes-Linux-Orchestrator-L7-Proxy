# 006 — Serve one GET per proxy connection

Send `GET / HTTP/1.1` followed by the headers and a blank line to a listener
with no ready workers. The client should get 503 immediately. Waiting for a
worker to appear would leave the connection consuming resources.

In `server.py` lines 1–4 choose asyncio, partial argument binding and loopback.
Start at 37–39. The server binds and listens, attaches a callback per accepted
connection and limits header reads to 16 KiB. Linux's default selector uses
epoll to resume tasks when sockets become readable or writable.

Lines 26–28 run one exchange with a five-second deadline. Lines 6–11 wait for
the complete header, isolate the request line and require an HTTP/1.1 GET
with an origin path. Lines 12–15 ask for a backend and send the 503 above
if none exists. Lines 16–19 connect to a chosen port without blocking, pass
the request line with a local Host header and ask the worker to close.
Lines 20–24 copy up to 64 KiB per read until EOF, respect write backpressure,
and close the backend even during cancellation. Lines 29–34 send 400 for bad
input and close the client on timeout, EOF or network failure. Sending another
status after a partial reply could corrupt it. Early failures can yield no
response in this first version. Request bodies and other headers are omitted.

In `test_proxy.py` lines 1–6 create an isolated event loop. Lines 7–8 ask
Linux for a port, then connect to the actual bound address. Lines 9–11 send
a complete request, allow one second for the response and close the client.

**Question.** Why would an upstream connection that stays open prevent this
loop from knowing when to finish, even if it received the entire body?

## Revisit this version

This change follows `f82762f`. Use `git log -1 --diff-filter=A -- explanations/006-explain-relay.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](006-perf-relay.md)
