# From a PID to a rolling Linux service

A client opens one port and sends a GET. Three worker processes can answer.
During an update all three PIDs change. During a controller election all
three should stay the same. The difference between those outcomes drove
the design of this single-host orchestrator.

This guide follows every commit on `main` in implementation order.
Each entry links to the detailed code walkthrough and performance record.
Use `git log --reverse --oneline main` to follow along. Retrieve one
historic source file with `git show e950aec:minikube_py/demo_svc/worker.py`
without disturbing the current checkout. Original signatures for the two
recredited setup commits remain on the local `backup/pre-codex` branch.

## Start with the observable results

In the [packaged Linux benchmark](explanations/043-perf-benchmarks.md),
the same interface exposed very different types of failure.

| What changed | What the client or kernel observed | Why it matters |
| --- | --- | --- |
| One incomplete request on a second socket | 900 timed requests reached both PIDs at 1,069 requests/s, no errors | The event loop continued serving a different connection. |
| Three workers rolled from v1 to v2 | 1,448 successful GETs, all three new PIDs reached | Readiness and withdrawal overlapped the generations. |
| A worker received SIGKILL | 5 failures in 1,189 attempts, recovery in 1.238 s | A stale route or an interrupted exchange can fail. |
| The leader received SIGKILL | 784 successful GETs, new decision in 492 ms, then scale-out | The agent retained the original workers during election. |
| A child tried to allocate 500 MiB | 10 kernel OOM kills under a 64 MiB cap, 10 successful sibling checks | The limit applied before exec, independently per group. |

The first four scenarios use a serial client on loopback. The memory test
uses a separate delegated user service. The [final test run](explanations/045-perf-final.md)
rechecked behavior after the operator commands changed. Exact rates vary.
The host denied user mapping. In a separate [Linux guest](explanations/046-perf-namespace-worker.md),
all ten launches served HTTP in four new namespaces and shut down on TERM.
In [four additional guests](explanations/048-perf-combined.md) the replica
also ran inside a limited cgroup and released it on shutdown.

## Where the state lives

```mermaid
flowchart TB
  CLI["Operator CLI"] -->|apply, scale, rollout| DB[("SQLite on one host")]
  subgraph Controllers["Three controller processes"]
    A["Voter 0"] <-->|UDP| B["Voter 1"]
    B <-->|UDP| C["Voter 2"]
    C <-->|UDP| A
  end
  Controllers <-->|"votes, spec, term and placement"| DB
  DB -->|"accepted plan or local spec"| Agent["Node agent"]
  Agent -->|"slot inventory and readiness"| DB
  Agent -->|"fork, exec, probe, signal, reap"| Workers["HTTP workers in optional cgroups"]
  DB -->|"ready ports"| Proxy["Asyncio proxy on epoll"]
  Proxy -->|"eligible and active ports"| DB
  Client["HTTP client"] <-->|"stable loopback endpoint"| Proxy
  Proxy <-->|"bounded header and body reads"| Workers
```

**Control path.** Three voters share SQLite. Heartbeats, timeouts and votes
choose a writer. The writer computes a complete placement from the specs.
The node agent compares that plan with the children it owns. This split
keeps process handles and wait statuses with their parent. The standalone
agent computes placement locally without requiring voters.

**Request path.** A proxy serves one named service. It reads a fresh view
of ready ports in another thread. The event loop parses and validates each
request, checks the client's budget, selects an eligible backend and streams
the response. The client connection closes after one exchange. A fully
delimited HTTP/1.1 upstream response can permit connection reuse.

**Resource path.** Ten modeled buckets constrain placement. Optional cgroups
enforce limits on real processes. Independent namespace setup needs host
permission. The three mechanisms address different problems. A service
can fit in a bucket while the host still lacks capacity for a surge.

## Implementation history

### 001 · Separate process ownership from routing

If three workers run and one is warming up, the proxy has two destinations.
Launching a fourth would confuse readiness with replica count. The design
gave the agent ownership of children and the proxy a view of ready workers.
A shared SQLite store keeps controller handoff simple at the cost of a
single host failure point. This commit defined the tests before any Python ran.

[Walkthrough for `77c760d`](explanations/001-explain-design.md) · [Performance](explanations/001-perf-design.md)

### 002 · Define a repeatable performance check

