# Working on this project

- Use Python 3.10+ and the standard library on Linux. Follow DESIGN.md.
- Implement one independently verifiable change per iteration and commit it.
  Aim for roughly 70–80 changed text lines including checks and tracking.
  Stop earlier when the change is complete. Keep the next milestone separate.
- Record each completed change in PROGRESS.md with its verification command,
  observed result, and next increment. Derive résumé bullets from verified work.
- When the user says `explain`, cover the code written so far, building on any
  earlier walkthroughs. Start with a concrete execution, trace each line and
  system call, explain choices and failure cases, and ask a reasoning question.
  Save each walkthrough as a new numbered Markdown file under explanations/
  and identify the commit it describes so the user can revisit that version.
- When the user's entire message is `perf`, analyze the current project code.
  Record the revision, any relevant uncommitted changes, and Python version.
  Show actual bytecode from Python's `dis` module alongside the source it
  represents. Trace a concrete input and explain which operations repeat.
  Discuss CPU work, memory growth, and time spent in system calls or waiting
  for I/O. Where feasible, measure a representative workload and report the
  command, workload, and timings. Label inferred costs separately from measurements.
  Save each analysis as a numbered walkthrough under `explanations/`.
