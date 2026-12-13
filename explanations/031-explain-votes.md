# 031 — Persist one vote per controller and election term

In term 1 controller 0 votes for itself. Controller 1 grants the same
candidate a vote. Controller 2 then begins term 2. Should controller 0
still be allowed to publish its old plan?

In votes.py lines 1–6 create one row per voter and read the largest term,
starting at zero. Lines 9–14 serialize writers and reject older terms.
Lines 15–19 accept repeats for the same choice but cannot switch choices
within a term. A new term replaces the row inside a committed transaction.
Lines 22–25 count matching votes and require the highest known term.
Only configured voter identities 0, 1 and 2 will participate.

In test_votes.py lines 1–10 isolate one database and schedule cleanup.
Lines 11–19 exercise a single vote, a repeated grant, a conflicting choice,
a majority, a newer term and rejection of stale traffic. Two majorities of
three intersect in at least one voter. The shared store supplies durable
votes and fencing on one host. It cannot survive loss of the database.

**Question.** Why is a majority recorded an hour ago insufficient evidence
that two controllers can still communicate now?

## Revisit this version

This change follows `2739b7f`. Use `git log -1 --diff-filter=A -- explanations/031-explain-votes.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](031-perf-votes.md)
