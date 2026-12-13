import asyncio
from functools import partial
from types import SimpleNamespace

from minikube_py.proxy.framing import copy_body, parse

HOST = "127.0.0.1"


def head(line, headers, keep=False):
    fields = [k + b": " + v for k, v in headers]
    fields.extend([] if keep else [b"Connection: close"])
    return b"\r\n".join([line, *fields, b"", b""])


async def acquire(routes, port):
    if port in routes.idle:
        reader, writer, timer = routes.idle.pop(port)
        timer.cancel()
        if not reader.at_eof() and not writer.is_closing():
            return reader, writer
        writer.close()
    return await asyncio.open_connection(HOST, port, limit=16384)

async def exchange(client, reply, routes, state):
    line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
    method, target, version = line.split(b" ")
    if method not in (b"GET", b"POST") or not target.startswith(b"/") or version != b"HTTP/1.1":
        raise ValueError("expected HTTP/1.1 GET or POST")
    hosts = [v for k, v in headers if k == b"host"]
    if len(hosts) != 1 or not hosts[0]:
        raise ValueError("expected one Host")
    if not routes.buckets.allow(reply.get_extra_info("peername")[0]):
        reply.write(head(b"HTTP/1.1 429 Too Many Requests", []))
        return
    port = routes.choose(dict(headers))
    state.port = port
    if port is None:
        reply.write(b"HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n")
        return
    state.error = 502
    source, upstream = await acquire(routes, port)
    try:
        upstream.write(head(line, headers, keep=True))
        await upstream.drain()
        state.error = 400
        await copy_body(client, upstream, length or 0)
        state.error = 502
        status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
        protocol, code, *_ = status.split(b" ")
        if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit() or len(code) != 3 or not 200 <= int(code) <= 599:
            raise ValueError("unsupported upstream status")
        state.failed = int(code) >= 500
        state.error = None
        reply.write(head(status, fields))
        await reply.drain()
        if int(code) not in (204, 304):
            await copy_body(source, reply, size)
        if (protocol == b"HTTP/1.1" and not close and size is not None
                and int(code) == 200 and port in routes.ports and port not in routes.idle):
            timer = asyncio.get_running_loop().call_later(2, routes.discard, port)
            routes.idle[port] = source, upstream, timer
            upstream = None
    finally:
        if upstream:
            upstream.close()


async def handle(client, reply, routes, timeout):
    state = SimpleNamespace(error=400, port=None, failed=True)
    try:
        await asyncio.wait_for(exchange(client, reply, routes, state), timeout)
    except (OSError, EOFError, ValueError, asyncio.LimitOverrunError, asyncio.TimeoutError) as error:
        if state.error and not reply.is_closing():
            code = 504 if isinstance(error, asyncio.TimeoutError) else state.error
            reply.write(head(f"HTTP/1.1 {code} Error".encode(), []))
    finally:
        if state.port is not None:
            routes.finish(state.port, state.failed and state.error != 400)
        reply.close()


async def listen(routes, port=0, timeout=5):
    handler = partial(handle, routes=routes, timeout=timeout)
    return await asyncio.start_server(handler, HOST, port, limit=16384)
