import sqlite3
import unittest
from minikube_py.controlplane.votes import grant, majority, prepare


class ElectionTest(unittest.TestCase):
    def test_fencing(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        prepare(db)
        self.assertTrue(grant(db, 0, 1, 0))
        self.assertFalse(majority(db, 1, 0))
        self.assertTrue(grant(db, 1, 1, 0))
        self.assertTrue(grant(db, 1, 1, 0))
        self.assertFalse(grant(db, 1, 1, 2))
        self.assertTrue(majority(db, 1, 0))
        self.assertTrue(grant(db, 2, 2, 2))
        self.assertFalse(majority(db, 1, 0))
        self.assertFalse(grant(db, 2, 1, 0))

    def test_stale_decisions(self):
        from argparse import Namespace
        from pathlib import Path
        from minikube_py.cli import connect, status, update
        from minikube_py.controlplane.decision import initialize, publish, read

        db = connect(":memory:")
        self.addCleanup(db.close)
        initialize(db)
        self.assertIsNone(read(db))
        grant(db, 0, 1, 0)
        self.assertFalse(publish(db, 1, 0))
        grant(db, 1, 1, 0)
        self.assertTrue(publish(db, 1, 0))
        self.assertEqual(read(db), ({}, {}))
        update(db, Namespace(action="apply", file=Path("demo.json")))
        self.assertIsNone(read(db))
        self.assertTrue(publish(db, 1, 0))
        self.assertEqual(len(read(db)[1]), 3)
        self.assertEqual(status(db)["last_decision"]["leader"], 0)
        grant(db, 2, 2, 2)
        self.assertIsNone(read(db))
        self.assertFalse(publish(db, 1, 0))
