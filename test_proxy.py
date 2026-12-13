import asyncio
import unittest
from minikube_py.proxy.server import listen
from minikube_py.proxy.routing import Routes

class ProxyTest(unittest.IsolatedAsyncioTestCase):
    async def test_unavailable(self):
        async with await listen(Routes()) as server:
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
            routes = Routes("least")
            routes.update([backend.sockets[0].getsockname()[1]])
            async with await listen(routes) as proxy:
                reader, writer = await asyncio.open_connection(*proxy.sockets[0].getsockname())
                writer.write(b"POST / HTTP/1.1\r\nHost: local\r\nContent-Length: 3\r\n\r\nabc")
                self.assertTrue((await asyncio.wait_for(reader.read(), 2)).endswith(b"3\r\nabc\r\n0\r\n\r\n"))
                writer.close()
                self.assertFalse(routes.active)

    def test_sticky_removal(self):
        routes = Routes("sticky")
        def assignments(ports):
            routes.update(ports)
            chosen = []
            for i in range(1000):
                port = routes.choose({b"x-session": str(i).encode()})
                chosen.append(port)
                routes.finish(port)
            return chosen
        before = assignments([8001, 8002, 8003])
        after = assignments([8001, 8003])
        self.assertEqual(set(before), {8001, 8002, 8003})
        self.assertTrue(all(a == 8002 or a == b for a, b in zip(before, after)))

    def test_refill(self):
        from unittest.mock import patch
        buckets = Routes(rate=2).buckets
        with patch("minikube_py.proxy.limits.monotonic", return_value=0) as clock:
            self.assertEqual([buckets.allow("a") for _ in range(3)], [True, True, False])
            self.assertTrue(buckets.allow("b"))
            clock.return_value = 0.49
            self.assertFalse(buckets.allow("a"))
            clock.return_value = 0.5
            self.assertTrue(buckets.allow("a"))

    def test_half_open(self):
        from unittest.mock import patch
        routes = Routes()
        routes.update([8001])
        with patch("minikube_py.proxy.routing.monotonic", return_value=0) as clock:
            for error in (True, False, True, False, True):
                routes.finish(routes.choose({}), error)
            self.assertIsNone(routes.choose({}))
            clock.return_value = 2
            self.assertEqual(routes.choose({}), 8001)
            self.assertIsNone(routes.choose({}))
            routes.finish(8001)
            self.assertEqual(routes.choose({}), 8001)
