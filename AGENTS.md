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
