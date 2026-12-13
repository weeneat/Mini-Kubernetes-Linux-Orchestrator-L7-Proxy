# Mini-Kubernetes on Linux

The goal is to run 3–10 local HTTP workers behind one stable endpoint. A
supervisor will manage processes, a controller will maintain the desired
replica count, and an epoll proxy will send traffic to ready workers.

## Try the worker

Use Linux and Python 3.10+ from the repository root. The project uses the
standard library. The worker binds to loopback and prints the port Linux
assigned it. Run this in one terminal.

```sh
python3 -m minikube_py.demo_svc.worker
```

In another terminal, replace `PORT` with that number and run
`curl http://127.0.0.1:PORT/`. The response is the worker's process ID.
Stop the worker with Ctrl+C. This single-threaded demo is for local tests.

## Verify and measure

`python3 -m unittest -v test_worker` starts its own worker, checks each
response and stops the child. Each row gives request count, elapsed
nanoseconds and worker CPU nanoseconds from Linux `/proc/PID/schedstat`.
Discard the first row for warm-up. The test needs loopback and procfs.

Read the [design and milestones](DESIGN.md), [verification log and résumé
evidence](PROGRESS.md), and [numbered walkthroughs](explanations/).
Each commit has an explanation and performance report. Find its revision
with `git log -1 --diff-filter=A -- explanations/005-explain-shutdown.md`,
substituting the path you want. Ask for `explain` for a fresh walkthrough
or send `perf` alone to repeat the analysis. The learning budget is nine
hours a day, every day.
