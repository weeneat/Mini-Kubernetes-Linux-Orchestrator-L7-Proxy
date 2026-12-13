def prepare(db):
    db.execute("CREATE TABLE IF NOT EXISTS votes(voter INTEGER PRIMARY KEY, term INTEGER, choice INTEGER)")


def latest(db):
    return db.execute("SELECT COALESCE(max(term), 0) FROM votes").fetchone()[0]


def grant(db, voter, term, choice):
    """Record one durable vote per voter per term, allowing heartbeat repeats."""
    with db:
        db.execute("BEGIN IMMEDIATE")
        if term < latest(db):
            return False
        row = db.execute("SELECT term,choice FROM votes WHERE voter=?", (voter,)).fetchone()
        if row and row[0] == term:
            return row[1] == choice
        db.execute("REPLACE INTO votes VALUES (?,?,?)", (voter, term, choice))
        return True


def majority(db, term, candidate):
    count = db.execute("SELECT count(*) FROM votes WHERE term=? AND choice=?",
                       (term, candidate)).fetchone()[0]
    return count >= 2 and term == latest(db)
