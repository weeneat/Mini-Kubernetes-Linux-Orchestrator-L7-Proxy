import unittest
from minikube_py.proxy.framing import parse

class FramingTest(unittest.TestCase):
    def test_conflict(self):
        with self.assertRaises(ValueError):
            parse(b"POST / HTTP/1.1\r\nContent-Length: 0\r\nTransfer-Encoding: chunked\r\n\r\n")


class BodyTest(unittest.IsolatedAsyncioTestCase):
    async def test_chunk_boundary(self):
        import asyncio
        from unittest.mock import AsyncMock, Mock, call
        from minikube_py.proxy.framing import copy_body

        reader = asyncio.StreamReader()
        writer = Mock(drain=AsyncMock())
        reader.feed_data(b"3\r\nabc\r\n0\r\n\r\nnext")
        await copy_body(reader, writer, "chunked")
        self.assertEqual(writer.write.call_args_list,
                         [call(b"3\r\n"), call(b"abc"), call(b"\r\n"), call(b"0\r\n\r\n")])
        self.assertEqual(await reader.readexactly(4), b"next")
        reader.feed_eof()
        with self.assertRaises(asyncio.IncompleteReadError):
            await copy_body(reader, writer, 1)
