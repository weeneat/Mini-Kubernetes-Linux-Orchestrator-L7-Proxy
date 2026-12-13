import asyncio
from functools import partial

HOST = "127.0.0.1"

async def exchange(client, reply, choose):
    header = await client.readuntil(b"\r\n\r\n")
    line, _, _ = header.partition(b"\r\n")
    method, target, version = line.split(b" ")
    if method != b"GET" or not target.startswith(b"/") or version != b"HTTP/1.1":
        raise ValueError("expected HTTP/1.1 GET")
    port = choose()
    if port is None:
        reply.write(b"HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n")
        return
    source, upstream = await asyncio.open_connection(HOST, port)
    try:
        upstream.write(line + b"\r\nHost: localhost\r\nConnection: close\r\n\r\n")
        await upstream.drain()
        while chunk := await source.read(65536):
            reply.write(chunk)
            await reply.drain()
    finally:
        upstream.close()

async def handle(client, reply, choose, timeout):
    try:
        await asyncio.wait_for(exchange(client, reply, choose), timeout)
    except (ValueError, asyncio.LimitOverrunError):
        reply.write(b"HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n")
    except (OSError, asyncio.IncompleteReadError, asyncio.TimeoutError):
        pass  # The response may already have started.
    finally:
        reply.close()


async def listen(choose, port=0, timeout=5):
    handler = partial(handle, choose=choose, timeout=timeout)
    return await asyncio.start_server(handler, HOST, port, limit=16384)
