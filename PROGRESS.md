# Project record

## 001 — Design and repository setup

- Completed the single-host design, component responsibilities, and acceptance checks.
- Verify this milestone with `git show --stat ':/Record the orchestrator design'`.
- Résumé draft (design work) — Designed a Python process orchestrator for Linux and defined tests for worker isolation, controller failover, and HTTP availability during rolling updates.
- Implementation and benchmark results are pending. Next commit: serve a worker PID over loopback HTTP and verify the response.

## 002 — Performance walkthrough command

- Registered standalone `perf` for performance analysis and Python disassembly.
- `git ls-files '*.py'` returned no paths. The loopback worker is still the next implementation commit.
