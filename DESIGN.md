# Mini-Kubernetes on one Linux host

This Python 3.10+ standard-library orchestrator targets 3–10 local HTTP workers.
The operator declares how many copies of a service should run. The orchestrator
starts them, limits their resource use, replaces failed copies, and gives
clients one stable HTTP endpoint while the workers behind it change.

## Follow one service

1. An operator runs `apply` with a JSON spec naming a command, replica count,
   CPU and memory budgets, readiness endpoint, and service version.
2. The CLI saves the desired state in a local SQLite database. Three controllers
   on loopback elect a leader by term, majority vote, and heartbeat timeout.
   They share this single-host store. Replicated log consensus is out of scope.
3. The leader computes a complete placement from the specs using best-fit
   decreasing. Each modeled bucket has 100% of one CPU and 256 MiB. The node
   agent compares assigned slots with the children it owns and reconciles the
   differences. Standalone mode runs placement in the agent.
4. The agent owns the child processes and rejects stale controller terms.
   Electing a new leader leaves healthy workers and their connections running.
5. A worker joins the proxy's backend list after its readiness probe succeeds.
   A failed readiness probe removes it from new traffic. A failed liveness
   check triggers a restart. Repeated crashes back off from 1 to 30 seconds.
6. A client connects to the proxy. Its nonblocking epoll loop selects a ready
   backend, forwards the HTTP/1.1 request, and streams the response back.
7. During a rollout, start one extra replica, wait for readiness, stop routing
   new requests to an old replica, drain it, then terminate it. Repeat per replica.

## Build order and acceptance checks

Each milestone spans several small commits. The study budget is 9 hours daily,
63 hours weekly, including reproducing the checks. See the
[architecture diagram](IMPLEMENTATION.md#where-the-state-lives) and
[commit-by-commit record](IMPLEMENTATION.md#implementation-history).

| Milestone | Components | Acceptance check |
| --- | --- | --- |
| 1. One request end to end | A demo worker, supervisor with fork/exec/waitpid and TERM-to-KILL shutdown, then a basic proxy | Reach two identifiable workers through one listener. Stop them and verify the supervisor reaps both. |
| 2. Resource isolation | User, PID, IPC, and UTS namespaces via ctypes and a delegated cgroups v2 subtree with CPU, memory, and PID limits | Inspect the worker's namespace IDs and limits. In a 64 MiB cgroup, attempt a 500 MiB allocation and verify an OOM kill while a sibling keeps answering. |
| 3. Desired state | JSON apply/scale/status, placement, health probes, bounded output logs, and restart backoff | Request three replicas, kill one, and observe replacement. Request excess capacity and see pending replicas. |
| 4. Traffic and rollouts | HTTP/1.1 framing for Content-Length and chunked bodies, keep-alive pooling, deadlines, sticky hashing, least-connections routing, token buckets, and circuit breakers | Exercise each routing policy and overload control. Roll three workers under load and count failed requests, targeting zero. |
| 5. Controller failover | Three controllers, term-based election, and reconciliation after leadership changes | Kill the leader under load. Time the election, verify the healthy worker PIDs persist, then scale through the new leader. |
| 6. Reproducible results | One-command benchmark and architecture diagram | Record host, workload, duration, request counts, errors, and recovery times for each scenario. |

## Verification status

The [full suite](explanations/045-perf-final.md) exercised scaling, routing,
health checks, recovery, leader election and rollouts. The
[one-command benchmark](explanations/043-perf-benchmarks.md) additionally
checked a sibling during isolated OOM failures. A [separate Linux guest
check](explanations/046-perf-namespace-worker.md) verified user, IPC, UTS and
PID namespace changes on a real worker, its loopback response and shutdown.
The [combined guest check](explanations/048-perf-combined.md) also verified
the agent's replica launcher placed the same worker and both supervisors in
a limited cgroup and removed it on shutdown. The development host denied
writing setgroups. The agent checks permission before starting workers.

## Operating boundaries

- One Linux host models multiple scheduling buckets. Losing the host stops the cluster.
- Isolation requires enabled user namespaces and delegated cgroup controllers.
  Report missing prerequisites explicitly when running isolation checks.
- Keep socket I/O nonblocking and bound proxy buffers. A slow client should
  affect its own connection while other clients continue to receive responses.
- Count rollout errors separately from abrupt crash errors. Killing a worker
  mid-response can interrupt that request even if a replacement starts promptly.