Two runs can execute the same bytecode and spend different amounts of time
waiting on sockets. The `perf` workflow pairs source and disassembly with
the revision, interpreter, workload and timing command. Checking the tree
confirmed that the first executable baseline still lay ahead.

[Walkthrough for `0936230`](explanations/002-explain-workflow.md) · [Performance](explanations/002-perf-workflow.md)

### 003 · Identify the worker answering each request

A fixed `OK` would conceal a proxy sending every request to one worker.
The demo returns its PID and announces a kernel-assigned loopback port,
so multiple copies can start without competing for a fixed port. One serial
client verified all 4,500 timed GETs at 3,044 requests/s using fresh connections.

[Walkthrough for `e950aec`](explanations/003-explain-worker.md) · [Performance](explanations/003-perf-worker.md)

### 004 · Launch and reap an owned child

Explicit `fork` and `exec` exposed a place to attach resource limits before
the worker starts. The parent closes its copy of the pipe writer so a failed
launch can produce EOF. Waiting for the exact PID preserved sibling statuses.
The worker exited on SIGTERM and a second wait failed as expected. Launching
and reaping the minimal command `/usr/bin/true` averaged 1.115 ms over 900 runs.

[Walkthrough for `982b823`](explanations/004-explain-process.md) · [Performance](explanations/004-perf-process.md)

### 005 · Bound the grace period for shutdown

A blocking wait could stall the agent if a worker ignored SIGTERM. Polling
with `WNOHANG` lets a cooperative child finish early. A monotonic deadline
triggers SIGKILL for a stubborn child. Sleeping between polls saves CPU
but can delay detection. With 30 ms of grace, nine forced exits averaged
30.634 ms through reaping.

[Walkthrough for `f82762f`](explanations/005-explain-shutdown.md) · [Performance](explanations/005-perf-shutdown.md)

### 006 · Relay one GET through a stable listener

The first proxy used asyncio to suspend a connection while its peer was slow.
It limited request headers, read responses in chunks of up to 64 KiB and
waited for output capacity. Closing each connection made EOF the response
boundary, at the cost of opening a new socket per request. With no ready
worker the listener returned 503. That path averaged 16.33 µs in memory.

[Walkthrough for `fadffa1`](explanations/006-explain-relay.md) · [Performance](explanations/006-perf-relay.md)

### 007 · Check routing while one client stalls

One client left its headers unfinished. A second sent 920 requests through
the same epoll listener and verified alternating worker PIDs on every reply.
The 900 timed requests reached 1,038 requests/s with zero errors. The client
implementation changed since step 003, so the difference between the two
rates cannot isolate the cost of the proxy.

[Walkthrough for `e327437`](explanations/007-explain-two-workers.md) · [Performance](explanations/007-perf-two-workers.md)

### 008 · Configure resource limits under a delegated cgroup

The sandbox lacked the required controllers. A dedicated systemd user service
provided a delegated subtree, where the manager moved to its own leaf before
enabling controllers for workers. Reading back CPU, memory, swap and task
limits caught configuration errors before launch. All 200 create, verify
and remove cycles passed. The 180 timed cycles averaged 566 µs.

[Walkthrough for `0d69863`](explanations/008-explain-cgroup.md) · [Performance](explanations/008-perf-cgroup.md)

### 009 · Verify that a memory failure stays local

The child joined its cgroup before exec so it could never start the program
outside its budget. A 500 MiB allocation in a 64 MiB group triggered SIGKILL.
The kernel's `oom_kill` counter established the cause. All ten trials also
got HTTP 200 from the original sibling PID. Launch through reaping averaged
87.60 ms after warm-up, including interpreter startup and allocation.

[Walkthrough for `079683a`](explanations/009-explain-oom.md) · [Performance](explanations/009-perf-oom.md)

### 010 · Test rootless namespaces separately

A disposable probe attempted to establish user, IPC, UTS and PID namespaces
before integrating them into the launcher. The host denied a write to
`/proc/self/setgroups`. A mock verified call order, leaving real namespace
creation unverified. The 8.41 µs measurement covers reading four existing
namespace IDs only.

[Walkthrough for `d5cfb6c`](explanations/010-explain-namespaces.md) · [Performance](explanations/010-perf-namespaces.md)

