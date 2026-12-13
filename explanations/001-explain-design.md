# 001 — Why does a worker return its PID?

At revision `77c760d`, imagine requesting three copies of a service.
Workers 101, 102 and 103 start. Only 101 and 103 pass their readiness checks.
The design calls for three running workers and two possible destinations
for the next request. Starting a fourth worker just because 102 is warming
up would confuse a routing decision with a process count.

## Follow the planned request

1. The CLI saves the requested count in SQLite. A controller that takes over
   later can recover that count from the same host.
2. The elected controller compares the count with the node agent's inventory.
   The agent owns the workers so a change of leader can leave them running.
3. The proxy accepts a request at one stable address and picks a ready worker.
   If the response contains 103, we can tell who served it. A fixed response
   like `OK` would look identical even if every request went to 101.
4. If 102 exits, the inventory drops to two. The controller can now ask the
   agent for a replacement. Losing the entire host would stop all three
   controllers and the shared store together.

`git ls-tree -r --name-only 77c760d` lists the brief, `DESIGN.md`, the
learning rules in `AGENTS.md` and the evidence log in `PROGRESS.md`.
This was a design exercise. There was no Python code or application system
call to trace. [Performance record](001-perf-design.md)

**Reasoning question** If every response contains 101, what would you check
before concluding that the proxy's selection logic is broken?
