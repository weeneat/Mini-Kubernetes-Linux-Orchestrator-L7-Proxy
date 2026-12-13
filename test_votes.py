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