### 011 · Place replicas within capacity

The scheduler considers larger memory requests first, then picks the eligible
bucket with the least memory left, using CPU and bucket index to break ties.
This greedy rule avoids exhaustive search and can miss a feasible packing.
It forbids two copies of a service in one bucket. With two buckets, the third
API replica stayed pending. Planning all four replicas averaged 5.40 µs.

[Walkthrough for `4364d44`](explanations/011-explain-placement.md) · [Performance](explanations/011-perf-placement.md)

### 012 · Reject invalid service requests early

Python treats booleans as integers, so a loose type check could accept
`true` as a replica count. The validator requires exact integers, known
fields and a command argument list. This rejects typos at the cost of
requiring a schema update for each new field. Tests accepted scale-to-zero
and rejected seven malformed inputs. Checking a parsed spec averaged 4.04 µs.

[Walkthrough for `6e04fac`](explanations/012-explain-spec.md) · [Performance](explanations/012-perf-spec.md)

### 013 · Keep desired state across CLI invocations

After `scale demo 2`, an invalid scale to −1 failed and a fresh process still read 2. SQLite's `BEGIN IMMEDIATE` lets the CLI read, validate and replace a spec under one write transaction. Two concurrent writers editing a plain JSON file would need their own locking protocol. Applying the local demo spec averaged 140.40 µs with the database already open.

[Walkthrough for `a2e1b49`](explanations/013-explain-store.md) · [Performance](explanations/013-perf-store.md)

### 014 · Read worker output without waiting

A quiet worker could stall the agent on a blocking read. Each replica now reads a nonblocking pipe and keeps the latest 64 KiB, trading older diagnostics for bounded storage. In ten runs the agent recovered port 43000, retained the last 65,536 of 200,000 stderr bytes and reaped the child. Merging both streams assumes the port announcement arrives first.

[Walkthrough for `0a35947`](explanations/014-explain-replica.md) · [Performance](explanations/014-perf-replica.md)

### 015 · Distinguish readiness from liveness

A worker answering HTTP 503 can still respond to probes. Restarting it on every 503 could prolong an overload. The simulated probe removed it from traffic and requested replacement only after three consecutive timeouts beyond the startup grace period. The retry tests verified delays rising from one second to a 30-second cap.

[Walkthrough for `fdebef3`](explanations/015-explain-health.md) · [Performance](explanations/015-perf-health.md)

### 016 · Replace only the failed replica

When one of three workers died, the other two kept their PIDs. Tracking each replica by service and slot let the agent retry a missing slot without rebuilding the whole service. Nine measured recoveries averaged 1.185 seconds from SIGKILL to restored readiness, including the one-second backoff. These probes ran serially until step 040.

[Walkthrough for `89c2470`](explanations/016-explain-agent.md) · [Performance](explanations/016-perf-agent.md)

### 017 · Publish the agent's view of the cluster

The agent took an exclusive file lock to prevent duplicate supervisors and published one timestamped SQLite snapshot per pass. Readers could see an entire inventory together, at the cost of rewriting every slot each time. Scaling from three workers to one preserved the survivor's PID and port. Scaling to zero emptied the inventory.

[Walkthrough for `1b41a3f`](explanations/017-explain-inventory.md) · [Performance](explanations/017-perf-inventory.md)

### 018 · Refresh destinations behind one listener

The proxy moved database reads to a thread so a SQLite wait could leave the event loop free to relay traffic. Polling introduces a delay, and snapshots at least three seconds old lose eligibility. Across 36 requests to one port, clients saw three worker PIDs, then one, then HTTP 503 after scale-to-zero.

[Walkthrough for `d9727b6`](explanations/018-explain-discovery.md) · [Performance](explanations/018-perf-discovery.md)

### 019 · Verify the workers clients can reach

A desired count of three says little about which workers are ready. The CLI exposed observed inventory alongside the specification. The integration test waited for convergence, then compared the exact PIDs behind the proxy with those in the inventory. It also checked HTTP 503 at zero replicas. All ten tests passed in 3.951 seconds.

[Walkthrough for `098fce5`](explanations/019-explain-status.md) · [Performance](explanations/019-perf-status.md)

### 020 · Agree on where an HTTP message ends

