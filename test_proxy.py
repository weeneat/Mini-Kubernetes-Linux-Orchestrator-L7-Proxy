import asyncio
import unittest
from minikube_py.proxy.server import listen

class ProxyTest(unittest.IsolatedAsyncioTestCase):
    async def test_unavailable(self):
        async with await listen(lambda: None) as server:
            reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
            writer.write(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
            self.assertTrue((await asyncio.wait_for(reader.read(), 1)).startswith(b"HTTP/1.1 503"))
            writer.close()

    async def test_post(self):
        async def echo(reader, writer):
            await reader.readuntil(b"\r\n\r\n")
            body = await reader.readexactly(3)
            writer.write(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n3\r\n" + body + b"\r\n0\r\n\r\n")
            writer.close()
        async with await asyncio.start_server(echo, "127.0.0.1", 0) as backend:
            async with await listen(lambda: backend.sockets[0].getsockname()[1]) as proxy:
                reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
                writer.write(b"POST / HTTP/1.1\r\nHost: local\r\nContent-Length: 3\r\n\r\nabc")
                self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
                writer.close()
