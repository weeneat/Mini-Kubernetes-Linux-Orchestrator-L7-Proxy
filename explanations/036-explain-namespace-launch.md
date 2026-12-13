# 036 — Launch optional namespace workers through a reaping init process

A worker that becomes PID 1 has different signal and orphan-reaping duties
from an ordinary process. Keep a tiny init in the new namespace and launch
the service as its child. The agent sees the outer supervisor's host PID.

The runner passes the optional namespaces flag through Agent to Replica.
When requested, Replica prefixes the original argv with the launch module.
Lines 1–12 in launch.py import [namespace setup](010-explain-namespaces.md),
forward TERM, and reap children until the designated one exits. Lines 14–22
enter the namespaces, create a pipe and fork PID 1. The outer process holds
the write end until its designated child exits.

Lines 23–32 close the inherited writer and use Linux PR_SET_PDEATHSIG
to request SIGKILL if the outer supervisor dies. The nonblocking pipe
check detects death before that registration. EOF means no writer is left.
BlockingIOError means the empty pipe still has a writer. Lines 33–36 fork
the application, exec the requested command and use os._exit in init.
Lines 38–39 return the supervisor's status to the caller.

An early benchmark exposed a control-flow error. Returning from init let
a forked child continue its caller's benchmark loop. An explicit process
exit keeps only the original caller running. The interrupted results were
discarded.

**Question.** Why does checking the pipe after registering the parent-death
signal cover a race that registration alone cannot handle?

## Revisit this version

This change follows `ae13ada`. Use `git log -1 --diff-filter=A -- explanations/036-explain-namespace-launch.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](036-perf-namespace-launch.md)