A proxy and a worker can disagree about body boundaries when both a length and a transfer encoding appear. The parser rejects ambiguous framing and strips headers scoped to the current connection. That stricter subset also rejects duplicate lengths, even identical ones. Parsing the four-field example averaged 9.95 µs in memory.

[Walkthrough for `7cd7222`](explanations/020-explain-headers.md) · [Performance](explanations/020-perf-headers.md)

### 021 · Stream bodies in bounded pieces

Reading until EOF can consume the next message on a persistent connection. The relay follows declared lengths or chunk boundaries, copies up to 16 KiB of payload at a time and yields to a slow writer through `drain()`. Tests preserved trailing bytes and rejected premature EOF. Chunk extensions and trailers remained unsupported.

[Walkthrough for `62adf40`](explanations/021-explain-bodies.md) · [Performance](explanations/021-perf-bodies.md)

### 022 · Apply framing on both sides of the proxy

A POST reached its worker and the chunked reply reached the client. The relay tracked whether a response had begun so a late failure would close the stream instead of appending a second status line. A separate loopback run completed 900 measured GETs at 992.58 requests/s with zero failures.

[Walkthrough for `7ff55dd`](explanations/022-explain-framed-relay.md) · [Performance](explanations/022-perf-framed-relay.md)

### 023 · Choose between load and session affinity

Least-connections picked the idle worker. For sessions, a hash ring with 100 positions per port costs extra memory but avoids the widespread reassignment that changing a modulo divisor can cause. Removing one port moved exactly its 3,797 keys out of 10,000. The test establishes stability for surviving keys, with no guarantee of equal load.

[Walkthrough for `8819f2d`](explanations/023-explain-routing.md) · [Performance](explanations/023-perf-routing.md)

### 024 · Connect the routing policies to live requests

The listener now passes headers to the selected policy and releases each active count in a `finally` block. Releasing counts only on success would make a recovered worker look busy after failed requests. Six tests passed. The default round-robin path completed 900 measured GETs at 967.41 requests/s with zero failures. Concurrent least-connections performance remained unmeasured.

[Walkthrough for `84f4cf4`](explanations/024-explain-policies.md) · [Performance](explanations/024-perf-policies.md)

### 025 · Limit requests per client IP

At two requests per second, one client could send two immediately. The test rejected its next attempt at 490 ms and accepted it at 500 ms. Refilling tokens continuously avoids a burst at a fixed window boundary. Tracking only the 1,024 most recently used IPs bounds memory, but a returning evicted client gets a full bucket.

[Walkthrough for `28483fe`](explanations/025-explain-rate.md) · [Performance](explanations/025-perf-rate.md)

### 026 · Give a failing backend time to recover

Three failures in five results made the proxy skip a backend for two seconds. Reopening it to all waiting callers could overwhelm it again. The test admitted one recovery request, blocked a second and restored normal routing after success. Choosing and releasing a healthy backend among three averaged 1.92 µs.

[Walkthrough for `0f3eca5`](explanations/026-explain-circuit.md) · [Performance](explanations/026-perf-circuit.md)

### 027 · Reuse an upstream HTTP connection

Opening a fresh TCP connection per request avoids stale sockets but repeats the handshake. The proxy now retains one idle connection per eligible backend for two seconds after fully copying an explicitly framed HTTP/1.1 200 response that permits reuse. Two clients shared one upstream connection in all 50 fixture runs. A stale socket can still fail, and replaying a request could duplicate a write.

[Walkthrough for `6c9f2f8`](explanations/027-explain-pool.md) · [Performance](explanations/027-perf-pool.md)

### 028 · Wait for requests to finish before stopping a worker

Removing a worker from the plan can leave a response in flight. The agent waits for a fresh proxy report that omits the port from both eligible and active sets. The test kept the worker alive through a stale report and an active request. A nine-second fallback bounds the wait if the proxy disappears, at the risk of cutting off a stalled response.

[Walkthrough for `3d4b38c`](explanations/028-explain-drain.md) · [Performance](explanations/028-perf-drain.md)

### 029 · Replace one worker at a time

Launching three replacements together could double the memory requirement. The agent starts one candidate, keeps the old worker serving until the candidate is ready, then drains the old worker before continuing. This still requires spare capacity for one worker. The test showed that changing only the replica count left the existing slot alone, while changing the version started one candidate.

