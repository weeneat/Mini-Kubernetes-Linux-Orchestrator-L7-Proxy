import json
import os
import time

from minikube_py.cli import specs
from minikube_py.controlplane.scheduler import place
from minikube_py.controlplane.votes import majority, prepare


def initialize(db):
    prepare(db)
    db.execute("""CREATE TABLE IF NOT EXISTS decision(
        id INTEGER PRIMARY KEY, term INTEGER, leader INTEGER, pid INTEGER,
        updated REAL, services TEXT, plan TEXT)""")


def publish(db, term, leader):
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not majority(db, term, leader):
            return False
        services = specs(db)
        placement = place(services, [(100, 256)] * 10)
        rows = [[name, slot, bucket] for (name, slot), bucket in placement.items()]
        db.execute("REPLACE INTO decision VALUES (1,?,?,?,?,?,?)",
                   (term, leader, os.getpid(), time.monotonic(), json.dumps(services), json.dumps(rows)))
        return True


def read(db):
    with db:
        db.execute("BEGIN")
        row = db.execute("SELECT term,leader,updated,services,plan FROM decision").fetchone()
        if not row:
            return None
        term, leader, updated, raw, plan = row
        if not 0 <= time.monotonic() - updated < 1 or not majority(db, term, leader):
            return None
        services = json.loads(raw)
        if services != specs(db):
            return None
        return services, {(n, i): b for n, i, b in json.loads(plan)}
