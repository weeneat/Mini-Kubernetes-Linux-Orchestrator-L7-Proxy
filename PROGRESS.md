# Project record

## Résumé draft

- Built a single-host Python orchestrator with SQLite desired state, Linux
  process supervision and three local controllers. Preserved all
  three worker PIDs through leader failover and scaled to four with 784
  successful loopback GETs during the test.
- Implemented an epoll-backed HTTP proxy with consistent hashing, circuit
  breakers and readiness-gated draining. Recorded zero failures in 1,448
  sequential GETs during a three-replica rollout.
- Enforced cgroup v2 resource limits and verified 10 isolated OOM kills under
  a 64 MiB cap while a sibling worker answered every post-failure probe.
- Combined four Linux namespaces with cgroup v2 limits in a rootless worker
  launcher. Verified HTTP service, signal propagation and cgroup removal
  in [four disposable Linux guests](explanations/048-perf-combined.md).

[The first three results](explanations/043-perf-benchmarks.md) come from one
local run. Abrupt worker death caused 5 failed requests in 1,189 attempts.
Keep those results separate from planned rollouts and controller failover.

## Evidence by feature

- Launched the actual replica under a one-CPU quota, 64 MiB memory cap,
  zero swap and a 16-task limit. Four guest runs found three processes
  per group, received HTTP 200 from PID 2 and verified removal after TERM
  ([048](explanations/048-perf-combined.md)). Separately, all ten launches in
  [046](explanations/046-perf-namespace-worker.md) checked ID mappings.

- Automated an unprivileged namespace check on a temporary Linux VM. Four
  boots passed and five synthetic failure transcripts were rejected
  ([047](explanations/047-perf-guest.md)). The résumé keeps the worker
  result because the VM timing measures test infrastructure.

- Fixed SIGTERM exit reporting from 241 to 143. Verified the worker ran as
  PID 2 with parent PID 1 in separate user, IPC, UTS and PID namespaces.
  The host denied user mapping. [046](explanations/046-perf-namespace-worker.md)
  records native supervision and emulated worker timings separately.

- Measured abrupt worker recovery under HTTP load with 23 failed GETs in 5,843 attempts across five crashes. Four timed replacements averaged 1.291 s including retry delay ([038](explanations/038-perf-crash.md)).

- Verified three-controller failover under load in five trials with 3,988 successful GETs, preserving all three worker PIDs and scaling to four through the successor. Mean observed failover was 420 ms over four timed trials ([035](explanations/035-perf-failover.md)).

- Implemented term-based majority election across three loopback controller processes. Observed ten successful leader replacements averaging 426 ms over nine timed trials ([033](explanations/033-perf-elections.md)).

- Delivered a readiness-gated rolling update across three Python workers, observing zero failures in 1,288 continuous loopback GETs and verifying traffic reached all replacement PIDs ([030](explanations/030-perf-rollout.md)).

- Verified two-client HTTP/1.1 upstream connection reuse in 50 local trials with a dedicated backend fixture ([027](explanations/027-perf-pool.md)).

- Implemented a 100-virtual-node-per-worker consistent hash ring. Removing one of three ports preserved all 6,203 session mappings assigned to the surviving ports in a 10,000-key check ([023](explanations/023-perf-routing.md)).

- Implemented bounded HTTP framing and verified fixed-length POST to chunked response forwarding. Measured 993 GETs/s over 900 local requests with zero errors ([022](explanations/022-perf-framed-relay.md)).

- Connected live SQLite inventory to an asynchronous proxy and verified one listener across 3→1→0 replica changes in 36 loopback checks ([018](explanations/018-perf-discovery.md)).

- Built a self-healing agent that preserved both healthy workers in 10 three-replica crash trials. Recovery averaged 1.185 s across nine timed trials with a one-second restart delay ([016](explanations/016-perf-agent.md)).

- Built a SQLite-backed Python CLI for validated service definitions and atomic replica-count changes ([013](explanations/013-perf-store.md)).

- Implemented deterministic best-fit decreasing placement with CPU and memory accounting, replica anti-affinity and explicit pending placements ([011](explanations/011-perf-placement.md)).

- Verified cgroup memory isolation across 10 attempts to allocate 500 MiB under a 64 MiB limit. Each triggered one OOM kill while the same sibling answered all 10 probes ([009](explanations/009-perf-oom.md)).

