# Working on this project

- Use Python 3.10+ and the standard library on Linux. Follow DESIGN.md.
- Plan for 9 hours daily, 63 hours weekly. Make one independently verifiable
  change per iteration and commit it before starting another. Cap each commit
  at 50 added lines of code including tests and benchmark scripts. Count blank
  lines too. Keep documentation and disassembly separate from this count.
  Check `git diff --cached --numstat`. Include this trailer in every commit
  message on its own line after a blank line.

  `Co-authored-by: Codex <codex@openai.com>`
- Record each completed change in PROGRESS.md with its verification command,
  observed result, benchmark link, design tradeoffs and next increment. On
  resumption inspect Git history, status and that record before editing. Review
  the résumé section after each change, including user edits and perf runs.
  Tie claims to verified work and keep benchmark scope and error counts.
- For every commit and whenever the user says `explain`, cover the code written so far, building on any
  earlier walkthroughs. Start with a concrete execution, trace each line and
  system call, explain choices and failure cases, and ask a reasoning question.
  Save each walkthrough as a new numbered Markdown file under explanations/
  and identify the commit it describes so the user can revisit that version.
  Include both walkthroughs with each change. Use the unique path and parent
  as a revision reference and verify the assigned commit after committing.
  Continue with the next small commit without waiting for a study break.
- Analyze performance for every commit. Include the analysis in the same
  commit, identified by its parent, changed source blob IDs and a unique
  report path (`git log --diff-filter=A -- <path>` finds its revision).
  For documentation-only commits record why runtime costs are unchanged.
  When the user's entire message is `perf`, analyze the current project code
  afresh, including relevant local edits. Retain past reports.
  Record the revision, any relevant uncommitted changes, and Python version.
  Show actual bytecode from Python's `dis` module alongside the source it
  represents. Trace a concrete input and explain which operations repeat.
  Discuss CPU work, memory growth, and time spent in system calls or waiting
  for I/O. Where feasible, measure a representative workload and report the
  command, workload, and timings. Label inferred costs separately from measurements.
  Estimate an ideal bound and a practical target for this host and workload.
  Give assumptions, raw inputs, formulas, units, and absolute and percentage
  gaps to both. Explain any unavailable metric. Save each analysis as a
  numbered walkthrough under `explanations/`.
- After the acceptance checks in DESIGN.md, write one chronological
  IMPLEMENTATION.md from `git log --reverse`. Cover every commit, systems
  and architecture challenges, decisions, alternatives and rejection reasons,
  evidence, limitations, failure symptoms to watch for and next steps.
