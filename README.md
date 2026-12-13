# Mini-Kubernetes on Linux

Run local HTTP workers behind one stable loopback endpoint with Python
and the Linux kernel. The node agent starts and reaps processes, monitors
readiness, replaces failed replicas and rolls out version changes. SQLite
stores desired state. Optional controllers elect a leader on the same host.

**Start here** — [Implementation history and architecture](IMPLEMENTATION.md) ·
[Design](DESIGN.md) · [Résumé evidence](PROGRESS.md) ·
[Measured results](explanations/043-perf-benchmarks.md)

For a self-contained demonstration, run `./bench.sh`. It uses ephemeral
ports and temporary databases. For these commands use Linux, Python 3.10+
and the standard library. The optional isolation tests have extra host
requirements below.

The proxy accepts HTTP/1.1 GET and POST with a Host header, fixed-length
or chunked bodies and one request per client connection. It can reuse
eligible HTTP/1.1 backend connections. Chunk extensions, trailers, upgrades
and Expect are unsupported. The demo worker implements GET only.

## Try the worker

From the repository root, start the demo. It binds to loopback and prints the port Linux
assigned it. Run this in one terminal.

```sh
python3 -m minikube_py.demo_svc.worker
```

In another terminal, replace `PORT` with that number and run
`curl http://127.0.0.1:PORT/`. The response is the worker's process ID.
Stop the worker with Ctrl+C. This single-threaded demo is for local tests.

## Run the two-worker demonstration

Run `python3 -m minikube_py.bench` on Linux. It prints the selector and
two PID-to-port mappings, then checks alternating responses through one
proxy port while a slow client leaves its headers unfinished. Each row
reports the count and elapsed nanoseconds. Skip the 20-request warm-up.
The command stops its children on exit.

## Verify and measure

`python3 -m unittest -v test_worker` starts its own worker, checks each
response and stops the child. Each row gives request count, elapsed
nanoseconds and worker CPU nanoseconds from Linux `/proc/PID/schedstat`.
Discard the first row for warm-up. The test needs loopback and procfs.

Read the [design and milestones](DESIGN.md), [verification log and résumé
evidence](PROGRESS.md), and [numbered walkthroughs](explanations/).
The [chronological guide](IMPLEMENTATION.md) identifies each revision. The
first four explanations were backfilled. Later commits carry both records. Ask for `explain` for a fresh walkthrough
or send `perf` alone to repeat the analysis. The learning budget is nine
hours a day, every day.

## Check isolation prerequisites

In a systemd user session run
`systemd-run --user --wait --pipe --collect --property=Delegate=yes --same-dir python3 -m minikube_py.isolation.cgroup`.
This prepares a dedicated service, reads back limits for an empty worker
group and removes it. It needs cgroups v2 with CPU, memory, swap and PID
controls. Run these checks as an ordinary user.

To exercise memory enforcement, run the following in a new delegated service.

```sh
systemd-run --user --wait --pipe --collect --property=Delegate=yes --same-dir --property=OOMPolicy=continue python3 -m minikube_py.isolation.check
```

It deliberately triggers ten isolated OOM kills, one at a time, in fresh
64 MiB groups. Each child joins its group before exec. The check fails if
the kernel counter or the surviving sibling's PID differs from expectation.

Run `python3 -m minikube_py.isolation.namespaces` in a fresh process to
compare user, IPC, UTS and PID namespace IDs. If it succeeds, run
`python3 -m unittest -v minikube_py.isolation.check_namespaces` to launch a
real worker, check its namespace IDs and HTTP response, then verify SIGTERM
forwarding. This optional test fails on a denied mapping. The development
host denied writing `/proc/self/setgroups`. The [worker test](explanations/046-perf-namespace-worker.md)
passed as an ordinary user in a Linux guest. The host OOM checks ran separately.

### Reproduce the namespace check in a guest

On a Debian-style x86-64 Linux system with a trusted, readable kernel, set
`KERNEL` to its path. From this checkout run the following as an ordinary user.

```sh
python3 tools/namespace_vm.py "$KERNEL"
```

The optional runner needs `qemu-system-x86_64`, a static `/bin/busybox`,
GNU cp, find and cpio, ldd, and system Python at `/usr/bin/python3` with
its library under `/usr/lib/python3.X`. Use a kernel with initramfs,
serial console, loopback and user namespaces built in. If the kernel in
`/boot` is restricted, one way to obtain a readable copy on Ubuntu is to
download the matching distribution package into a temporary directory.

```sh
scratch=$(mktemp -d)
(cd "$scratch" && apt-get download "linux-image-$(uname -r)" && dpkg-deb -x ./*.deb extracted)
KERNEL="$scratch/extracted/boot/vmlinuz-$(uname -r)"
python3 tools/namespace_vm.py "$KERNEL"
```

The package must still be available. No installation is needed. The
runner builds a temporary RAM filesystem and boots with two emulated CPUs,
512 MiB, no host disk and no network adapter. Look for UID and GID 1000,
one passing test and `GUEST EXIT 0`. Slow emulation can exceed the worker's
15-second startup deadline or the 120-second VM timeout. See the
[runner walkthrough](explanations/047-explain-guest.md) for details.