- Configured and verified cgroup v2 CPU, memory, swap and task limits in 200 delegated worker group cycles ([008](explanations/008-perf-cgroup.md)).

- Built an epoll-backed Python proxy and verified round-robin routing across
  two workers at 1,038 requests/s with zero errors in 900 timed local GETs
  while a separate client held an incomplete request ([007](explanations/007-perf-two-workers.md)).

- Built a Python HTTP worker and Linux loopback benchmark that verified
  4,500 timed responses at 3,044 requests/s with zero status or PID errors
  using one serial client and a fresh TCP connection per request ([003](explanations/003-perf-worker.md)).

- Implemented fork/exec worker startup and verified signal exit status and
  child reaping on Linux ([004](explanations/004-perf-process.md)), including
  SIGKILL escalation averaging 30.63 ms with a 30 ms grace period ([005](explanations/005-perf-shutdown.md)).

## Commit history

The signed originals remain on `backup/pre-codex`. Adding coauthor trailers
changed `04a855e` to `77c760d` and `a99e9c7` to `0936230`. Both tree diffs
were empty and `git verify-commit 77c760d 0936230` passed.

## 001 — Design and repository setup

- Completed the single-host design, component responsibilities, and acceptance checks.
- Verify this milestone with `git show --stat ':/Record the orchestrator design'`.
- [Performance record](explanations/001-perf-design.md) covers the design-only tree. Next came the performance workflow.

## 002 — Performance walkthrough command

- Registered standalone `perf` for performance analysis and Python disassembly.
- `git ls-files '*.py'` returned no paths. The loopback worker is still the next implementation commit.
- [Performance record](explanations/002-perf-workflow.md) covers the documentation change.

## 003 — Identify a worker over HTTP

- A kernel-assigned loopback port avoids collisions between concurrent workers.
  The child prints it after listening. A PID lets the test detect misrouting.
- `python3 -m unittest -v test_worker` passed in 1.578 s on Linux. All 100
  warm-up and 4,500 measured GETs matched the child PID and HTTP 200.
- [Timings and disassembly](explanations/003-perf-worker.md) show 3,044 requests/s,
  47.42% below the worker CPU model and 5.47% below the practical target.
- Next, launch this worker via fork/exec and confirm the parent can reap it
  with waitpid. Leave escalation and proxying to separate commits.

## 004 — Launch and reap a child

- Launch with fork and exec, redirect stdout to a pipe and wait for the exact
  child PID. This keeps one worker's exit status separate from its siblings.
- `python3 -m unittest -v test_process` passed in 0.070 s. The child returned a
  valid port, exited on SIGTERM and could not be reaped twice.
- [Benchmark and bytecode](explanations/004-perf-process.md) cover 900 measured
  launches of `/usr/bin/true` averaging 1.115 ms, 19.12% above the modeled
  floor and 3.45% above the short-run target. These timings exclude worker imports.
- Next, bound graceful shutdown and test escalation for an unresponsive child.

## 005 — Escalate and reap

- `python3 -m unittest -v test_process` passed both cases in 0.117 s.
  Polling with a monotonic deadline lets an ordinary child exit early.
  An unresponsive child received SIGKILL after 30 ms of grace.
- [Nine timed shutdowns](explanations/005-perf-shutdown.md) averaged 30.634 ms,
  2.11% over the ideal floor and 0.26% over the practical target.
  [Walkthrough](explanations/005-explain-shutdown.md) covers cleanup races.
- Next, relay a request through a nonblocking loopback proxy.

## 006 — Serve one GET per proxy connection

- `python3 -m unittest -v test_proxy` passed in 0.010 s. With no ready backend the listener returned 503. The in-memory path averaged 16.33 µs including event-loop dispatch.
- [Walkthrough](explanations/006-explain-relay.md) and [measurements](explanations/006-perf-relay.md).
- Next, check two real worker PIDs behind one port with a stalled client.

## 007 — Reach two workers through one listener

- `python3 -m minikube_py.bench` verified 920 alternating PID responses on EpollSelector while a partial request stayed open. The timed 900 reached 1,038 requests/s with zero errors. ExitStack stopped and reaped both workers.
- [Walkthrough](explanations/007-explain-two-workers.md) and [measurements](explanations/007-perf-two-workers.md).
- Next, validate the delegated cgroup path and limits before launching isolated workers.

## 008 — Create a bounded worker cgroup

