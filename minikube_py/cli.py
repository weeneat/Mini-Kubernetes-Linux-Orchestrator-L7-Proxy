import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from minikube_py.controlplane.spec import validate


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
        if args.action == "scale":
            spec = specs(db)[args.name]
            spec["replicas"] = args.count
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="cluster.db")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("apply").add_argument("file", type=Path)
    scale = actions.add_parser("scale")
    scale.add_argument("name")
    scale.add_argument("count", type=int)
    actions.add_parser("status")
    args = parser.parse_args()
    with closing(connect(args.db)) as db:
        try:
            if args.action != "status":
                update(db, args)
            print(json.dumps(status(db), indent=2, sort_keys=True))
        except (ValueError, KeyError, OSError) as error:
            parser.error(str(error))


if __name__ == "__main__":
    main()