[Walkthrough for `e6df683`](explanations/029-explain-surge.md) · [Performance](explanations/029-perf-surge.md)

### 030 · Check the rollout from the client

A version label alone cannot prove that a replacement served traffic. The test required three new PIDs, no overlap with the originals and a response from each replacement. One serial loopback client completed 1,288 GETs with zero errors. Both versions ran the same demo command, so the test leaves application compatibility and concurrent load open.

[Walkthrough for `2739b7f`](explanations/030-explain-rollout.md) · [Performance](explanations/030-perf-rollout.md)

### 031 · Remember a vote across controller restarts

Two majorities of three must share a voter. If that voter forgets its choice after restarting, two candidates could win the same term. SQLite serializes the vote check and update. Reopening the database preserved the choice and blocked a conflicting vote. A newer term also invalidated the old majority. All controllers still depend on one database.

[Walkthrough for `af03192`](explanations/031-explain-votes.md) · [Performance](explanations/031-perf-votes.md)

### 032 · Reject outdated placements

A leader can retain its majority while an operator changes the replica count. The controller stores the input specifications with the plan so the agent can check both, along with the term, majority and one-second freshness limit. A three-slot publish and read averaged 90.38 µs in memory. The transaction protects the database snapshot, but later process launches can race another update.

[Walkthrough for `5cec8c5`](explanations/032-explain-decisions.md) · [Performance](explanations/032-perf-decisions.md)

### 033 · Elect a successor over loopback

Identical election deadlines could make peers campaign together. Each follower waits a random 350–650 ms for a heartbeat before trying to lead. Replies must match the current UDP round, and publication requires a majority. With no workers running, all ten leader replacements succeeded. The nine trials after warm-up averaged 426 ms from killing the leader to observing its successor's decision.

[Walkthrough for `1efc7e8`](explanations/033-explain-elections.md) · [Performance](explanations/033-perf-elections.md)

### 034 · Keep workers running between leaders

Treating a missing decision as an empty placement would stop healthy workers during an election. In controlled mode the agent keeps the last accepted plan until a valid replacement arrives, so new scale requests may wait. Tests distinguished an approved empty plan from an invalidated decision. Reading a valid three-slot plan averaged 28.61 µs in memory.

[Walkthrough for `714a6e4`](explanations/034-explain-controlled.md) · [Performance](explanations/034-perf-controlled.md)

### 035 · Verify failover while serving traffic

Healthy workers can keep answering even if the new leader cannot schedule work. The test therefore killed the leader, waited for a higher term from another process and requested a fourth worker. All five trials preserved the original three PIDs and reached a fourth, with 3,988 successful GETs. The four trials after warm-up averaged 419.68 ms from the kill to observing the new decision, including client polling.

[Walkthrough for `ae13ada`](explanations/035-explain-failover.md) · [Performance](explanations/035-perf-failover.md)

### 036 · Give the PID namespace its own supervisor

Running the application as PID 1 would make it responsible for reaping
orphaned children. The optional launcher adds a small init process to reap
children and forward SIGTERM. The host still denied the user mapping setup.
With only namespace entry mocked, 90 supervisor cycles running
`/usr/bin/true` averaged 3.50 ms. Successful namespace isolation remains unverified.

[Walkthrough for `1d22043`](explanations/036-explain-namespace-launch.md) · [Performance](explanations/036-perf-namespace-launch.md)

### 037 · Check namespace permission before starting the agent

Retrying every replica would turn one host permission failure into repeated
worker crashes. With `--namespaces`, the agent now runs the probe in a
separate process before opening SQLite. On this host it refused startup
without creating a database. Two tests verified that denial prevents a fork
and that only the parent returns, with its descriptor count unchanged.

[Walkthrough for `a52e2c0`](explanations/037-explain-preflight.md) · [Performance](explanations/037-perf-preflight.md)

### 038 · Measure traffic loss after an abrupt crash

A killed worker cannot drain existing requests. Five crashes caused 23
failed GETs in 5,843 attempts (0.394%). Recovery required observing all three
ready PIDs in responses, including both surviving workers. Four timed trials
averaged 1.291 s, including a one-second retry delay. Separately, three
512 MiB requests stayed pending because each bucket held only 256 MiB.

