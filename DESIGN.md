# Mini-Kubernetes on one Linux host

Build a Python 3.10+ standard-library orchestrator for 3–10 local HTTP workers.
The operator declares how many copies of a service should run. The orchestrator
starts them, limits their resource use, replaces failed copies, and gives
clients one stable HTTP endpoint while the workers behind it change.

## Follow one service

1. An operator runs `apply` with a JSON spec naming a command, replica count,
   CPU and memory budgets, readiness endpoint, and service version.
2. The CLI saves the desired state in a local SQLite database. Three controllers
   on loopback elect a leader by term, majority vote, and heartbeat timeout.
   They share this single-host store. Replicated log consensus is out of scope.
3. The leader compares the spec with the node agent's inventory. The scheduler
   places missing replicas into capacity buckets using best-fit decreasing,
   respecting CPU, memory, and replica anti-affinity across eligible buckets.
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

Each row is a milestone spanning several small commits. Budget 9 hours daily,
63 hours weekly, including time to read, trace code, and reproduce each check.

| Milestone | What we will build | How we will know it works |
| --- | --- | --- |
| 1. One request end to end | A demo worker, supervisor with fork/exec/waitpid and TERM-to-KILL shutdown, then a basic proxy | Reach two identifiable workers through one listener. Stop them and verify the supervisor reaps both. |
| 2. Resource isolation | User, PID, IPC, and UTS namespaces via ctypes and a delegated cgroups v2 subtree with CPU, memory, and PID limits | Inspect the worker's namespace IDs and limits. In a 64 MiB cgroup, attempt a 500 MiB allocation and verify an OOM kill while a sibling keeps answering. |
| 3. Desired state | JSON apply/scale/status, placement, health probes, bounded output logs, and restart backoff | Request three replicas, kill one, and observe replacement. Request excess capacity and see pending replicas. |
| 4. Traffic and rollouts | HTTP/1.1 framing for Content-Length and chunked bodies, keep-alive pooling, deadlines, sticky hashing, least-connections routing, token buckets, and circuit breakers | Exercise each routing policy and overload control. Roll three workers under load and count failed requests, targeting zero. |
| 5. Controller failover | Three controllers, term-based election, and reconciliation after leadership changes | Kill the leader under load. Time the election, verify the healthy worker PIDs persist, then scale through the new leader. |
| 6. Reproducible results | One-command benchmark and architecture diagram | Record host, workload, duration, request counts, errors, and recovery times for each scenario. |

The first implementation commit will cover one demo worker only. A request to
its loopback endpoint should return its process ID so we can tell replicas apart.
The supervisor and proxy each get their own later increments.

## Operating boundaries

- One Linux host models multiple scheduling buckets. Losing the host stops the cluster.
- Isolation requires enabled user namespaces and delegated cgroup controllers.
  Report missing prerequisites explicitly when running isolation checks.
- Keep socket I/O nonblocking and bound proxy buffers. A slow client should
  affect its own connection while other clients continue to receive responses.
- Count rollout errors separately from abrupt crash errors. Killing a worker
  mid-response can interrupt that request even if a replacement starts promptly.
