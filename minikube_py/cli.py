import argparse
import json
import os
import signal
import time
import sqlite3
from contextlib import closing
from pathlib import Path

from minikube_py.controlplane.spec import validate
from minikube_py.controlplane.votes import majority


def connect(path):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS services(name TEXT PRIMARY KEY, spec TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS inventory(id INTEGER PRIMARY KEY, updated REAL, data TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS traffic(name TEXT PRIMARY KEY, seen REAL, ports TEXT)")
    return db

def specs(db):
    return {name: json.loads(data) for name, data in db.execute("SELECT name,spec FROM services")}

def update(db, args):
    if args.action == "apply":
        spec = validate(json.loads(args.file.read_text()))
    with db:
        db.execute("BEGIN IMMEDIATE")
        if args.action in ("scale", "rollout"):
            spec = specs(db)[args.name]
            if args.action == "scale":
                spec["replicas"] = args.count
            else:
                spec["version"] = args.version
            validate(spec)
        db.execute("INSERT OR REPLACE INTO services VALUES (?,?)", (spec["name"], json.dumps(spec)))


def status(db):
    row = db.execute("SELECT updated,data FROM inventory WHERE id=1").fetchone()
    decision = None
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='decision'").fetchone():
        last = db.execute("SELECT term,leader,pid FROM decision WHERE id=1").fetchone()
        if last:
            decision = dict(zip(("term", "leader", "pid"), last))
    return dict(desired=specs(db), last_decision=decision, updated=row[0] if row else None,
                inventory=json.loads(row[1]) if row else None)


def kill_leader(db, path):
    """Fault injection for a live controller belonging to this database."""
    with db:
        db.execute("BEGIN IMMEDIATE")
        leader = status(db)["last_decision"]
        if not leader:
            raise ValueError("no controller decision")
        if not majority(db, leader["term"], leader["leader"]):
            raise ValueError("outdated controller term")
        if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
            raise ValueError("leader injection requires Linux PID descriptors")
        stamp = db.execute("SELECT updated FROM decision WHERE id=1").fetchone()[0]
        if not 0 <= time.monotonic() - stamp < 1:
            raise ValueError("stale controller decision")
        pid = leader["pid"]
        handle = os.pidfd_open(pid)
        try:
            proc = Path("/proc") / str(pid)
            argv = (proc / "cmdline").read_bytes().split(b"\0")
            if (len(argv) < 8 or argv[1:3] != [b"-m", b"minikube_py.controlplane.controller"]
                    or argv[4] != str(leader["leader"]).encode()
                    or not (proc / "cwd" / os.fsdecode(argv[3])).samefile(path)):
                raise ValueError("controller identity mismatch")
            signal.pidfd_send_signal(handle, signal.SIGKILL)
        finally:
            os.close(handle)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="cluster.db")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("apply").add_argument("file", type=Path)
    scale = actions.add_parser("scale")
    scale.add_argument("name")
    scale.add_argument("count", type=int)
    rollout = actions.add_parser("rollout")
    rollout.add_argument("name")
    rollout.add_argument("version")
    actions.add_parser("kill-leader")
    actions.add_parser("status")
    args = parser.parse_args()
    with closing(connect(args.db)) as db:
        try:
            if args.action == "kill-leader":
                kill_leader(db, args.db)
            elif args.action != "status":
                update(db, args)
            print(json.dumps(status(db), indent=2, sort_keys=True))
        except (ValueError, KeyError, OSError) as error:
            parser.error(str(error))


if __name__ == "__main__":
    main()
