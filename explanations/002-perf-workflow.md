# 002 — Performance workflow

Revision `0936230` preserves the tree from `a99e9c7` on the original branch.
Retrospective check on Linux with Python 3.14.4 available on the host.

`git diff --stat 77c760d 0936230` shows only the workflow and project log.
`git ls-tree -r --name-only 0936230` confirms no executable project files.
The documentation adds no runtime work. Bytecode, a representative workload,
CPU and memory costs, ideal and practical rates and gaps remain inapplicable.
The worker in report 003 establishes the first measurable baseline.