[Walkthrough for `d87f7a0`](explanations/038-explain-crash.md) · [Performance](explanations/038-perf-crash.md)

### 039 · Filter unavailable workers before choosing a route

An open circuit could win the least-connections comparison with zero active
requests. Falling back to the first available port then favored a busy worker.
The proxy now ranks eligible workers and skips unavailable entries on the
sticky hash ring. Both regressions passed after failing on the old code.
Selecting and releasing one of three ports averaged 2.13 µs.

[Walkthrough for `b3e3517`](explanations/039-explain-eligibility.md) · [Performance](explanations/039-perf-eligibility.md)

### 040 · Check readiness concurrently

Nine stalled probes could consume nine consecutive 250 ms timeouts before
the agent published a healthy peer. Running the probes concurrently uses
more sockets but overlaps those waits. A simulated batch with nine stalls
and one ready worker averaged 251.05 ms. This measures deadline handling
and cancellation, excluding real network traffic.

[Walkthrough for `1997070`](explanations/040-explain-probes.md) · [Performance](explanations/040-perf-probes.md)

### 041 · Wake the agent when a child exits

A crash just after a poll could go unnoticed through a 200 ms sleep.
SIGCHLD now wakes the loop through a nonblocking pipe. The ordinary
reconciliation code still collects exit statuses, avoiding competing waits
inside a signal handler. One live crash was observed after 4.62 ms.
The separate setup, launch, wake and reap test averaged 1.49 ms.

[Walkthrough for `289cbb5`](explanations/041-explain-events.md) · [Performance](explanations/041-perf-events.md)

### 042 · Keep a bounded log for each worker slot

Once the first line scrolls out of a log, a later line like `1234` can
look like a startup port. The worker monitor attempts discovery only once
and atomically replaces each slot's latest 64 KiB snapshot. The regression
test turned the buffer over twice without accepting a false port. Snapshots
averaged 156 µs on temporary storage. Without `fsync`, a power loss can
still erase recent output.

[Walkthrough for `6541372`](explanations/042-explain-logs.md) · [Performance](explanations/042-perf-logs.md)

### 043 · Run the scenarios together

One command launches separate temporary fixtures and records the host,
elapsed time and outcome of each scenario. Running the memory experiment
requires explicit `--oom` because it deliberately exhausts a worker's limit.
A single aggregate error rate would mix a planned transition with a process
that cannot drain. The table at the top keeps the results separate.

[Walkthrough for `2304853`](explanations/043-explain-benchmarks.md) · [Performance](explanations/043-perf-benchmarks.md)

### 044 · Change one version and test a leader loss

A version-only transaction preserves a concurrent scaling decision. The
fault-injection command checks the current term, process, module and
database before signaling the controller via a Linux PID descriptor.
The test used a private cluster. It reached the next decision in 365 ms
including CLI startup and client polling. The new rollout command produced
zero errors across 1,302 GETs in its own run.

[Walkthrough for `9511ea9`](explanations/044-explain-operator.md) · [Performance](explanations/044-perf-operator.md)

### 045 · Review the implementation and the evidence

This documentation commit added the guide and reconciled the design
with the actual code. Its own hash can be resolved with
`git log -1 --diff-filter=A --oneline -- IMPLEMENTATION.md`. All 32 tests
passed on CPython 3.14.4. A grammar check used Python 3.10 rules on all 36
Python files. Runtime compatibility on 3.10 still needs its own test run.

[Walkthrough for `7aac717`](explanations/045-explain-final.md) · [Performance](explanations/045-perf-final.md)

### 046 · Exercise a real namespace boundary and propagate SIGTERM

The development host denied UID mapping, so a disposable guest ran the
launcher under UID 1000. Recording the four namespace links from inside
the serving process connected them to the PID 2 response. The first test
exposed a bug that the earlier normal-exit check missed. Exiting with
−15 wrapped to 241. Both supervisors now translate a signal to 128 plus
its number, keeping ordinary exit values intact. All ten cycles passed.
Emulated startup times cannot predict native worker throughput.

[Walkthrough for `8bd1150`](explanations/046-explain-namespace-worker.md) · [Performance](explanations/046-perf-namespace-worker.md)

### 047 · Make the guest check repeatable