- The delegated systemd run in the report passed 200 create, read-back and delete cycles. The 180 measured cycles averaged 566 µs. The sandbox rejected preparation with missing controllers.
- [Walkthrough](explanations/008-explain-cgroup.md) and [measurements](explanations/008-perf-cgroup.md).
- Next, attach a child before exec and verify memory isolation with a live sibling.

## 009 — Test memory enforcement with a sibling worker

- The delegated command in the report passed 10 of 10 trials. Each confirmed one kernel OOM kill and a successful GET from the original sibling PID. Mean launch-to-reap time after warm-up was 87.60 ms.
- [Walkthrough](explanations/009-explain-oom.md) and [measurements](explanations/009-perf-oom.md).
- Next, test the rootless namespace setup independently.

## 010 — Check rootless namespace prerequisites

- `python3 -m minikube_py.isolation.namespaces` returned exit 1 on this host with EACCES on /proc/self/setgroups. A mock checked mapping order. Reading the four existing IDs averaged 8.41 µs. Successful isolation remains unverified.
- [Walkthrough](explanations/010-explain-namespaces.md) and [measurements](explanations/010-perf-namespaces.md).
- Next, implement CPU and memory placement independently of host permissions.

## 011 — Place replicas within CPU and memory budgets

- `python3 -m unittest -v test_scheduler` passed two tests. Planning four replicas across two buckets averaged 5.40 µs. One API replica remained pending due to anti-affinity.
- [Walkthrough](explanations/011-explain-placement.md) and [measurements](explanations/011-perf-placement.md).
- Next, validate a JSON service spec before persistence.

## 012 — Validate service specifications

- `python3 -m unittest -v test_spec test_scheduler` passed four tests including seven malformed inputs. The demo matched the validated fixture. Validation averaged 4.04 µs.
- [Walkthrough](explanations/012-explain-spec.md) and [measurements](explanations/012-perf-spec.md).
- Next, persist specs and expose apply, scale and status via SQLite.

## 013 — Persist the desired replica count

- Using `python3 -m minikube_py.cli --db "$db"` with `apply demo.json`, `scale demo 2`, `scale demo -1` and `status` in order, the invalid update failed and a new process still read 2. Repeated local apply averaged 140.40 µs.
- [Walkthrough](explanations/013-explain-store.md) and [measurements](explanations/013-perf-store.md).
- Next, track the lifetime and output of agent-owned workers.

## 014 — Observe worker output without blocking

- Ten local child checks recovered port 43000, retained the last 65,536 of 200,000 stderr bytes and reaped exit code zero. A 4 KiB in-memory drain averaged 1.04 µs.
- [Walkthrough](explanations/014-explain-replica.md) and [measurements](explanations/014-perf-replica.md).
- Next, separate HTTP readiness from liveness and schedule restart delays.

## 015 — Separate readiness from restart decisions

- `python3 -m unittest -v test_health` passed all seven delay checks. Simulated HTTP 200, 503 and three timeouts produced ready, unready and replace respectively. Computing a capped retry averaged 390 ns.
- [Walkthrough](explanations/015-explain-health.md) and [measurements](explanations/015-perf-health.md).
- Next, reconcile actual child slots with the placement plan.

## 016 — Reconcile live workers with assigned slots

- The loopback recovery command in the report passed ten crash and scale-down cycles. Nine measured replacements averaged 1.185 s, including the first one-second backoff. Both healthy PIDs survived each crash.
- [Walkthrough](explanations/016-explain-agent.md) and [measurements](explanations/016-perf-agent.md).
- Next, connect a long-running agent to SQLite and publish inventory.

## 017 — Publish the running inventory

- `python3 -m minikube_py.agent.run --db PATH` with the CLI sequence below reported three, one and zero ready workers. PID 3271685 kept port 35289 until scale-to-zero. An in-memory three-slot snapshot averaged 15.42 µs.
- [Walkthrough](explanations/017-explain-inventory.md) and [measurements](explanations/017-perf-inventory.md).
- Next, route requests to the inventory of ready workers.

## 018 — Route to fresh ready workers

- The CLI, agent and proxy commands in README passed 36 loopback checks on port 41121 across scales 3, 1 and 0. The proxy returned three distinct PIDs, one retained PID, then 503. Reading a three-port snapshot averaged 151 µs.
- [Walkthrough](explanations/018-explain-discovery.md) and [measurements](explanations/018-perf-discovery.md).
- Next, expose live slot status in the CLI and retain a repeatable integration check.

