import re

TOKEN = re.compile(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+")
HOP = {b"connection", b"keep-alive", b"te", b"trailer", b"proxy-connection",
       b"proxy-authenticate", b"proxy-authorization"}


def parse(raw):
    """Return first line, validated end-to-end fields, body size and close flag."""
    if len(raw) > 16384 or not raw.endswith(b"\r\n\r\n"):
        raise ValueError("invalid header block")
    line, *fields = raw[:-4].split(b"\r\n")
    if not re.fullmatch(rb"[ -~]+", line):
        raise ValueError("invalid request or status line")
    headers = []
    tokens = set()
    length = None
    for field in fields:
        key, colon, value = field.partition(b":")
        if not colon or not TOKEN.fullmatch(key) or not re.fullmatch(rb"[\t -~\x80-\xff]*", value):
            raise ValueError("malformed field")
        key, value = key.lower(), value.strip(b" \t")
        if key == b"connection":
            tokens.update(part.strip() for part in value.lower().split(b","))
        if key in (b"upgrade", b"expect"):
            raise ValueError("unsupported HTTP negotiation")
        if key in (b"content-length", b"transfer-encoding"):
            if length is not None:
                raise ValueError("ambiguous body framing")
            if key == b"content-length" and value.isdigit() and len(value) <= 18:
                length = int(value)
            elif key == b"transfer-encoding" and value.lower() == b"chunked":
                length = "chunked"
            else:
                raise ValueError("unsupported body framing")
        headers.append((key, value))
    if tokens & {b"host", b"content-length", b"transfer-encoding"}:
        raise ValueError("invalid connection token")
    omit = HOP | tokens
    keep = [(k, v) for k, v in headers if k not in omit]
    return line, keep, length, b"close" in tokens


async def copy_body(reader, writer, length):
    if length == "chunked":
        while True:
            line = await reader.readuntil(b"\r\n")
            if not re.fullmatch(rb"[0-9a-fA-F]{1,16}\r\n", line):
                raise ValueError("invalid chunk size or unsupported extension")
            size = int(line, 16)
            if size:
                writer.write(line)
                await copy_body(reader, writer, size)
            if await reader.readexactly(2) != b"\r\n":
                raise ValueError("invalid delimiter or unsupported trailers")
            writer.write(b"\r\n" if size else b"0\r\n\r\n")
            await writer.drain()
            if not size:
                return
    while length is None or length > 0:
        if length is None:
            chunk = await reader.read(16384)
            if not chunk:
                return
        else:
            chunk = await reader.readexactly(min(16384, length))
            length -= len(chunk)
        writer.write(chunk)
        await writer.drain()
