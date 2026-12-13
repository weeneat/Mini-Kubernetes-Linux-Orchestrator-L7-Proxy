# 022 — Forward framed requests and responses through the proxy

A client sends POST with Content-Length 3 followed by abc. In the new
`test_proxy.py` lines 13–24 the local echo worker reads those bytes and
sends one chunk containing abc followed by a zero chunk. The test checks
that the client receives the delimiters as well as the data.

In `server.py` lines 1–11 import [framing](020-explain-headers.md) and
rebuild a header block with one close directive. Lines 14–21 require an
origin path, GET or POST and one Host. Lines 22–30 choose and connect, or
send 503. Lines 31–34 stream the request body, treating absent framing as
zero, then parse the response. Lines 35–42 check the worker's status and
skip bodies for 204 and 304. A missing response length means copy until EOF.
Lines 43–44 close the upstream in all cases.

Lines 47–56 share a one-item error marker with the exchange under a deadline.
Bad input gets 400, upstream failures before response start get 502, and
timeouts get 504. Once the status is written a failure can only close the
connection. Lines 59–61 retain the bounded [listener](006-explain-relay.md).

**Question.** Why is EOF a useful delimiter for some responses but a bad
way to find the end of a GET that has no length?

## Revisit this version

This change follows `62adf40`. Use `git log -1 --diff-filter=A -- explanations/022-explain-framed-relay.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](022-perf-framed-relay.md)