## 019 — Compare desired and observed state through the CLI

- `python3 -m unittest -v test_cluster test_worker test_process test_proxy test_health test_spec test_scheduler` passed 10 tests in 3.951 s. Three-slot in-memory status averaged 9.28 µs.
- [Walkthrough](explanations/019-explain-status.md) and [measurements](explanations/019-perf-status.md).
- Next, parse and validate HTTP/1.1 message boundaries.

## 020 — Validate HTTP framing and remove connection-specific fields

- `python3 -m unittest test_framing` rejected ambiguous framing. Additional checks preserved a seven-byte length and recognized chunked encoding. Parsing a four-field header averaged 9.95 µs.
- [Walkthrough](explanations/020-explain-headers.md) and [measurements](explanations/020-perf-headers.md).
- Next, stream fixed and chunked bodies with bounded reads.

## 021 — Stream fixed and chunked HTTP bodies in bounded pieces

- `python3 -m unittest -v test_framing` passed two tests including preservation of trailing bytes and rejection of a short body. A three-byte chunk with simulated drains averaged 36.81 µs.
- [Walkthrough](explanations/021-explain-bodies.md) and [measurements](explanations/021-perf-bodies.md).
- Next, integrate request and response framing into the proxy.

## 022 — Forward framed requests and responses through the proxy

- `python3 -m unittest -v test_cluster test_proxy test_framing` passed five cases, including a POST with a chunked reply. The GET benchmark reached 992.58 requests/s with zero errors.
- [Walkthrough](explanations/022-explain-framed-relay.md) and [measurements](explanations/022-perf-framed-relay.md).
- Next, track the active load per backend and select a routing policy.

## 023 — Select workers by load or a consistent hash ring

- The Python routing check in the report moved only the 3,797 of 10,000 keys on the removed port. Least-connections chose the idle worker. One sticky selection plus release averaged 2.65 µs.
- [Walkthrough](explanations/023-explain-routing.md) and [measurements](explanations/023-perf-routing.md).
- Next, use the new policies in the live listener.

## 024 — Use selectable routing policies in the live proxy

- `python3 -m unittest -v test_cluster test_proxy test_framing` passed six tests. The default route handled 900 measured GETs at 967 requests/s with zero failures.
- [Walkthrough](explanations/024-explain-policies.md) and [measurements](explanations/024-perf-policies.md).
- Next, bound per-client admission and isolate repeatedly failing backends.

## 025 — Apply a bounded token bucket per client IP

- `python3 -m unittest -v test_cluster test_proxy` passed five tests. At two requests/s the next token arrived at 500 ms. A repeated bucket lookup and admission decision averaged 618 ns.
- [Walkthrough](explanations/025-explain-rate.md) and [measurements](explanations/025-perf-rate.md).
- Next, open a circuit after repeated backend failures.

## 026 — Suspend failing backends and admit one recovery probe

- `python3 -m unittest -v test_cluster test_proxy` passed six tests. Three failures in five opened a circuit and only one probe entered at two seconds. A healthy three-port selection and release averaged 1.92 µs.
- [Walkthrough](explanations/026-explain-circuit.md) and [measurements](explanations/026-perf-circuit.md).
- Next, reuse a limited number of healthy HTTP/1.1 backend connections.

## 027 — Reuse one idle HTTP connection per eligible backend

- `python3 -m unittest -v test_cluster test_proxy test_framing` passed nine checks. Two clients shared one backend connection in all 50 benchmark trials. Timed two-request fixtures averaged about 2.11 ms.
- [Walkthrough](explanations/027-explain-pool.md) and [measurements](explanations/027-perf-pool.md).
- Next, coordinate proxy withdrawal and in-flight request draining.

## 028 — Wait for proxy withdrawal before stopping a replica

- `python3 -m unittest -v test_cluster test_proxy test_drain` passed eight checks. A three-port SQLite acknowledgement averaged 262 µs.
- [Walkthrough](explanations/028-explain-drain.md) and [measurements](explanations/028-perf-drain.md).
- Next, surge one worker and promote it only after readiness.

## 029 — Promote a single ready replacement before draining the old worker

- `python3 -m unittest -v test_cluster test_drain` passed three tests. A count change preserved the worker and a version change created one candidate. Checking three existing slots averaged 2.02 µs.
- [Walkthrough](explanations/029-explain-surge.md) and [measurements](explanations/029-perf-surge.md).
- Next, exercise the full three-replica rollout under HTTP load.

