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