Changing host policy would have affected other applications. A temporary
initramfs instead gives QEMU just the runtime, dependencies and selected
sources. The guest drops privileges before it imports the application.
QEMU can return zero after a failed test, so the runner also reads the
unittest summary and the exit code from the serial console. All four boots
passed. Three timed runs averaged 27.43 seconds from setup through cleanup.

[Walkthrough for `0da7669`](explanations/047-explain-guest.md) · [Performance](explanations/047-perf-guest.md)

### 048 · Check both isolation mechanisms on the same replica

Separate probes could succeed even if the agent assigned resources to
the wrong process. Guest init delegated a fresh cgroup to UID 1000.
The replica launcher attached its child before exec so both descendants
inherited the limits. The test found the worker by its innermost PID in
procfs instead of trusting the order of cgroup members. Four fresh guests
verified four namespace changes, a PID 2 response, exit status 143 and
group removal. A complete boot and check averaged 28.35 seconds over three
timed runs. Locate this revision with
`git log -1 --diff-filter=A --oneline -- minikube_py/isolation/check_combined.py`.

[Walkthrough](explanations/048-explain-combined.md) · [Performance](explanations/048-perf-combined.md)

## What to inspect when something fails

| Symptom | First evidence | What to try next |
| --- | --- | --- |
| The requested count and running count differ | Compare `desired` with `inventory` and its timestamp in CLI status. | A null bucket means placement failed. Check memory, CPU and whether the service already uses every bucket. |
| A slot has a PID but never becomes ready | Inspect the first output line and readiness endpoint. | Confirm the command prints its port before logs and returns a complete header inside the probe deadline. |
| A client receives 503 | Check inventory age, ready ports and circuit state. | A worker can be live while unready. Repeated backend 5xx responses can also exclude a port. |
| A rollout stops after one replacement | Check whether the old port remains in the traffic row or the new process repeatedly exits. | Inspect the per-slot log, the 15-second readiness window and the nine-second drain fallback. |
| A controller disappears but traffic continues | Compare the last decision's term and PID with the live voters. | Verify a higher term and a successful scale. Traffic alone only proves that the agent still has a usable plan. |
| A child exits from SIGKILL | Read the worker group's memory.events before removal. | A positive OOM counter separates memory enforcement from deliberate fault injection. |
| A test spawns more processes than expected | Inspect parent PIDs, process groups and output growth. | Check every fork branch for exec or an explicit child exit. In step 036 an interrupted early benchmark left descendants writing a temporary file. The test group was stopped, its output discarded and the regression added in 037. |

## Limits and next experiments

1. **Exercise abnormal shutdown under isolation.** Check orphan reaping
   and cleanup after a forced supervisor exit. Step 048 tested ordinary
   TERM with both options in a guest. Repeat under native systemd
   delegation on a machine that permits user mappings before making
   native startup or density claims.
2. **Measure concurrent load and tail latency.** Sweep client concurrency,
   rate and body size. Record p50, p95 and p99, idle and peak file descriptors,
   CPU seconds and memory. The current benchmarks use one serial client
   and short local trials. A best batch is an optimistic reference. It does
   not establish the hardware's absolute throughput.
3. **Test controller and agent failures independently.** The agent, SQLite,
   proxy and host are single failure points. Killing the agent abruptly can
   leave children that a new agent does not own. Exercise host restart,
   stale snapshots, lost UDP traffic and failed writes before considering
   a replicated log or a multi-host design.
4. **Strengthen rollout coordination.** Reserve surge resources explicitly.
   Model multiple proxy acknowledgements per service and generation. A
   stalled rollout can block later services. The present timeout trades
   complete draining for eventual cleanup. Distinguish a slow client from
   an unreachable proxy when diagnosing timeouts.
5. **Tighten the local trust boundary.** Use trusted specs, databases, ports
   and peers. The proxy implements a limited HTTP subset, keeps no downstream
   connection pool and has no TLS termination. The election packets are
   unauthenticated. Avoid exposing these learning services to public traffic.

## Reproduce and study

Start with [the README](README.md), run `python3 -m unittest -v` and
`./bench.sh`, then compare the output with the [project record](PROGRESS.md).
For a useful debugging exercise, predict what happens to a single request
when a backend is removed between selection and the first response byte.
Repeat for a leader change and explain which process owns each socket.
