import asyncio
from functools import partial

from minikube_py.proxy.framing import copy_body, parse

HOST = "127.0.0.1"


def head(line, headers):
    fields = [k + b": " + v for k, v in headers]
    return b"\r\n".join([line, *fields, b"Connection: close", b"", b""])


async def exchange(client, reply, choose, state):
    line, headers, length, _ = parse(await client.readuntil(b"\r\n\r\n"))
    method, target, version = line.split(b" ")
    if method not in (b"GET", b"POST") or not target.startswith(b"/") or version != b"HTTP/1.1":
        raise ValueError("expected HTTP/1.1 GET or POST")
    hosts = [v for k, v in headers if k == b"host"]
    if len(hosts) != 1 or not hosts[0]:
        raise ValueError("expected one Host")
    port = choose()
    if port is None:
        reply.write(b"HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n")
        return
    state[0] = 502
    source, upstream = await asyncio.open_connection(HOST, port, limit=16384)
    try:
        upstream.write(head(line, headers))
        await upstream.drain()
        state[0] = 400
        await copy_body(client, upstream, length or 0)
        state[0] = 502
        status, fields, size, close = parse(await source.readuntil(b"\r\n\r\n"))
        protocol, code, *_ = status.split(b" ")
        if protocol not in (b"HTTP/1.0", b"HTTP/1.1") or not code.isdigit() or len(code) != 3 or not 200 <= int(code) <= 599:
            raise ValueError("unsupported upstream status")
        state[0] = None
        reply.write(head(status, fields))
        await reply.drain()
        if int(code) not in (204, 304):
            await copy_body(source, reply, size)
    finally:
        upstream.close()


async def handle(client, reply, choose, timeout):
    state = [400]
    try:
        await asyncio.wait_for(exchange(client, reply, choose, state), timeout)
    except (OSError, EOFError, ValueError, asyncio.LimitOverrunError, asyncio.TimeoutError) as error:
        if state[0] and not reply.is_closing():
            code = 504 if isinstance(error, asyncio.TimeoutError) else state[0]
            reply.write(head(f"HTTP/1.1 {code} Error".encode(), []))
    finally:
        reply.close()


async def listen(choose, port=0, timeout=5):
    handler = partial(handle, choose=choose, timeout=timeout)
    return await asyncio.start_server(handler, HOST, port, limit=16384)