## 030 — Verify three-worker rolling replacement under continuous traffic

- `python3 -m unittest -v test_cluster test_proxy test_drain` passed ten tests in 4.779 s. All three replacement PIDs served traffic, with zero errors in 1,288 GETs.
- [Walkthrough](explanations/030-explain-rollout.md) and [measurements](explanations/030-perf-rollout.md).
- Next, persist one controller vote per term before testing loopback elections.

## 031 — Persist one vote per controller and election term

- `python3 -m unittest test_votes` passed. A file-backed reopen rejected a second choice. A repeated in-memory vote averaged 6.72 µs.
- [Walkthrough](explanations/031-explain-votes.md) and [measurements](explanations/031-perf-votes.md).
- Next, derive a placement decision only from a majority in the current term.

## 032 — Fence placement decisions by term and service specification

- The in-memory check in the report rejected a minority, a changed spec and an older term. A full publish and read of three slots averaged 90.38 µs.
- [Walkthrough](explanations/032-explain-decisions.md) and [measurements](explanations/032-perf-decisions.md).
- Next, exchange election requests and heartbeat acknowledgements over loopback.

## 033 — Elect a controller with loopback heartbeats and majority votes

- The three-process command in the report passed ten leader replacements. Nine timed elections averaged 426 ms from SIGKILL to observing a newer decision.
- [Walkthrough](explanations/033-explain-elections.md) and [measurements](explanations/033-perf-elections.md).
- Next, consume only valid decisions in controlled agent mode.

## 034 — Keep the accepted placement during controller elections

- `python3 -m unittest test_votes` passed both election and decision checks. A valid three-slot read averaged 28.61 µs.
- [Walkthrough](explanations/034-explain-controlled.md) and [measurements](explanations/034-perf-controlled.md).
- Next, kill a live leader under traffic and scale through the successor.

## 035 — Verify controller failover and scaling during HTTP traffic

- The repeated failover command passed five trials with 3,988 successful GETs, preserving all original PIDs before scaling to four. Mean election observation after warm-up was 419.68 ms.
- [Walkthrough](explanations/035-explain-failover.md) and [measurements](explanations/035-perf-failover.md).
- Next, connect namespace isolation to child launch on compatible hosts.

## 036 — Launch optional namespace workers through a reaping init process

- `python3 -m minikube_py.isolation.launch /usr/bin/true` requires a host permitting user maps. EACCES prevented the real exec. With only namespace entry mocked, 90 timed supervisor cycles averaged 3.50 ms. Three additional cycles left the descriptor count unchanged.
- [Walkthrough](explanations/036-explain-namespace-launch.md) and [measurements](explanations/036-perf-namespace-launch.md).
- Next, fail startup explicitly when namespace permissions are unavailable and retain an exit regression test.

## 037 — Check namespace access before starting the agent

- `python3 -m unittest -v test_namespace` passed two regressions. On this host `python3 -m minikube_py.agent.run --namespaces` rejected startup before creating the database. The isolated parent-return check averaged 110.07 ms.
- [Walkthrough](explanations/037-explain-preflight.md) and [measurements](explanations/037-perf-preflight.md).
- Next, measure an abrupt worker crash while sending requests and check capacity overflow.

## 038 — Measure worker loss under load and verify pending capacity

- The repeated cluster command passed nine checks. Five abrupt crashes caused 23 failed GETs in 5,843 attempts. Four timed replacements averaged 1.291 s and preserved both healthy PIDs. Three 512 MiB requests remained pending.
- [Walkthrough](explanations/038-explain-crash.md) and [measurements](explanations/038-perf-crash.md).
- Next, exclude open circuits before comparing backend load.

## 039 — Apply routing policies only to eligible backends

- `python3 -m unittest test_proxy.ProxyTest.test_eligible_least test_proxy.ProxyTest.test_sticky_fallback test_proxy.ProxyTest.test_half_open` passed three cases. Both new tests failed before the change. A three-port least selection and finish took 2.13 µs on average.
- [Walkthrough](explanations/039-explain-eligibility.md) and [measurements](explanations/039-perf-eligibility.md).
- Next, bound the effect of slow readiness probes on healthy workers.

## 040 — Bound readiness checks with concurrent deadlines