To test **both isolation mechanisms on the same worker**, run
`python3 tools/namespace_vm.py "$KERNEL" --combined`. This also needs cgroup
v2 CPU, memory, swap and PID controls in the guest kernel. Guest init
delegates a fresh scope to UID 1000. The test uses the agent's replica
launcher, reads the worker's four namespace IDs via procfs, checks HTTP
and confirms the worker cgroup disappears on shutdown. It allows 20 seconds
for startup. A successful run prints `check_combined.CombinedIsolation`
in the test name. The host's cgroups and namespace settings are untouched.

## Record desired state

```sh
python3 -m minikube_py.cli apply demo.json
python3 -m minikube_py.cli scale demo 2
python3 -m minikube_py.cli status
```

These commands persist the requested state in `cluster.db` in the current
directory. Put `--db /path/to/file` before the action to use another location.
Use only trusted specs. The command field is an executable argument list.

## Run the node agent

After applying a spec, start `python3 -m minikube_py.agent.run` in the
same directory. Use the CLI in a second terminal to scale the service.
The agent models ten 256 MiB buckets with one CPU each. The default run
has no kernel resource limits. To enable verified limits, use
`systemd-run --user --wait --pipe --collect --property=Delegate=yes --same-dir python3 -m minikube_py.agent.run --cgroups`.
Each command must print its loopback port on the first line before logging.
Stop a foreground agent with Ctrl+C. Scaling a service to zero first lets
you observe an empty inventory.

## Serve traffic from the live inventory

Start the node agent, then in another terminal use
`python3 -m minikube_py.proxy.run demo --port 8080`. After the first refresh
run `curl -i http://127.0.0.1:8080/`. Repeat after changing the replica count.
The listener stays bound. It returns 503 when no worker is ready or the
inventory is at least three seconds old. Allow time for the agent and proxy
to refresh. Stop the proxy with Ctrl+C.

Run `python3 -m unittest -v` for the suite. The scale test uses a temporary
database and ephemeral ports. CLI output includes `desired`, the most recent
`inventory` and its Unix timestamp `updated`. A null inventory means no
report yet. An empty list means the last report contained no slots.

Append `--policy round` (default), `--policy least` or `--policy sticky`
to the proxy command. Sticky routing uses the `X-Session` header, with
round robin when the header is missing.

Use `--rate 100` for 100 requests per second per client IP with a 100-request
burst. Zero disables the limit. Local clients sharing 127.0.0.1 share a budget.

The proxy suspends a backend after at least three failures in its latest
five outcomes. After two seconds it permits a single recovery attempt.

## Roll a service

Change `version` in the spec and run apply again. One extra worker starts at
a time. After readiness the proxy withdraws the previous port and reports
when it has drained. Use one proxy per service. The agent permits a temporary
extra replica and bounds the wait for acknowledgement at nine seconds.

Run `python3 -m unittest -v test_cluster.ClusterTest.test_rollout` for a
self-contained rollout under load. It prints successes, errors, summed
client nanoseconds and elapsed times for complete batches of 100 requests.

## Elect a local controller

Use the same working directory and database in all terminals. Apply the
demo, start one agent with `python3 -m minikube_py.agent.run --controlled`
and run the following three commands in separate terminals.

```sh
python3 -m minikube_py.controlplane.controller cluster.db 0 19001 19002 19003
python3 -m minikube_py.controlplane.controller cluster.db 1 19001 19002 19003
python3 -m minikube_py.controlplane.controller cluster.db 2 19001 19002 19003
```

All controllers use the same ordered UDP port list on loopback. The first
two votes can form a majority. CLI status shows the last decision, which
can outlive the leader. The agent retains its last accepted plan across
elections. Start the proxy as above. This is a single-host system.

On hosts that pass the namespace probe, the agent accepts `--namespaces`.
This option runs an outer supervisor and a PID-1 reaper per application.
The application's local PID can be identical across namespaces. Use the
outer supervisor's host PID and the worker port from the agent's inventory
to distinguish instances.

Each active slot keeps up to 64 KiB of combined output in memory and
writes the latest snapshot to `cluster.db.logs/SERVICE-SLOT.log`. The log
directory follows the database filename. Old slot files persist after scale-down.

## Benchmark the local system

Run `./bench.sh` for the two-worker workload, controlled rollout, abrupt
worker loss and controller failover. Run `./bench.sh --oom` to also test
memory enforcement inside a delegated service. The optional test deliberately
triggers OOM kills. Both commands create their own fixtures and exit after cleanup.
See [one complete run](explanations/043-perf-benchmarks.md) and
[the résumé draft](PROGRESS.md#résumé-draft).

For a version-only change, run `python3 -m minikube_py.cli rollout demo v2`.
To deliberately terminate the elected controller in a local test, use
`python3 -m minikube_py.cli kill-leader` on Linux with PID descriptor support.
This sends SIGKILL. Watch the term change in status. Restart the terminated
controller using its original index and port list to restore all three voters.
