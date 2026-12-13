import argparse
import asyncio
import json
import sqlite3
import time
from contextlib import closing
from itertools import cycle

from minikube_py.proxy.server import listen


def ready(path, name):
    try:
        with closing(sqlite3.connect(path, timeout=0.2)) as db:
            row = db.execute("SELECT updated,data FROM inventory WHERE id=1").fetchone()
    except sqlite3.OperationalError:
        return []
    if not row or not 0 <= time.time() - row[0] < 3:
        return []
    return [r["port"] for r in json.loads(row[1]) if r["name"] == name and r["ready"]]


async def serve(args):
    ports = []
    sequence = cycle(ports)

    def choose():
        return next(sequence, None)

    async with await listen(choose, args.port) as server:
        print(server.sockets[0].getsockname()[1], flush=True)
        while True:
            current = await asyncio.to_thread(ready, args.db, args.service)
            if current != ports:
                ports = current
                sequence = cycle(ports)
            await asyncio.sleep(0.1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("service")
    parser.add_argument("--db", default="cluster.db")
    parser.add_argument("--port", type=int, default=8080)
    try:
        asyncio.run(serve(parser.parse_args()))
    except KeyboardInterrupt:
        pass
