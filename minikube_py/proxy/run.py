import argparse
import asyncio
import json
import sqlite3
import time
from contextlib import closing
from minikube_py.proxy.routing import Routes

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


def acknowledge(path, name, seen, ports):
    try:
        with closing(sqlite3.connect(path, timeout=0.2)) as db, db:
            db.execute("REPLACE INTO traffic VALUES (?,?,?)", (name, seen, json.dumps(ports)))
    except sqlite3.OperationalError:
        return  # Retry after the next membership refresh.


async def serve(args):
    routes = Routes(args.policy, args.rate)
    async with await listen(routes, args.port) as server:
        print(server.sockets[0].getsockname()[1], flush=True)
        while True:
            seen = time.monotonic()
            routes.update(await asyncio.to_thread(ready, args.db, args.service))
            held = list(set(routes.ports) | routes.active.keys())
            await asyncio.to_thread(acknowledge, args.db, args.service, seen, held)
            await asyncio.sleep(0.1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("service")
    parser.add_argument("--db", default="cluster.db")
    parser.add_argument("--rate", type=int, default=0, help="requests per second per IP")
    parser.add_argument("--policy", choices=["round", "sticky", "least"], default="round")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if args.rate < 0:
        parser.error("negative rate")
    try:
        asyncio.run(serve(args))
    except KeyboardInterrupt:
        pass
