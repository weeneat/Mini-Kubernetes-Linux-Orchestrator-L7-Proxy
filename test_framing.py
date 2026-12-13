import unittest
from minikube_py.proxy.framing import parse

class FramingTest(unittest.TestCase):
    def test_conflict(self):
        with self.assertRaises(ValueError):
            parse(b"POST / HTTP/1.1\r\nContent-Length: 0\r\nTransfer-Encoding: chunked\r\n\r\n")