- `python3 -m unittest -v test_cluster test_health test_drain` passed nine checks. A simulated batch with nine stalls and one ready replica averaged 251.05 ms.
- [Walkthrough](explanations/040-explain-probes.md) and [measurements](explanations/040-perf-probes.md).
- Next, wake a sleeping supervisor promptly for child exits.

## 041 — Wake the agent on child exit without reaping in signal handlers

- `python3 -m unittest -v test_cluster test_process` passed eight tests. The real crash was observed after 4.62 ms in this run. A signal setup, launch, wake and reap cycle averaged 1.49 ms.
- [Walkthrough](explanations/041-explain-events.md) and [measurements](explanations/041-perf-events.md).
- Next, retain bounded log snapshots and separate startup parsing from log rotation.

## 042 — Persist the last 64 KiB per worker slot and protect port discovery

- `python3 -m unittest -v test_cluster test_logs test_drain` passed eight checks, including two complete buffer turnovers. A 64 KiB snapshot averaged 156 µs on temporary storage.
- [Walkthrough](explanations/042-explain-logs.md) and [measurements](explanations/042-perf-logs.md).
- Next, package the repeatable scenarios behind one benchmark command.

## 043 — Run reproducible traffic and failure benchmarks with one command

- `./bench.sh --oom` passed on Linux. The proxy served 1,069 timed requests/s. The rollout had 0 errors in 1,448 GETs, failover 0 in 784 and an abrupt worker crash 5 in 1,189. All ten OOM checks passed.
- [Walkthrough](explanations/043-explain-benchmarks.md) and [measurements](explanations/043-perf-benchmarks.md).
- Next, verify the complete suite and document the architecture and its limits.

## 044 — Expose version rollout and local leader fault injection in the CLI

- `python3 -m unittest -v test_cluster test_votes` passed seven tests. CLI rollout completed with zero errors in 1,302 requests. CLI-triggered leader loss reached a new decision in 365 ms with 704 successful GETs through scale-out.
- [Walkthrough](explanations/044-explain-operator.md) and [measurements](explanations/044-perf-operator.md).
- Next, document the final system and verify every commit and link.

## 045 — Final architecture, history and verification

- [Implementation history](IMPLEMENTATION.md) follows all 45 commits with
  decisions, rejected alternatives, failure modes and next experiments.
- `python3 -m unittest -v` with all twelve test modules explicitly listed
  passed 32 tests in 13.570 seconds on CPython 3.14.4. The [report](explanations/045-perf-final.md)
  includes the full command, measured timings and direct worker calculations.
  The [closing walkthrough](explanations/045-explain-final.md) follows a rollout.
- The résumé draft uses the reproducible 043 package run. The separate final
  test run recorded zero errors in 1,455 rollout GETs and 756 failover GETs,
  plus 5 errors in 1,204 GETs during abrupt worker loss.
- Next open check, on a compatible Linux host, is real user, IPC, UTS and PID
  namespace creation. This host denied setgroups. Cgroup enforcement passed.

## 046 — Verify a namespaced HTTP worker and fix signal exit status

- `python3 -m unittest -v test_namespace` passed both host tests. In a disposable Linux guest, all 10 calls to `WorkerIsolation("test_worker").test_worker()` verified four new namespace IDs, HTTP 200 from PID 2 and exit 143. The original launcher reported 241.
- [Walkthrough](explanations/046-explain-namespace-worker.md) and [measurements](explanations/046-perf-namespace-worker.md).
- Next, make the disposable guest check reproducible without changing host policy.

## 047 — Reproduce namespace verification in a disposable Linux guest

- `python3 tools/namespace_vm.py "$KERNEL"` passed in four fresh VMs. Three timed invocations averaged 27.430 s including boot and cleanup. The exit check rejected five synthetic failure cases.
- [Walkthrough](explanations/047-explain-guest.md) and [measurements](explanations/047-perf-guest.md).
- Next, exercise a worker with both a delegated cgroup and all four namespaces.

## 048 — Verify namespace and cgroup isolation on the same replica

- `python3 tools/namespace_vm.py "$KERNEL" --combined` passed four fresh boots. Three timed runs averaged 28.350 s including guest setup. The default VM check and all 32 host tests also passed.
- [Walkthrough](explanations/048-explain-combined.md) and [measurements](explanations/048-perf-combined.md).
- Next, if extending the isolation tests, check descendant cleanup after a forced supervisor exit.
